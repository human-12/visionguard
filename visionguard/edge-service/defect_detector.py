"""
VisionGuard Defect Detection Model
PyTorch-based computer vision model for manufacturing quality control
"""

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
import cv2
from typing import Tuple, Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DefectDetectionModel(nn.Module):
    """
    Custom CNN model for binary defect classification and localization
    Based on ResNet50 with custom head for defect detection
    """
    
    def __init__(self, num_classes=2, pretrained=True):
        super(DefectDetectionModel, self).__init__()
        
        # Load pretrained ResNet50 as backbone
        self.backbone = models.resnet50(pretrained=pretrained)
        
        # Remove the final fully connected layer
        self.backbone.fc = nn.Identity()
        
        # Custom classification head
        self.classifier = nn.Sequential(
            nn.Linear(2048, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, num_classes)
        )
        
        # Attention module for defect localization
        self.attention = nn.Sequential(
            nn.Conv2d(2048, 512, kernel_size=1),
            nn.ReLU(),
            nn.Conv2d(512, 1, kernel_size=1),
            nn.Sigmoid()
        )
        
    def forward(self, x):
        # Extract features
        features = self.backbone.conv1(x)
        features = self.backbone.bn1(features)
        features = self.backbone.relu(features)
        features = self.backbone.maxpool(features)
        
        features = self.backbone.layer1(features)
        features = self.backbone.layer2(features)
        features = self.backbone.layer3(features)
        features = self.backbone.layer4(features)
        
        # Get attention map for localization
        attention_map = self.attention(features)
        
        # Global average pooling
        pooled = torch.nn.functional.adaptive_avg_pool2d(features, (1, 1))
        pooled = pooled.view(pooled.size(0), -1)
        
        # Classification
        logits = self.classifier(pooled)
        
        return logits, attention_map


class DefectDetector:
    """
    Main defect detection system with preprocessing and inference
    """
    
    def __init__(self, model_path=None, device='cpu'):
        self.device = torch.device(device if torch.cuda.is_available() else 'cpu')
        logger.info(f"Initializing DefectDetector on {self.device}")
        
        # Initialize model
        self.model = DefectDetectionModel(num_classes=2, pretrained=True)
        
        # Load weights if provided
        if model_path:
            try:
                self.model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded model weights from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model weights: {e}. Using pretrained backbone.")
        
        self.model.to(self.device)
        self.model.eval()
        
        # Define preprocessing transforms
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        # Defect classes
        self.classes = ['OK', 'DEFECT']
        
        # Running statistics
        self.stats = {
            'total_inspections': 0,
            'defects_detected': 0,
            'confidence_scores': []
        }
    
    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocess image for model input
        
        Args:
            image: Input image as numpy array (BGR format from OpenCV)
            
        Returns:
            Preprocessed tensor ready for model
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Convert to PIL Image
        pil_image = Image.fromarray(image_rgb)
        
        # Apply transforms
        tensor = self.transform(pil_image)
        
        # Add batch dimension
        tensor = tensor.unsqueeze(0)
        
        return tensor.to(self.device)
    
    def detect_defects(self, image: np.ndarray, threshold=0.5) -> Dict:
        """
        Detect defects in a single image
        
        Args:
            image: Input image as numpy array
            threshold: Confidence threshold for defect classification
            
        Returns:
            Dictionary containing detection results
        """
        # Preprocess
        input_tensor = self.preprocess_image(image)
        
        # Inference
        with torch.no_grad():
            logits, attention_map = self.model(input_tensor)
            probabilities = torch.softmax(logits, dim=1)
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0][predicted_class].item()
        
        # Apply threshold
        is_defect = predicted_class == 1 and confidence >= threshold
        
        # Update statistics
        self.stats['total_inspections'] += 1
        if is_defect:
            self.stats['defects_detected'] += 1
        self.stats['confidence_scores'].append(confidence)
        
        # Process attention map for visualization
        attention_np = attention_map[0, 0].cpu().numpy()
        attention_resized = cv2.resize(attention_np, (image.shape[1], image.shape[0]))
        attention_heatmap = self.generate_heatmap(image, attention_resized)
        
        result = {
            'is_defect': is_defect,
            'class': self.classes[predicted_class],
            'confidence': float(confidence),
            'probabilities': {
                'OK': float(probabilities[0][0]),
                'DEFECT': float(probabilities[0][1])
            },
            'attention_map': attention_heatmap,
            'timestamp': np.datetime64('now').astype(str)
        }
        
        return result
    
    def generate_heatmap(self, image: np.ndarray, attention_map: np.ndarray) -> np.ndarray:
        """
        Generate heatmap overlay for defect localization
        
        Args:
            image: Original image
            attention_map: Attention weights from model
            
        Returns:
            Image with heatmap overlay
        """
        # Normalize attention map
        attention_norm = (attention_map - attention_map.min()) / (attention_map.max() - attention_map.min() + 1e-8)
        attention_norm = (attention_norm * 255).astype(np.uint8)
        
        # Apply colormap
        heatmap = cv2.applyColorMap(attention_norm, cv2.COLORMAP_JET)
        
        # Overlay on original image
        overlay = cv2.addWeighted(image, 0.6, heatmap, 0.4, 0)
        
        return overlay
    
    def get_statistics(self) -> Dict:
        """
        Get detection statistics
        
        Returns:
            Dictionary with statistics
        """
        defect_rate = (self.stats['defects_detected'] / max(self.stats['total_inspections'], 1)) * 100
        avg_confidence = np.mean(self.stats['confidence_scores']) if self.stats['confidence_scores'] else 0
        
        return {
            'total_inspections': self.stats['total_inspections'],
            'defects_detected': self.stats['defects_detected'],
            'defect_rate': round(defect_rate, 2),
            'average_confidence': round(float(avg_confidence), 4),
            'pass_rate': round(100 - defect_rate, 2)
        }
    
    def reset_statistics(self):
        """Reset all statistics"""
        self.stats = {
            'total_inspections': 0,
            'defects_detected': 0,
            'confidence_scores': []
        }


# Example usage and testing
if __name__ == "__main__":
    # Initialize detector
    detector = DefectDetector()
    
    # Create a dummy test image
    test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    # Run detection
    result = detector.detect_defects(test_image)
    
    print("Detection Result:")
    print(f"  Class: {result['class']}")
    print(f"  Is Defect: {result['is_defect']}")
    print(f"  Confidence: {result['confidence']:.4f}")
    print(f"  Probabilities: {result['probabilities']}")
    
    # Get statistics
    stats = detector.get_statistics()
    print("\nStatistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

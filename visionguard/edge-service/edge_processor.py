"""
VisionGuard Edge Service
Real-time video processing and defect detection at the edge
"""

import cv2
import numpy as np
import time
import json
import logging
from threading import Thread, Lock
from queue import Queue
from typing import Optional, Dict, List
import base64
from datetime import datetime
from defect_detector import DefectDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CameraStream:
    """
    Handles camera input with threading for optimal performance
    """
    
    def __init__(self, source=0, fps=30):
        self.source = source
        self.fps = fps
        self.cap = cv2.VideoCapture(source)
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        self.frame = None
        self.stopped = False
        self.lock = Lock()
        
        # Start capture thread
        self.thread = Thread(target=self.update, daemon=True)
        self.thread.start()
        
        logger.info(f"Camera stream initialized: {source}")
    
    def update(self):
        """Continuously capture frames"""
        while not self.stopped:
            ret, frame = self.cap.read()
            if ret:
                with self.lock:
                    self.frame = frame
            time.sleep(1 / self.fps)
    
    def read(self):
        """Get the latest frame"""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None
    
    def stop(self):
        """Stop the camera stream"""
        self.stopped = True
        self.thread.join()
        self.cap.release()
        logger.info("Camera stream stopped")


class EdgeProcessor:
    """
    Main edge processing service for VisionGuard
    Handles real-time defect detection and cloud synchronization
    """
    
    def __init__(self, camera_source=0, detection_threshold=0.7):
        self.camera = CameraStream(source=camera_source)
        self.detector = DefectDetector()
        self.threshold = detection_threshold
        
        # Processing state
        self.running = False
        self.processing_fps = 0
        self.frame_count = 0
        self.start_time = time.time()
        
        # Results queue for cloud sync
        self.results_queue = Queue(maxsize=100)
        self.cloud_sync_enabled = True
        
        # Defect history
        self.defect_history: List[Dict] = []
        self.max_history = 1000
        
        # Alert system
        self.alert_threshold = 0.05  # Alert if defect rate > 5%
        self.alert_window = 100  # Check last 100 inspections
        
        logger.info("EdgeProcessor initialized")
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process a single frame for defect detection
        
        Args:
            frame: Input frame from camera
            
        Returns:
            Detection result dictionary
        """
        # Run defect detection
        result = self.detector.detect_defects(frame, threshold=self.threshold)
        
        # Add frame information
        result['frame_id'] = self.frame_count
        result['processing_fps'] = self.processing_fps
        
        # Encode frame as JPEG for transmission
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        result['frame_jpeg'] = base64.b64encode(buffer).decode('utf-8')
        
        # Encode attention map
        _, attention_buffer = cv2.imencode('.jpg', result['attention_map'], [cv2.IMWRITE_JPEG_QUALITY, 85])
        result['attention_map_jpeg'] = base64.b64encode(attention_buffer).decode('utf-8')
        
        # Remove numpy array to make JSON serializable
        del result['attention_map']
        
        return result
    
    def check_alerts(self) -> Optional[Dict]:
        """
        Check if alert conditions are met
        
        Returns:
            Alert dictionary if alert triggered, None otherwise
        """
        if len(self.defect_history) < self.alert_window:
            return None
        
        # Calculate defect rate in recent window
        recent = self.defect_history[-self.alert_window:]
        defect_count = sum(1 for item in recent if item['is_defect'])
        defect_rate = defect_count / self.alert_window
        
        if defect_rate > self.alert_threshold:
            return {
                'type': 'HIGH_DEFECT_RATE',
                'severity': 'WARNING' if defect_rate < 0.1 else 'CRITICAL',
                'message': f'High defect rate detected: {defect_rate*100:.1f}%',
                'defect_rate': defect_rate,
                'window_size': self.alert_window,
                'timestamp': datetime.now().isoformat()
            }
        
        return None
    
    def queue_for_sync(self, result: Dict):
        """
        Queue detection result for cloud synchronization
        
        Args:
            result: Detection result to sync
        """
        if self.cloud_sync_enabled:
            try:
                # Create sync payload (without large image data for efficiency)
                sync_data = {
                    'frame_id': result['frame_id'],
                    'is_defect': result['is_defect'],
                    'class': result['class'],
                    'confidence': result['confidence'],
                    'timestamp': result['timestamp'],
                    'device_id': 'edge-001'  # In production, this would be unique
                }
                
                self.results_queue.put(sync_data, block=False)
            except:
                # Queue full, skip this frame
                pass
    
    def run(self, duration=None):
        """
        Main processing loop
        
        Args:
            duration: Optional duration in seconds to run (None for indefinite)
        """
        self.running = True
        self.start_time = time.time()
        self.frame_count = 0
        
        logger.info("Starting edge processing...")
        
        fps_update_time = time.time()
        fps_frame_count = 0
        
        try:
            while self.running:
                # Check duration
                if duration and (time.time() - self.start_time) > duration:
                    break
                
                # Get frame
                frame = self.camera.read()
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                # Process frame
                result = self.process_frame(frame)
                self.frame_count += 1
                fps_frame_count += 1
                
                # Update FPS calculation
                if time.time() - fps_update_time >= 1.0:
                    self.processing_fps = fps_frame_count / (time.time() - fps_update_time)
                    fps_frame_count = 0
                    fps_update_time = time.time()
                
                # Store in history
                self.defect_history.append(result)
                if len(self.defect_history) > self.max_history:
                    self.defect_history.pop(0)
                
                # Check for alerts
                alert = self.check_alerts()
                if alert:
                    logger.warning(f"ALERT: {alert['message']}")
                    result['alert'] = alert
                
                # Queue for cloud sync
                self.queue_for_sync(result)
                
                # Log periodic status
                if self.frame_count % 100 == 0:
                    stats = self.detector.get_statistics()
                    logger.info(f"Processed {self.frame_count} frames | "
                              f"Defect rate: {stats['defect_rate']:.2f}% | "
                              f"FPS: {self.processing_fps:.1f}")
                
        except KeyboardInterrupt:
            logger.info("Processing interrupted by user")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the edge processor"""
        self.running = False
        self.camera.stop()
        logger.info("Edge processor stopped")
    
    def get_status(self) -> Dict:
        """
        Get current system status
        
        Returns:
            Status dictionary
        """
        stats = self.detector.get_statistics()
        uptime = time.time() - self.start_time
        
        return {
            'status': 'running' if self.running else 'stopped',
            'uptime_seconds': round(uptime, 2),
            'frames_processed': self.frame_count,
            'processing_fps': round(self.processing_fps, 2),
            'detection_stats': stats,
            'queue_size': self.results_queue.qsize(),
            'cloud_sync_enabled': self.cloud_sync_enabled,
            'last_update': datetime.now().isoformat()
        }
    
    def simulate_production_run(self, num_frames=500):
        """
        Simulate a production run with synthetic data
        
        Args:
            num_frames: Number of frames to simulate
        """
        logger.info(f"Starting simulated production run: {num_frames} frames")
        
        for i in range(num_frames):
            # Generate synthetic frame
            frame = np.random.randint(0, 255, (720, 1280, 3), dtype=np.uint8)
            
            # Add some synthetic defects (10% defect rate)
            if np.random.random() < 0.1:
                # Add visible defect markers
                cv2.circle(frame, 
                          (np.random.randint(100, 1180), np.random.randint(100, 620)),
                          30, (0, 0, 255), -1)
            
            # Process
            result = self.process_frame(frame)
            self.frame_count += 1
            
            # Store and check alerts
            self.defect_history.append(result)
            if len(self.defect_history) > self.max_history:
                self.defect_history.pop(0)
            
            alert = self.check_alerts()
            if alert:
                logger.warning(f"ALERT: {alert['message']}")
            
            # Simulate processing time
            time.sleep(0.01)
            
            if (i + 1) % 100 == 0:
                stats = self.detector.get_statistics()
                logger.info(f"Simulated {i + 1}/{num_frames} | "
                          f"Defect rate: {stats['defect_rate']:.2f}%")
        
        logger.info("Simulation complete")


# Example usage
if __name__ == "__main__":
    # Initialize edge processor
    processor = EdgeProcessor(camera_source=0, detection_threshold=0.7)
    
    # Run simulation
    processor.simulate_production_run(num_frames=500)
    
    # Print final statistics
    status = processor.get_status()
    print("\n=== Final Status ===")
    print(json.dumps(status, indent=2))

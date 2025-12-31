"""
VisionGuard AWS IoT Integration
Handles cloud synchronization using AWS IoT Core
"""

import json
import logging
from typing import Dict, Optional
from datetime import datetime
import time

try:
    from awsiot import mqtt_connection_builder
    from awscrt import io, mqtt
    AWS_IOT_AVAILABLE = True
except ImportError:
    AWS_IOT_AVAILABLE = False
    logging.warning("AWS IoT SDK not available. Cloud sync will be simulated.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CloudSync:
    """
    AWS IoT Core integration for cloud synchronization
    """
    
    def __init__(self, 
                 device_id: str,
                 endpoint: Optional[str] = None,
                 cert_path: Optional[str] = None,
                 key_path: Optional[str] = None,
                 ca_path: Optional[str] = None,
                 enabled: bool = True):
        """
        Initialize cloud sync
        
        Args:
            device_id: Unique identifier for this edge device
            endpoint: AWS IoT endpoint (e.g., xxxxx.iot.us-east-1.amazonaws.com)
            cert_path: Path to device certificate
            key_path: Path to device private key
            ca_path: Path to CA certificate
            enabled: Whether cloud sync is enabled
        """
        self.device_id = device_id
        self.enabled = enabled and AWS_IOT_AVAILABLE
        self.connected = False
        self.connection = None
        
        # Topics
        self.inspection_topic = f"visionguard/{device_id}/inspections"
        self.status_topic = f"visionguard/{device_id}/status"
        self.alert_topic = f"visionguard/{device_id}/alerts"
        self.command_topic = f"visionguard/{device_id}/commands"
        
        # Statistics
        self.messages_sent = 0
        self.messages_failed = 0
        self.last_sync_time = None
        
        if self.enabled and all([endpoint, cert_path, key_path, ca_path]):
            self._connect(endpoint, cert_path, key_path, ca_path)
        else:
            logger.info("Cloud sync initialized in simulation mode")
    
    def _connect(self, endpoint, cert_path, key_path, ca_path):
        """
        Connect to AWS IoT Core
        
        Args:
            endpoint: AWS IoT endpoint
            cert_path: Device certificate path
            key_path: Private key path
            ca_path: CA certificate path
        """
        try:
            # Create MQTT connection
            self.connection = mqtt_connection_builder.mtls_from_path(
                endpoint=endpoint,
                cert_filepath=cert_path,
                pri_key_filepath=key_path,
                ca_filepath=ca_path,
                client_id=self.device_id,
                clean_session=False,
                keep_alive_secs=30
            )
            
            # Connect
            connect_future = self.connection.connect()
            connect_future.result()
            
            self.connected = True
            logger.info(f"Connected to AWS IoT Core: {endpoint}")
            
            # Subscribe to command topic
            subscribe_future, _ = self.connection.subscribe(
                topic=self.command_topic,
                qos=mqtt.QoS.AT_LEAST_ONCE,
                callback=self._on_message_received
            )
            subscribe_future.result()
            logger.info(f"Subscribed to command topic: {self.command_topic}")
            
        except Exception as e:
            logger.error(f"Failed to connect to AWS IoT: {e}")
            self.enabled = False
    
    def _on_message_received(self, topic, payload, **kwargs):
        """
        Callback for received messages (commands from cloud)
        
        Args:
            topic: MQTT topic
            payload: Message payload
        """
        try:
            message = json.loads(payload.decode('utf-8'))
            logger.info(f"Received command: {message}")
            
            # Handle commands (e.g., update threshold, restart, etc.)
            command_type = message.get('command')
            
            if command_type == 'update_threshold':
                threshold = message.get('value')
                logger.info(f"Updating detection threshold to {threshold}")
                # In production, this would update the edge processor
            
            elif command_type == 'request_status':
                # Send status update
                self.send_status({})
                
        except Exception as e:
            logger.error(f"Error processing command: {e}")
    
    def send_inspection(self, inspection_data: Dict) -> bool:
        """
        Send inspection data to cloud
        
        Args:
            inspection_data: Inspection result dictionary
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            # Simulate successful sync
            self.messages_sent += 1
            self.last_sync_time = datetime.now().isoformat()
            return True
        
        try:
            # Prepare payload
            payload = {
                'device_id': self.device_id,
                'timestamp': datetime.now().isoformat(),
                'data': inspection_data
            }
            
            # Publish to IoT Core
            publish_future, _ = self.connection.publish(
                topic=self.inspection_topic,
                payload=json.dumps(payload),
                qos=mqtt.QoS.AT_LEAST_ONCE
            )
            publish_future.result()
            
            self.messages_sent += 1
            self.last_sync_time = datetime.now().isoformat()
            return True
            
        except Exception as e:
            logger.error(f"Failed to send inspection: {e}")
            self.messages_failed += 1
            return False
    
    def send_status(self, status_data: Dict) -> bool:
        """
        Send device status to cloud
        
        Args:
            status_data: Status information dictionary
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return True
        
        try:
            payload = {
                'device_id': self.device_id,
                'timestamp': datetime.now().isoformat(),
                'status': status_data,
                'sync_stats': {
                    'messages_sent': self.messages_sent,
                    'messages_failed': self.messages_failed,
                    'last_sync': self.last_sync_time
                }
            }
            
            publish_future, _ = self.connection.publish(
                topic=self.status_topic,
                payload=json.dumps(payload),
                qos=mqtt.QoS.AT_LEAST_ONCE
            )
            publish_future.result()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send status: {e}")
            return False
    
    def send_alert(self, alert_data: Dict) -> bool:
        """
        Send alert to cloud
        
        Args:
            alert_data: Alert information dictionary
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return True
        
        try:
            payload = {
                'device_id': self.device_id,
                'timestamp': datetime.now().isoformat(),
                'alert': alert_data
            }
            
            publish_future, _ = self.connection.publish(
                topic=self.alert_topic,
                payload=json.dumps(payload),
                qos=mqtt.QoS.AT_LEAST_ONCE
            )
            publish_future.result()
            
            logger.warning(f"Alert sent to cloud: {alert_data['message']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from AWS IoT Core"""
        if self.connected and self.connection:
            try:
                disconnect_future = self.connection.disconnect()
                disconnect_future.result()
                logger.info("Disconnected from AWS IoT Core")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
    
    def get_sync_stats(self) -> Dict:
        """
        Get synchronization statistics
        
        Returns:
            Dictionary with sync stats
        """
        return {
            'enabled': self.enabled,
            'connected': self.connected,
            'messages_sent': self.messages_sent,
            'messages_failed': self.messages_failed,
            'last_sync_time': self.last_sync_time,
            'success_rate': round((self.messages_sent / max(self.messages_sent + self.messages_failed, 1)) * 100, 2)
        }


# Example usage
if __name__ == "__main__":
    # Initialize cloud sync (simulation mode)
    sync = CloudSync(
        device_id="edge-001",
        enabled=True
    )
    
    # Test sending inspection
    test_inspection = {
        'frame_id': 1,
        'is_defect': False,
        'confidence': 0.95,
        'class': 'OK'
    }
    
    success = sync.send_inspection(test_inspection)
    print(f"Inspection sent: {success}")
    
    # Test sending status
    test_status = {
        'status': 'running',
        'uptime': 3600,
        'fps': 10.5
    }
    
    success = sync.send_status(test_status)
    print(f"Status sent: {success}")
    
    # Get stats
    stats = sync.get_sync_stats()
    print(f"\nSync Statistics:")
    print(json.dumps(stats, indent=2))
    
    # Disconnect
    sync.disconnect()

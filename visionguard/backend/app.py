"""
VisionGuard Backend API
Cloud-based API for data aggregation, storage, and analytics
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict
import threading
import time
import uuid

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# In-memory data store (in production, use PostgreSQL/MongoDB)
inspection_data: List[Dict] = []
device_status: Dict[str, Dict] = {}
alerts: List[Dict] = []
system_config = {
    'detection_threshold': 0.7,
    'alert_threshold': 0.05,
    'max_stored_inspections': 10000
}


class DataStore:
    """
    Central data management system
    """
    
    def __init__(self):
        self.lock = threading.Lock()
    
    def add_inspection(self, data: Dict):
        """Add a new inspection record"""
        with self.lock:
            data['id'] = str(uuid.uuid4())
            data['stored_at'] = datetime.now().isoformat()
            inspection_data.append(data)
            
            # Keep only recent data
            if len(inspection_data) > system_config['max_stored_inspections']:
                inspection_data.pop(0)
    
    def get_recent_inspections(self, limit=100, device_id=None):
        """Get recent inspection records"""
        with self.lock:
            data = inspection_data[-limit:]
            if device_id:
                data = [d for d in data if d.get('device_id') == device_id]
            return list(reversed(data))
    
    def get_statistics(self, hours=24):
        """Calculate statistics for the given time period"""
        with self.lock:
            cutoff = datetime.now() - timedelta(hours=hours)
            recent = [
                d for d in inspection_data
                if datetime.fromisoformat(d.get('timestamp', d.get('stored_at'))) > cutoff
            ]
            
            if not recent:
                return {
                    'total_inspections': 0,
                    'defects_detected': 0,
                    'defect_rate': 0,
                    'pass_rate': 100,
                    'average_confidence': 0,
                    'uptime_hours': hours
                }
            
            total = len(recent)
            defects = sum(1 for d in recent if d.get('is_defect', False))
            confidences = [d.get('confidence', 0) for d in recent]
            
            return {
                'total_inspections': total,
                'defects_detected': defects,
                'defect_rate': round((defects / total) * 100, 2),
                'pass_rate': round(((total - defects) / total) * 100, 2),
                'average_confidence': round(sum(confidences) / len(confidences), 4),
                'uptime_hours': hours
            }
    
    def get_hourly_trends(self, hours=24):
        """Get hourly inspection trends"""
        with self.lock:
            cutoff = datetime.now() - timedelta(hours=hours)
            recent = [
                d for d in inspection_data
                if datetime.fromisoformat(d.get('timestamp', d.get('stored_at'))) > cutoff
            ]
            
            # Group by hour
            hourly_data = {}
            for d in recent:
                timestamp = datetime.fromisoformat(d.get('timestamp', d.get('stored_at')))
                hour_key = timestamp.strftime('%Y-%m-%d %H:00')
                
                if hour_key not in hourly_data:
                    hourly_data[hour_key] = {
                        'timestamp': hour_key,
                        'total': 0,
                        'defects': 0,
                        'pass': 0
                    }
                
                hourly_data[hour_key]['total'] += 1
                if d.get('is_defect', False):
                    hourly_data[hour_key]['defects'] += 1
                else:
                    hourly_data[hour_key]['pass'] += 1
            
            # Convert to sorted list
            trends = sorted(hourly_data.values(), key=lambda x: x['timestamp'])
            
            # Calculate defect rate for each hour
            for trend in trends:
                if trend['total'] > 0:
                    trend['defect_rate'] = round((trend['defects'] / trend['total']) * 100, 2)
                else:
                    trend['defect_rate'] = 0
            
            return trends
    
    def add_alert(self, alert: Dict):
        """Add a new alert"""
        with self.lock:
            alert['id'] = str(uuid.uuid4())
            alert['created_at'] = datetime.now().isoformat()
            alerts.append(alert)
            
            # Keep only last 500 alerts
            if len(alerts) > 500:
                alerts.pop(0)
    
    def get_active_alerts(self):
        """Get active alerts (last 24 hours)"""
        with self.lock:
            cutoff = datetime.now() - timedelta(hours=24)
            active = [
                a for a in alerts
                if datetime.fromisoformat(a['created_at']) > cutoff
            ]
            return list(reversed(active))
    
    def update_device_status(self, device_id: str, status: Dict):
        """Update device status"""
        with self.lock:
            status['last_update'] = datetime.now().isoformat()
            device_status[device_id] = status
    
    def get_all_devices(self):
        """Get status of all devices"""
        with self.lock:
            return dict(device_status)


# Initialize data store
data_store = DataStore()


# API Routes

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })


@app.route('/api/inspections', methods=['POST'])
def add_inspection():
    """
    Receive inspection data from edge devices
    Expected payload: {device_id, frame_id, is_defect, class, confidence, timestamp}
    """
    try:
        data = request.json
        
        # Validate required fields
        required = ['device_id', 'is_defect', 'confidence']
        if not all(field in data for field in required):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Store inspection
        data_store.add_inspection(data)
        
        # Check for alerts
        if data.get('alert'):
            data_store.add_alert(data['alert'])
        
        return jsonify({
            'status': 'success',
            'message': 'Inspection recorded'
        }), 201
        
    except Exception as e:
        logger.error(f"Error adding inspection: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/inspections', methods=['GET'])
def get_inspections():
    """
    Get recent inspections
    Query params: limit (default 100), device_id (optional)
    """
    limit = request.args.get('limit', 100, type=int)
    device_id = request.args.get('device_id')
    
    inspections = data_store.get_recent_inspections(limit=limit, device_id=device_id)
    
    return jsonify({
        'count': len(inspections),
        'inspections': inspections
    })


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """
    Get inspection statistics
    Query params: hours (default 24)
    """
    hours = request.args.get('hours', 24, type=int)
    stats = data_store.get_statistics(hours=hours)
    
    return jsonify(stats)


@app.route('/api/trends', methods=['GET'])
def get_trends():
    """
    Get hourly trends
    Query params: hours (default 24)
    """
    hours = request.args.get('hours', 24, type=int)
    trends = data_store.get_hourly_trends(hours=hours)
    
    return jsonify({
        'period_hours': hours,
        'trends': trends
    })


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get active alerts"""
    active_alerts = data_store.get_active_alerts()
    
    return jsonify({
        'count': len(active_alerts),
        'alerts': active_alerts
    })


@app.route('/api/devices', methods=['GET'])
def get_devices():
    """Get all device statuses"""
    devices = data_store.get_all_devices()
    
    return jsonify({
        'count': len(devices),
        'devices': devices
    })


@app.route('/api/devices/<device_id>/status', methods=['POST'])
def update_device_status_endpoint(device_id):
    """Update device status"""
    try:
        status = request.json
        data_store.update_device_status(device_id, status)
        
        return jsonify({
            'status': 'success',
            'message': f'Status updated for device {device_id}'
        })
        
    except Exception as e:
        logger.error(f"Error updating device status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get system configuration"""
    return jsonify(system_config)


@app.route('/api/config', methods=['PUT'])
def update_config():
    """Update system configuration"""
    try:
        updates = request.json
        system_config.update(updates)
        
        return jsonify({
            'status': 'success',
            'config': system_config
        })
        
    except Exception as e:
        logger.error(f"Error updating config: {e}")
        return jsonify({'error': str(e)}), 500


# Simulated data generator for demo
def generate_demo_data():
    """Generate simulated inspection data"""
    import random
    
    while True:
        # Simulate inspection
        inspection = {
            'device_id': 'edge-001',
            'frame_id': len(inspection_data),
            'is_defect': random.random() < 0.08,  # 8% defect rate
            'class': 'DEFECT' if random.random() < 0.08 else 'OK',
            'confidence': random.uniform(0.75, 0.99),
            'timestamp': datetime.now().isoformat()
        }
        
        data_store.add_inspection(inspection)
        
        # Update device status
        status = {
            'status': 'running',
            'uptime_seconds': len(inspection_data) * 0.1,
            'frames_processed': len(inspection_data),
            'processing_fps': 10.0
        }
        data_store.update_device_status('edge-001', status)
        
        time.sleep(0.1)  # 10 FPS simulation


if __name__ == '__main__':
    # Start demo data generator in background
    demo_thread = threading.Thread(target=generate_demo_data, daemon=True)
    demo_thread.start()
    
    logger.info("Starting VisionGuard Backend API on port 5000")
    app.run(host='0.0.0.0', port=5000, debug=False)

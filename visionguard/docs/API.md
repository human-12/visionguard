# VisionGuard API Documentation

## Overview

The VisionGuard API provides RESTful endpoints for managing and monitoring the quality control system. All endpoints return JSON responses and support CORS for web dashboard integration.

**Base URL**: `http://localhost:5000/api`

**Version**: 1.0.0

## Authentication

Currently, the API is open for development. For production deployment, implement JWT-based authentication:

```http
Authorization: Bearer <your_jwt_token>
```

## Endpoints

### Health Check

Check API health status.

**Endpoint**: `GET /health`

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2025-12-30T10:30:00Z",
  "version": "1.0.0"
}
```

---

### Statistics

Get inspection statistics for a specified time period.

**Endpoint**: `GET /statistics`

**Query Parameters**:
- `hours` (optional, default: 24): Number of hours to include in statistics

**Example Request**:
```bash
curl http://localhost:5000/api/statistics?hours=24
```

**Response**:
```json
{
  "total_inspections": 4832,
  "defects_detected": 387,
  "defect_rate": 8.01,
  "pass_rate": 91.99,
  "average_confidence": 0.9234,
  "uptime_hours": 24
}
```

---

### Inspections - List

Retrieve recent inspection records.

**Endpoint**: `GET /inspections`

**Query Parameters**:
- `limit` (optional, default: 100): Maximum number of inspections to return
- `device_id` (optional): Filter by specific device

**Example Request**:
```bash
curl "http://localhost:5000/api/inspections?limit=50&device_id=edge-001"
```

**Response**:
```json
{
  "count": 50,
  "inspections": [
    {
      "id": "uuid-here",
      "device_id": "edge-001",
      "frame_id": 1523,
      "is_defect": false,
      "class": "OK",
      "confidence": 0.9567,
      "timestamp": "2025-12-30T10:25:33Z",
      "stored_at": "2025-12-30T10:25:34Z"
    },
    {
      "id": "uuid-here",
      "device_id": "edge-001",
      "frame_id": 1522,
      "is_defect": true,
      "class": "DEFECT",
      "confidence": 0.8234,
      "timestamp": "2025-12-30T10:25:32Z",
      "stored_at": "2025-12-30T10:25:33Z"
    }
  ]
}
```

---

### Inspections - Create

Submit a new inspection result (typically called by edge devices).

**Endpoint**: `POST /inspections`

**Request Body**:
```json
{
  "device_id": "edge-001",
  "frame_id": 1524,
  "is_defect": true,
  "class": "DEFECT",
  "confidence": 0.8567,
  "timestamp": "2025-12-30T10:30:00Z",
  "probabilities": {
    "OK": 0.1433,
    "DEFECT": 0.8567
  }
}
```

**Required Fields**:
- `device_id`: String identifying the edge device
- `is_defect`: Boolean indicating if defect was detected
- `confidence`: Float between 0 and 1

**Optional Fields**:
- `frame_id`: Integer frame number
- `class`: String classification result
- `timestamp`: ISO 8601 timestamp
- `probabilities`: Object with class probabilities
- `alert`: Alert object if threshold exceeded

**Example Request**:
```bash
curl -X POST http://localhost:5000/api/inspections \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "edge-001",
    "is_defect": false,
    "confidence": 0.95,
    "class": "OK"
  }'
```

**Response**:
```json
{
  "status": "success",
  "message": "Inspection recorded"
}
```

---

### Trends

Get hourly inspection trends.

**Endpoint**: `GET /trends`

**Query Parameters**:
- `hours` (optional, default: 24): Number of hours of trend data

**Example Request**:
```bash
curl http://localhost:5000/api/trends?hours=24
```

**Response**:
```json
{
  "period_hours": 24,
  "trends": [
    {
      "timestamp": "2025-12-30 08:00",
      "total": 320,
      "defects": 28,
      "pass": 292,
      "defect_rate": 8.75
    },
    {
      "timestamp": "2025-12-30 09:00",
      "total": 315,
      "defects": 23,
      "pass": 292,
      "defect_rate": 7.30
    }
  ]
}
```

---

### Alerts

Get active alerts from the system.

**Endpoint**: `GET /alerts`

**Example Request**:
```bash
curl http://localhost:5000/api/alerts
```

**Response**:
```json
{
  "count": 2,
  "alerts": [
    {
      "id": "uuid-here",
      "type": "HIGH_DEFECT_RATE",
      "severity": "WARNING",
      "message": "High defect rate detected: 12.5%",
      "defect_rate": 0.125,
      "window_size": 100,
      "timestamp": "2025-12-30T10:20:00Z",
      "created_at": "2025-12-30T10:20:01Z"
    }
  ]
}
```

**Alert Severity Levels**:
- `INFO`: Informational only
- `WARNING`: Attention needed (5-10% defect rate)
- `CRITICAL`: Immediate action required (>10% defect rate)

---

### Devices

List all connected edge devices and their status.

**Endpoint**: `GET /devices`

**Example Request**:
```bash
curl http://localhost:5000/api/devices
```

**Response**:
```json
{
  "count": 2,
  "devices": {
    "edge-001": {
      "status": "running",
      "uptime_seconds": 86400,
      "frames_processed": 259200,
      "processing_fps": 10.5,
      "last_update": "2025-12-30T10:30:00Z"
    },
    "edge-002": {
      "status": "running",
      "uptime_seconds": 43200,
      "frames_processed": 129600,
      "processing_fps": 10.2,
      "last_update": "2025-12-30T10:29:58Z"
    }
  }
}
```

---

### Device Status Update

Update the status of a specific device (typically called by edge devices).

**Endpoint**: `POST /devices/{device_id}/status`

**URL Parameters**:
- `device_id`: Device identifier

**Request Body**:
```json
{
  "status": "running",
  "uptime_seconds": 86400,
  "frames_processed": 259200,
  "processing_fps": 10.5,
  "detection_stats": {
    "total_inspections": 259200,
    "defects_detected": 20736,
    "defect_rate": 8.0
  }
}
```

**Example Request**:
```bash
curl -X POST http://localhost:5000/api/devices/edge-001/status \
  -H "Content-Type: application/json" \
  -d '{
    "status": "running",
    "uptime_seconds": 86400,
    "processing_fps": 10.5
  }'
```

**Response**:
```json
{
  "status": "success",
  "message": "Status updated for device edge-001"
}
```

---

### Configuration - Get

Retrieve system configuration.

**Endpoint**: `GET /config`

**Example Request**:
```bash
curl http://localhost:5000/api/config
```

**Response**:
```json
{
  "detection_threshold": 0.7,
  "alert_threshold": 0.05,
  "max_stored_inspections": 10000
}
```

---

### Configuration - Update

Update system configuration.

**Endpoint**: `PUT /config`

**Request Body**:
```json
{
  "detection_threshold": 0.75,
  "alert_threshold": 0.06
}
```

**Example Request**:
```bash
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{
    "detection_threshold": 0.75
  }'
```

**Response**:
```json
{
  "status": "success",
  "config": {
    "detection_threshold": 0.75,
    "alert_threshold": 0.05,
    "max_stored_inspections": 10000
  }
}
```

---

## Error Responses

All endpoints return appropriate HTTP status codes and error messages:

**400 Bad Request**:
```json
{
  "error": "Missing required fields"
}
```

**404 Not Found**:
```json
{
  "error": "Resource not found"
}
```

**500 Internal Server Error**:
```json
{
  "error": "Internal server error message"
}
```

---

## Rate Limiting

Current implementation has no rate limiting. For production:

- Implement rate limiting per device/IP
- Suggested: 1000 requests per minute per device
- Use Redis for distributed rate limiting

---

## Webhooks

Configure webhooks to receive real-time notifications:

**Alert Webhook**:
```json
POST https://your-server.com/webhook/alert
{
  "device_id": "edge-001",
  "alert": {
    "type": "HIGH_DEFECT_RATE",
    "severity": "CRITICAL",
    "message": "Defect rate exceeded 10%"
  },
  "timestamp": "2025-12-30T10:30:00Z"
}
```

---

## WebSocket Support (Future)

Real-time updates will be available via WebSocket:

```javascript
const ws = new WebSocket('ws://localhost:5000/ws');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('New inspection:', data);
};
```

---

## SDK Examples

### Python
```python
import requests

# Get statistics
response = requests.get('http://localhost:5000/api/statistics')
stats = response.json()
print(f"Defect rate: {stats['defect_rate']}%")

# Post inspection
inspection = {
    'device_id': 'edge-001',
    'is_defect': False,
    'confidence': 0.95
}
response = requests.post(
    'http://localhost:5000/api/inspections',
    json=inspection
)
```

### JavaScript
```javascript
// Get statistics
fetch('http://localhost:5000/api/statistics')
  .then(res => res.json())
  .then(stats => {
    console.log(`Defect rate: ${stats.defect_rate}%`);
  });

// Post inspection
fetch('http://localhost:5000/api/inspections', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    device_id: 'edge-001',
    is_defect: false,
    confidence: 0.95
  })
});
```

### cURL
```bash
# Get statistics
curl http://localhost:5000/api/statistics | jq

# Post inspection
curl -X POST http://localhost:5000/api/inspections \
  -H "Content-Type: application/json" \
  -d '{"device_id":"edge-001","is_defect":false,"confidence":0.95}'
```

---

## Testing

Use the provided test script to verify API functionality:

```bash
cd backend
python test_api.py
```

Or use the interactive API documentation (coming soon):
```
http://localhost:5000/docs
```

---

## Support

For API questions or issues:
- GitHub Issues: https://github.com/yourusername/visionguard/issues
- Email: api-support@visionguard.ai
- Documentation: https://docs.visionguard.ai

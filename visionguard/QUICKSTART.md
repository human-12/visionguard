# VisionGuard - Quick Start Guide

Get up and running with VisionGuard in 5 minutes!

## What is VisionGuard?

VisionGuard is an automated quality control system that uses computer vision to detect defects in manufacturing lines in real-time. It provides:

- **Real-time defect detection** using deep learning
- **Edge processing** for low latency
- **Cloud sync** for analytics and monitoring
- **Live dashboard** for operators

## 🚀 Three Ways to Run VisionGuard

### Option 1: Docker (Recommended)

**Requirements**: Docker and Docker Compose installed

```bash
cd visionguard
./start.sh
```

Then open http://localhost:3000 in your browser!

### Option 2: Quick Demo (No Camera Needed)

**Requirements**: Python 3.10+

```bash
cd visionguard

# Install dependencies
pip install -r edge-service/requirements.txt
pip install flask flask-cors

# Run demo
python demo.py
```

This runs a simulation with synthetic data. Open http://localhost:3000 to see the dashboard.

### Option 3: Manual Setup

**Backend**:
```bash
cd visionguard/backend
pip install flask flask-cors
python app.py
```

**Edge Service**:
```bash
cd visionguard/edge-service
pip install -r requirements.txt
python edge_processor.py
```

**Dashboard**:
```bash
cd visionguard/dashboard
python -m http.server 3000
```

Open http://localhost:3000

## 📊 What You'll See

The dashboard shows:

1. **Metrics Cards**
   - Total inspections processed
   - Pass rate percentage
   - Defect rate percentage
   - Average confidence score

2. **Trend Chart**
   - Hourly inspection trends
   - Defects vs passed units over time

3. **Live Feed**
   - Real-time inspection results
   - Classification (OK/DEFECT)
   - Confidence scores

4. **Alerts**
   - Automatic alerts when defect rates spike
   - Severity indicators (WARNING/CRITICAL)

## 🎯 Key Features

### Edge Service
- PyTorch-based CNN for defect detection
- OpenCV for image processing
- ResNet50 backbone with custom head
- Attention maps for defect localization
- ~10 FPS processing speed

### Backend API
- RESTful API for data management
- Real-time statistics calculation
- Alert system for anomalies
- AWS IoT integration for cloud sync

### Dashboard
- Industrial dark theme UI
- Real-time updates (3 second refresh)
- Responsive design
- Trend visualization with Recharts

## 🔧 Configuration

Edit environment variables in `.env`:

```bash
DEVICE_ID=edge-001              # Unique device identifier
CAMERA_SOURCE=0                 # Camera device (0 for webcam)
DETECTION_THRESHOLD=0.7         # Confidence threshold (0-1)
BACKEND_URL=http://localhost:5000
```

## 📚 Documentation

- **README.md** - Complete project documentation
- **docs/API.md** - REST API reference
- **docs/DEPLOYMENT.md** - Production deployment guide

## 🔗 API Endpoints

**Base URL**: http://localhost:5000/api

- `GET /statistics` - Get inspection statistics
- `GET /inspections` - List recent inspections
- `GET /trends` - Get hourly trends
- `GET /alerts` - Get active alerts
- `GET /devices` - List all devices
- `POST /inspections` - Submit inspection result

## 🎨 Customization

### Adjust Detection Threshold

```bash
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"detection_threshold": 0.8}'
```

### Change Alert Threshold

```bash
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"alert_threshold": 0.10}'
```

## 🐛 Troubleshooting

### Port Already in Use
If port 5000 or 3000 is already in use, change it in `docker-compose.yml`:
```yaml
ports:
  - "5001:5000"  # Change 5001 to any available port
```

### Camera Not Found
For simulation without a camera, the system will automatically generate synthetic data.

To use a real camera:
```bash
# List available cameras
ls /dev/video*

# Set in .env
CAMERA_SOURCE=0  # or 1, 2, etc.
```

### Dependencies Issues
```bash
# Reinstall dependencies
pip install --force-reinstall -r edge-service/requirements.txt
```

## 📈 Next Steps

1. **Review the Dashboard** - Familiarize yourself with the metrics
2. **Test with Real Camera** - Connect a USB camera
3. **Configure AWS IoT** - Set up cloud sync (see DEPLOYMENT.md)
4. **Train Custom Model** - Use your own manufacturing data
5. **Deploy to Production** - Follow the deployment guide

## 💡 Tips

- The system works best with consistent lighting
- Position camera perpendicular to production line
- Adjust threshold based on your defect tolerance
- Monitor FPS to ensure real-time processing
- Use GPU acceleration for higher throughput

## 🤝 Need Help?

- GitHub Issues: Report bugs or request features
- Documentation: Check docs/ folder
- Email: support@visionguard.ai

## 📄 License

MIT License - See LICENSE file for details

---

**Happy Manufacturing! 🏭**

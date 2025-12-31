# VisionGuard Deployment Guide

Complete guide for deploying VisionGuard in production environments.

## Table of Contents

1. [Deployment Overview](#deployment-overview)
2. [Prerequisites](#prerequisites)
3. [Edge Device Setup](#edge-device-setup)
4. [Cloud Infrastructure](#cloud-infrastructure)
5. [Docker Deployment](#docker-deployment)
6. [Manual Deployment](#manual-deployment)
7. [AWS IoT Configuration](#aws-iot-configuration)
8. [Production Best Practices](#production-best-practices)
9. [Monitoring and Logging](#monitoring-and-logging)
10. [Troubleshooting](#troubleshooting)

---

## Deployment Overview

VisionGuard consists of three main components:

1. **Edge Service**: Computer vision processing on manufacturing floor
2. **Backend API**: Cloud-based data aggregation and analytics
3. **Dashboard**: Web interface for monitoring

### Architecture Choices

**Deployment Model**:
- Edge devices run at manufacturing facilities
- Backend API in cloud (AWS, Azure, GCP)
- Dashboard served via CDN or cloud hosting

**Scaling**:
- Horizontal: Multiple edge devices per facility
- Vertical: GPU acceleration for edge inference
- Cloud: Auto-scaling backend based on device count

---

## Prerequisites

### Hardware Requirements

**Edge Device (per production line)**:
- CPU: Intel i5/i7 or AMD Ryzen 5/7 (4+ cores)
- RAM: 8GB minimum, 16GB recommended
- Storage: 50GB SSD
- Camera: USB 3.0 or GigE industrial camera (720p+)
- GPU: Optional NVIDIA GPU for acceleration
- Network: Ethernet connection (1 Gbps preferred)

**Cloud Infrastructure**:
- AWS account with IoT Core access
- EC2 instance (t3.medium or larger)
- S3 bucket for data storage
- RDS instance for production database (optional)

### Software Requirements

- Docker 20.10+
- Docker Compose 1.29+
- Python 3.10+
- Node.js 16+ (for dashboard development)
- AWS CLI configured

---

## Edge Device Setup

### 1. Operating System Installation

Ubuntu 20.04 LTS or 22.04 LTS recommended:

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y \
    build-essential \
    python3.10 \
    python3-pip \
    git \
    curl \
    wget
```

### 2. Camera Configuration

**USB Camera**:
```bash
# List available cameras
v4l2-ctl --list-devices

# Test camera
ffplay /dev/video0
```

**IP Camera**:
```bash
# Test RTSP stream
ffplay rtsp://username:password@camera-ip:554/stream
```

### 3. Install Docker

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 4. Clone and Configure VisionGuard

```bash
# Clone repository
git clone https://github.com/yourusername/visionguard.git
cd visionguard

# Create environment file
cat > .env << EOF
DEVICE_ID=edge-001
CAMERA_SOURCE=0
DETECTION_THRESHOLD=0.7
BACKEND_URL=https://your-backend-api.com
AWS_IOT_ENDPOINT=xxxxx.iot.us-east-1.amazonaws.com
EOF
```

### 5. GPU Support (Optional)

For NVIDIA GPU acceleration:

```bash
# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Test GPU
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu20.04 nvidia-smi
```

Update `docker-compose.yml`:
```yaml
edge:
  runtime: nvidia
  environment:
    - NVIDIA_VISIBLE_DEVICES=all
```

---

## Cloud Infrastructure

### 1. AWS Setup

**Create EC2 Instance**:
```bash
# Launch Ubuntu instance
aws ec2 run-instances \
    --image-id ami-0c55b159cbfafe1f0 \
    --instance-type t3.medium \
    --key-name your-key \
    --security-group-ids sg-xxxxx \
    --subnet-id subnet-xxxxx
```

**Security Group Rules**:
- Port 5000: Backend API
- Port 3000: Dashboard
- Port 22: SSH (restrict to your IP)
- Port 443: HTTPS (with SSL/TLS)

### 2. Database Setup (Optional)

**PostgreSQL on RDS**:
```sql
-- Create database
CREATE DATABASE visionguard;

-- Create tables
CREATE TABLE inspections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_id VARCHAR(50) NOT NULL,
    frame_id INTEGER,
    is_defect BOOLEAN NOT NULL,
    confidence FLOAT NOT NULL,
    class VARCHAR(20),
    timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_device_timestamp ON inspections(device_id, timestamp);
CREATE INDEX idx_defect ON inspections(is_defect);
```

### 3. S3 Storage

```bash
# Create S3 bucket for model weights and logs
aws s3 mb s3://visionguard-models
aws s3 mb s3://visionguard-logs

# Upload model weights
aws s3 cp model_weights.pth s3://visionguard-models/
```

---

## Docker Deployment

### 1. Configure docker-compose.yml

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: ../docker/Dockerfile.backend
    ports:
      - "5000:5000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/visionguard
      - AWS_DEFAULT_REGION=us-east-1
      - REDIS_URL=redis://redis:6379
    restart: always
    
  edge:
    build:
      context: ./edge-service
      dockerfile: ../docker/Dockerfile.edge
    environment:
      - DEVICE_ID=${DEVICE_ID}
      - BACKEND_URL=${BACKEND_URL}
      - DETECTION_THRESHOLD=${DETECTION_THRESHOLD}
    devices:
      - /dev/video0:/dev/video0
    restart: always
    
  dashboard:
    image: nginx:alpine
    ports:
      - "3000:80"
    volumes:
      - ./dashboard:/usr/share/nginx/html:ro
    restart: always

  redis:
    image: redis:alpine
    restart: always

  db:
    image: postgres:14
    environment:
      - POSTGRES_DB=visionguard
      - POSTGRES_USER=visionguard
      - POSTGRES_PASSWORD=secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: always

volumes:
  postgres_data:
```

### 2. Deploy

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Check status
docker-compose ps
```

### 3. Enable Auto-Start on Boot

```bash
# Create systemd service
sudo cat > /etc/systemd/system/visionguard.service << EOF
[Unit]
Description=VisionGuard Quality Control System
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/visionguard
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
sudo systemctl enable visionguard
sudo systemctl start visionguard
```

---

## Manual Deployment

### 1. Backend Deployment

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export FLASK_APP=app.py
export FLASK_ENV=production

# Run with gunicorn
gunicorn --bind 0.0.0.0:5000 --workers 4 app:app
```

**With systemd**:
```bash
sudo cat > /etc/systemd/system/visionguard-backend.service << EOF
[Unit]
Description=VisionGuard Backend API
After=network.target

[Service]
User=visionguard
WorkingDirectory=/opt/visionguard/backend
Environment="PATH=/opt/visionguard/venv/bin"
ExecStart=/opt/visionguard/venv/bin/gunicorn --bind 0.0.0.0:5000 --workers 4 app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable visionguard-backend
sudo systemctl start visionguard-backend
```

### 2. Edge Service Deployment

```bash
cd edge-service

# Install dependencies
pip install -r requirements.txt

# Run edge processor
python edge_processor.py
```

**With systemd**:
```bash
sudo cat > /etc/systemd/system/visionguard-edge.service << EOF
[Unit]
Description=VisionGuard Edge Processor
After=network.target

[Service]
User=visionguard
WorkingDirectory=/opt/visionguard/edge-service
Environment="PATH=/opt/visionguard/venv/bin"
ExecStart=/opt/visionguard/venv/bin/python edge_processor.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable visionguard-edge
sudo systemctl start visionguard-edge
```

---

## AWS IoT Configuration

### 1. Create IoT Thing

```bash
# Create thing
aws iot create-thing --thing-name edge-001

# Create certificate
aws iot create-keys-and-certificate \
    --set-as-active \
    --certificate-pem-outfile edge-001-cert.pem \
    --public-key-outfile edge-001-public.pem \
    --private-key-outfile edge-001-private.pem

# Download root CA
curl https://www.amazontrust.com/repository/AmazonRootCA1.pem > AmazonRootCA1.pem
```

### 2. Create and Attach Policy

```bash
# Create policy
aws iot create-policy --policy-name VisionGuardEdgePolicy --policy-document '{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["iot:Connect", "iot:Publish", "iot:Subscribe", "iot:Receive"],
      "Resource": "*"
    }
  ]
}'

# Attach policy to certificate
aws iot attach-policy \
    --policy-name VisionGuardEdgePolicy \
    --target <certificate-arn>

# Attach certificate to thing
aws iot attach-thing-principal \
    --thing-name edge-001 \
    --principal <certificate-arn>
```

### 3. Configure Edge Device

```bash
# Copy certificates to edge device
scp edge-001-*.pem AmazonRootCA1.pem user@edge-device:/opt/visionguard/certs/

# Update .env file
echo "AWS_IOT_ENDPOINT=xxxxx.iot.us-east-1.amazonaws.com" >> .env
echo "AWS_CERT_PATH=/opt/visionguard/certs/edge-001-cert.pem" >> .env
echo "AWS_KEY_PATH=/opt/visionguard/certs/edge-001-private.pem" >> .env
echo "AWS_CA_PATH=/opt/visionguard/certs/AmazonRootCA1.pem" >> .env
```

---

## Production Best Practices

### Security

1. **Use HTTPS**: Deploy behind nginx with SSL certificates
2. **Firewall**: Restrict access to necessary ports only
3. **Authentication**: Implement JWT for API access
4. **Certificate Rotation**: Rotate AWS IoT certificates regularly
5. **Secrets Management**: Use AWS Secrets Manager or HashiCorp Vault

### High Availability

1. **Load Balancing**: Use AWS ALB for backend
2. **Auto-Scaling**: Configure EC2 auto-scaling groups
3. **Database Replication**: Multi-AZ RDS deployment
4. **Edge Redundancy**: Multiple edge devices per line

### Monitoring

1. **CloudWatch**: Monitor EC2 and IoT metrics
2. **Prometheus**: Scrape application metrics
3. **Grafana**: Visualize system health
4. **AlertManager**: Configure alerts for failures

### Backup

```bash
# Backup database
pg_dump visionguard > backup_$(date +%Y%m%d).sql

# Backup to S3
aws s3 cp backup_$(date +%Y%m%d).sql s3://visionguard-backups/
```

---

## Monitoring and Logging

### Application Logs

```bash
# View edge service logs
journalctl -u visionguard-edge -f

# View backend logs
journalctl -u visionguard-backend -f

# Docker logs
docker-compose logs -f edge
docker-compose logs -f backend
```

### Metrics Collection

```python
# Add to edge_processor.py
from prometheus_client import Counter, Gauge, start_http_server

inspections_total = Counter('inspections_total', 'Total inspections')
defects_detected = Counter('defects_detected', 'Total defects')
processing_fps = Gauge('processing_fps', 'Processing FPS')

# Start metrics server
start_http_server(8000)
```

### Dashboard Setup

Deploy Grafana with pre-built dashboards:

```bash
docker run -d -p 3001:3000 \
    -e "GF_SECURITY_ADMIN_PASSWORD=admin" \
    grafana/grafana
```

---

## Troubleshooting

### Edge Device Issues

**Camera not detected**:
```bash
# Check camera
ls -l /dev/video*
v4l2-ctl --list-devices

# Check permissions
sudo usermod -aG video $USER
```

**Low FPS**:
```bash
# Check CPU usage
htop

# Enable GPU acceleration
# See GPU Support section above
```

**Model loading fails**:
```bash
# Download model weights
aws s3 cp s3://visionguard-models/model_weights.pth ./

# Verify file
ls -lh model_weights.pth
```

### Backend Issues

**Database connection fails**:
```bash
# Test connection
psql -h db-host -U visionguard -d visionguard

# Check network
telnet db-host 5432
```

**High memory usage**:
```bash
# Limit inspection storage
# Update config: max_stored_inspections = 1000
curl -X PUT http://localhost:5000/api/config \
    -H "Content-Type: application/json" \
    -d '{"max_stored_inspections": 1000}'
```

### AWS IoT Issues

**Connection fails**:
```bash
# Test MQTT connection
mosquitto_pub -h xxxxx.iot.us-east-1.amazonaws.com -p 8883 \
    --cafile AmazonRootCA1.pem \
    --cert edge-001-cert.pem \
    --key edge-001-private.pem \
    -t test -m "hello"
```

**Certificate expired**:
```bash
# Check expiration
openssl x509 -in edge-001-cert.pem -noout -dates

# Rotate certificate (see AWS IoT Configuration)
```

---

## Scaling Recommendations

### Small Deployment (1-5 production lines)
- Single EC2 instance for backend
- SQLite or single RDS instance
- Individual edge devices per line

### Medium Deployment (5-20 production lines)
- Load-balanced backend (2+ EC2 instances)
- RDS with read replicas
- Redis for caching
- CloudFront for dashboard

### Large Deployment (20+ production lines)
- Auto-scaling backend cluster
- Multi-AZ RDS with replicas
- ElastiCache Redis cluster
- Multiple S3 buckets by region
- Lambda for data processing

---

## Support

For deployment assistance:
- Documentation: https://docs.visionguard.ai
- GitHub Issues: https://github.com/yourusername/visionguard/issues
- Email: deploy@visionguard.ai
- Professional Services: enterprise@visionguard.ai

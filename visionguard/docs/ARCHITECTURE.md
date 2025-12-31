# VisionGuard System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         MANUFACTURING FLOOR                              │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                         EDGE DEVICE                              │   │
│  │  ┌────────────┐     ┌─────────────────┐     ┌───────────────┐  │   │
│  │  │  CAMERA    │────▶│  IMAGE CAPTURE  │────▶│  PREPROCESSING│  │   │
│  │  │  (USB/IP)  │     │  OpenCV Pipeline│     │   Resize/Norm │  │   │
│  │  └────────────┘     └─────────────────┘     └───────┬───────┘  │   │
│  │                                                       │          │   │
│  │                     ┌─────────────────────────────────▼───────┐ │   │
│  │                     │     DEFECT DETECTION MODEL            │ │   │
│  │                     │  ┌──────────────────────────────┐     │ │   │
│  │                     │  │  ResNet50 Backbone           │     │ │   │
│  │                     │  │  (Pretrained on ImageNet)    │     │ │   │
│  │                     │  └──────────────┬───────────────┘     │ │   │
│  │                     │                 │                     │ │   │
│  │                     │  ┌──────────────▼───────────────┐     │ │   │
│  │                     │  │  Custom Classification Head  │     │ │   │
│  │                     │  │  - FC Layer (2048 → 512)     │     │ │   │
│  │                     │  │  - ReLU + Dropout            │     │ │   │
│  │                     │  │  - FC Layer (512 → 128)      │     │ │   │
│  │                     │  │  - FC Layer (128 → 2)        │     │ │   │
│  │                     │  └──────────────┬───────────────┘     │ │   │
│  │                     │                 │                     │ │   │
│  │                     │  ┌──────────────▼───────────────┐     │ │   │
│  │                     │  │  Attention Module            │     │ │   │
│  │                     │  │  (Defect Localization)       │     │ │   │
│  │                     │  └──────────────────────────────┘     │ │   │
│  │                     └───────────────────────────────────────┘ │   │
│  │                                        │                       │   │
│  │  ┌─────────────────────────────────────▼─────────────────┐   │   │
│  │  │              EDGE PROCESSOR                           │   │   │
│  │  │  - Result Aggregation                                 │   │   │
│  │  │  - Statistics Calculation                             │   │   │
│  │  │  - Alert Detection                                    │   │   │
│  │  │  - Local Caching                                      │   │   │
│  │  └─────┬─────────────────────────────────────────────────┘   │   │
│  │        │                                                      │   │
│  └────────┼──────────────────────────────────────────────────────┘   │
└───────────┼──────────────────────────────────────────────────────────┘
            │
            │ HTTP/MQTT
            │
┌───────────▼──────────────────────────────────────────────────────────┐
│                              CLOUD LAYER                              │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                        AWS IoT CORE                            │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │  │
│  │  │ Device       │  │ IoT Rules    │  │ Message      │       │  │
│  │  │ Registry     │  │ Engine       │  │ Broker       │       │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘       │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                │                                      │
│  ┌─────────────────────────────┼─────────────────────────────────┐  │
│  │         BACKEND API (Flask)  │                                 │  │
│  │  ┌─────────────────────┐    │   ┌─────────────────────────┐  │  │
│  │  │  REST Endpoints     │◀───┴──▶│  Data Store             │  │  │
│  │  │  - /statistics      │         │  - Inspections          │  │  │
│  │  │  - /inspections     │         │  - Device Status        │  │  │
│  │  │  - /trends          │         │  - Alerts               │  │  │
│  │  │  - /alerts          │         │  - Configuration        │  │  │
│  │  │  - /devices         │         │  (In-memory / PostgreSQL)│  │  │
│  │  └─────────────────────┘         └─────────────────────────┘  │  │
│  │                                                                 │  │
│  │  ┌──────────────────────────────────────────────────────────┐ │  │
│  │  │            ANALYTICS & PROCESSING                        │ │  │
│  │  │  - Trend Calculation                                     │ │  │
│  │  │  - Alert Generation                                      │ │  │
│  │  │  - Statistical Analysis                                  │ │  │
│  │  └──────────────────────────────────────────────────────────┘ │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                │                                       │
└────────────────────────────────┼───────────────────────────────────────┘
                                 │ HTTP/WebSocket
                                 │
┌────────────────────────────────▼───────────────────────────────────────┐
│                          PRESENTATION LAYER                            │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                    WEB DASHBOARD (React)                       │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │   │
│  │  │  Metrics     │  │  Trends      │  │  Live Feed   │        │   │
│  │  │  Display     │  │  Chart       │  │  Monitor     │        │   │
│  │  │  - Total     │  │  - Hourly    │  │  - Real-time │        │   │
│  │  │  - Pass Rate │  │  - Defects   │  │  - Results   │        │   │
│  │  │  - Defects   │  │  - Pass      │  │  - Status    │        │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘        │   │
│  │                                                                │   │
│  │  ┌──────────────────────────────────────────────────────────┐ │   │
│  │  │                   ALERT PANEL                            │ │   │
│  │  │  - Active Alerts                                         │ │   │
│  │  │  - Severity Indicators                                   │ │   │
│  │  │  - Notification System                                   │ │   │
│  │  └──────────────────────────────────────────────────────────┘ │   │
│  └────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
1. IMAGE ACQUISITION
   Camera → Frame Buffer → OpenCV Capture
   ↓
2. PREPROCESSING
   Resize (224x224) → Normalize → Tensor Conversion
   ↓
3. INFERENCE
   PyTorch Model → Classification + Attention Map
   ↓
4. POST-PROCESSING
   Confidence Thresholding → Result Generation
   ↓
5. LOCAL PROCESSING
   Statistics Update → Alert Check → Caching
   ↓
6. CLOUD SYNC
   MQTT Publish → IoT Core → Backend API
   ↓
7. STORAGE & ANALYSIS
   Database Write → Trend Calculation → Analytics
   ↓
8. PRESENTATION
   API Response → Dashboard Update → User Display
```

## Component Details

### Edge Device Components

**1. Camera Interface**
- Input: USB Camera / IP Camera / Video File
- Output: Raw frames (BGR format)
- Rate: 30 FPS target
- Resolution: 1280x720 recommended

**2. Defect Detection Model**
- Framework: PyTorch 2.0+
- Architecture: ResNet50 + Custom Head
- Input: 224x224 RGB tensor
- Output: 
  - Classification logits [batch, 2]
  - Attention map [batch, 1, H, W]
- Inference time: <50ms per frame
- Memory: ~500MB

**3. Edge Processor**
- Threading: Multi-threaded for camera + inference
- Buffering: Frame queue (max 30 frames)
- Statistics: Running counters and metrics
- Alert Logic: Sliding window defect rate check
- Queue: Results queue for cloud sync (100 items)

**4. Cloud Sync Module**
- Protocol: MQTT over TLS 1.2
- Topics:
  - Inspections: `visionguard/{device_id}/inspections`
  - Status: `visionguard/{device_id}/status`
  - Alerts: `visionguard/{device_id}/alerts`
- QoS: At least once (QoS 1)
- Retry: 3 attempts with exponential backoff

### Backend Components

**1. REST API**
- Framework: Flask 2.3+
- CORS: Enabled for web dashboard
- Endpoints: 10 RESTful routes
- Rate limiting: TBD (production)
- Authentication: JWT (production)

**2. Data Store**
- Development: In-memory Python dictionaries
- Production: PostgreSQL / MongoDB
- Caching: Redis for hot data
- Retention: Configurable (default 10K records)

**3. Analytics Engine**
- Trend calculation: Hourly aggregation
- Alert detection: Threshold-based rules
- Statistics: Real-time computation
- Webhooks: External notification support

### Dashboard Components

**1. React Application**
- Framework: React 18
- State: useState/useEffect hooks
- Updates: Polling (3 second interval)
- Charts: Recharts library
- Styling: Custom CSS with industrial theme

**2. UI Elements**
- Metrics cards (4): Key performance indicators
- Trend chart: 24-hour visualization
- Live feed: Recent inspections list
- Alert panel: Active alert display

## Network Architecture

```
┌──────────────────┐         ┌──────────────────┐
│  Edge Device     │         │  Cloud Backend   │
│  (Local Network) │         │  (AWS/Public)    │
│                  │         │                  │
│  IP: 10.0.1.x    │         │  IP: Public      │
│  Port: 8080      │◀───────▶│  Port: 5000      │
│                  │  HTTPS  │                  │
│  MQTT: 8883      │◀───────▶│  IoT: 8883       │
└──────────────────┘         └──────────────────┘
         │                            │
         └────────────┬───────────────┘
                      │
         ┌────────────▼────────────┐
         │  Dashboard (CDN/S3)     │
         │  Port: 3000 / 443       │
         └─────────────────────────┘
```

## Security Architecture

```
┌─────────────────────────────────────────────────┐
│              SECURITY LAYERS                    │
├─────────────────────────────────────────────────┤
│  1. DEVICE AUTHENTICATION                       │
│     - X.509 Certificates (AWS IoT)              │
│     - Mutual TLS (mTLS)                         │
│                                                 │
│  2. DATA ENCRYPTION                             │
│     - TLS 1.2+ for all communications           │
│     - At-rest: AES-256 (optional)               │
│                                                 │
│  3. API SECURITY                                │
│     - JWT tokens (production)                   │
│     - Rate limiting                             │
│     - CORS configuration                        │
│                                                 │
│  4. NETWORK ISOLATION                           │
│     - Edge devices on isolated VLAN             │
│     - Firewall rules                            │
│     - VPC security groups (AWS)                 │
└─────────────────────────────────────────────────┘
```

## Scalability Architecture

```
SMALL DEPLOYMENT (1-5 lines)
├── Single Edge Device per Line
├── Single Backend Instance
└── SQLite / In-memory Storage

MEDIUM DEPLOYMENT (5-20 lines)
├── Multiple Edge Devices
├── Load-balanced Backend (2-3 instances)
├── PostgreSQL with Replicas
└── Redis Caching Layer

LARGE DEPLOYMENT (20+ lines)
├── Edge Device Clusters
├── Auto-scaling Backend (5-10 instances)
├── Multi-region Database
├── ElastiCache Redis
├── CloudFront CDN
└── Lambda Functions for Analytics
```

## Monitoring & Observability

```
┌──────────────────────────────────────────────┐
│  METRICS COLLECTION                          │
├──────────────────────────────────────────────┤
│  Edge Device Metrics:                        │
│    - Processing FPS                          │
│    - Defect Rate                             │
│    - Confidence Scores                       │
│    - CPU/Memory Usage                        │
│    - Camera Status                           │
│                                              │
│  Backend Metrics:                            │
│    - Request Rate                            │
│    - Response Time                           │
│    - Error Rate                              │
│    - Database Connections                    │
│    - Queue Depth                             │
│                                              │
│  Cloud Metrics:                              │
│    - MQTT Messages/sec                       │
│    - IoT Rule Executions                     │
│    - Data Transfer                           │
└──────────────────────────────────────────────┘
```

## Technology Stack Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Edge Inference** | PyTorch 2.0+ | Deep learning framework |
| **Image Processing** | OpenCV 4.8+ | Computer vision operations |
| **Edge Runtime** | Python 3.10+ | Application runtime |
| **Backend API** | Flask 2.3+ | REST API server |
| **Message Broker** | AWS IoT Core | Device-cloud communication |
| **Database** | PostgreSQL / In-memory | Data persistence |
| **Caching** | Redis | Performance optimization |
| **Frontend** | React 18 | Web dashboard |
| **Visualization** | Recharts | Data charts |
| **Containerization** | Docker | Deployment packaging |
| **Orchestration** | Docker Compose | Multi-container management |

---

**For detailed deployment instructions, see DEPLOYMENT.md**

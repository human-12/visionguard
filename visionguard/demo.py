#!/usr/bin/env python3
"""
VisionGuard Quick Demo
Runs a simulation without requiring cameras or full deployment
"""

import sys
import os
import time
import threading
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'edge-service'))

print("=" * 60)
print("  VisionGuard Quality Control System - DEMO MODE")
print("=" * 60)
print()

# Start backend in a thread
def run_backend():
    print("🌐 Starting Backend API...")
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))
    from backend.app import app
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)

backend_thread = threading.Thread(target=run_backend, daemon=True)
backend_thread.start()

# Wait for backend to start
time.sleep(3)
print("✓ Backend API started on http://localhost:5000")
print()

# Run edge processor simulation
print("🎥 Starting Edge Processor (Simulation Mode)...")
time.sleep(1)

from edge_service.edge_processor import EdgeProcessor

processor = EdgeProcessor(camera_source=0, detection_threshold=0.7)

print("✓ Edge Processor initialized")
print()
print("Running simulation with synthetic data...")
print("This will process 500 frames and demonstrate the system.")
print()

try:
    processor.simulate_production_run(num_frames=500)
    
    print()
    print("=" * 60)
    print("  SIMULATION COMPLETE")
    print("=" * 60)
    print()
    
    status = processor.get_status()
    stats = status['detection_stats']
    
    print("Final Statistics:")
    print(f"  Total Inspections: {stats['total_inspections']}")
    print(f"  Defects Detected:  {stats['defects_detected']}")
    print(f"  Defect Rate:       {stats['defect_rate']}%")
    print(f"  Pass Rate:         {stats['pass_rate']}%")
    print(f"  Avg Confidence:    {stats['average_confidence'] * 100:.2f}%")
    print()
    print("Dashboard is available at: http://localhost:3000")
    print("Backend API is available at: http://localhost:5000/api")
    print()
    print("Press Ctrl+C to stop the demo")
    print()
    
    # Keep backend running
    while True:
        time.sleep(1)
        
except KeyboardInterrupt:
    print()
    print("Stopping demo...")
    processor.stop()
    print("Demo stopped. Thank you for trying VisionGuard!")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

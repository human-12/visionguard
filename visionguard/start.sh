#!/bin/bash

# VisionGuard Quick Start Script
# This script sets up and runs VisionGuard system

set -e

echo "======================================"
echo "  VisionGuard Quality Control System  "
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Error: Docker is not installed${NC}"
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}Error: Docker Compose is not installed${NC}"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

echo -e "${GREEN}✓ Docker and Docker Compose are installed${NC}"
echo ""

# Configuration
DEVICE_ID="${DEVICE_ID:-edge-001}"
CAMERA_SOURCE="${CAMERA_SOURCE:-0}"
DETECTION_THRESHOLD="${DETECTION_THRESHOLD:-0.7}"
BACKEND_URL="${BACKEND_URL:-http://localhost:5000}"

echo "Configuration:"
echo "  Device ID: $DEVICE_ID"
echo "  Camera Source: $CAMERA_SOURCE"
echo "  Detection Threshold: $DETECTION_THRESHOLD"
echo "  Backend URL: $BACKEND_URL"
echo ""

# Create .env file
cat > .env << EOF
DEVICE_ID=$DEVICE_ID
CAMERA_SOURCE=$CAMERA_SOURCE
DETECTION_THRESHOLD=$DETECTION_THRESHOLD
BACKEND_URL=$BACKEND_URL
EOF

echo -e "${BLUE}Starting VisionGuard services...${NC}"
echo ""

# Navigate to docker directory
cd docker

# Stop any existing containers
docker-compose down 2>/dev/null || true

# Pull latest images if needed
echo -e "${BLUE}Building containers (this may take a few minutes)...${NC}"
docker-compose build

# Start services
echo -e "${BLUE}Starting services...${NC}"
docker-compose up -d

# Wait for services to be ready
echo ""
echo -e "${BLUE}Waiting for services to start...${NC}"
sleep 10

# Check service status
echo ""
echo -e "${GREEN}Checking service status...${NC}"
docker-compose ps

# Get service URLs
BACKEND_PORT=$(docker-compose port backend 5000 | cut -d: -f2)
DASHBOARD_PORT=$(docker-compose port dashboard 80 | cut -d: -f2)

echo ""
echo -e "${GREEN}======================================"
echo "  VisionGuard is now running!         "
echo "======================================${NC}"
echo ""
echo "Access the system:"
echo -e "  Dashboard: ${BLUE}http://localhost:${DASHBOARD_PORT:-3000}${NC}"
echo -e "  Backend API: ${BLUE}http://localhost:${BACKEND_PORT:-5000}/api${NC}"
echo ""
echo "Useful commands:"
echo "  View logs:        docker-compose logs -f"
echo "  Stop system:      docker-compose down"
echo "  Restart system:   docker-compose restart"
echo "  Check status:     docker-compose ps"
echo ""
echo -e "${GREEN}The system will start collecting simulated data.${NC}"
echo -e "${GREEN}Open the dashboard to see real-time monitoring.${NC}"
echo ""

# Offer to open dashboard
if command -v xdg-open &> /dev/null; then
    read -p "Open dashboard in browser? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        xdg-open "http://localhost:${DASHBOARD_PORT:-3000}"
    fi
fi

echo ""
echo "For more information, see README.md"
echo ""

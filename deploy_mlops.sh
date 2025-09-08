#!/bin/bash

echo "Deploying MediCare AI with MLOps..."

export DB_PASSWORD=${DB_PASSWORD:-secure_password_123}
export SECRET_KEY=${SECRET_KEY:-your-secret-key-here-32-chars-min}

# Start infrastructure
echo "Starting infrastructure services..."
docker-compose -f docker-compose.mlops.yml up -d postgres redis mlflow

# Wait for services
echo "Waiting for infrastructure..."
sleep 30

# Start monitoring service
echo "Starting monitoring service..."
docker-compose -f docker-compose.mlops.yml up -d monitoring-service

sleep 15

# Start ML service with monitoring
echo "Starting ML service..."
docker-compose -f docker-compose.mlops.yml up -d ml-service

sleep 10

# Start scheduler
echo "Starting training scheduler..."
docker-compose -f docker-compose.mlops.yml up -d scheduler

# Health checks
echo "Checking service health..."
services=("mlflow:5000" "monitoring-service:5004" "ml-service:5001")

for service in "${services[@]}"; do
    IFS=':' read -r name port <<< "$service"
    if curl -f http://localhost:$port/health > /dev/null 2>&1; then
        echo "✓ $name is healthy"
    else
        echo "✗ $name is not responding"
    fi
done

echo "MLOps deployment complete!"
echo "MLflow UI: http://localhost:5000"
echo "Monitoring Service: http://localhost:5004"
echo "ML Service: http://localhost:5001"

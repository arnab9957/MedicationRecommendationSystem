#!/bin/bash

# Build and deploy microservices
echo "Building and deploying MediCare AI microservices..."

# Build all services
docker-compose build

# Start services
docker-compose up -d

# Wait for services to be healthy
echo "Waiting for services to be healthy..."
sleep 30

# Check health of all services
services=("api-gateway:8080" "ml-service:5001" "user-service:5002" "recommendation-service:5003")

for service in "${services[@]}"; do
    IFS=':' read -r name port <<< "$service"
    if curl -f http://localhost:$port/health > /dev/null 2>&1; then
        echo "✓ $name is healthy"
    else
        echo "✗ $name is not responding"
    fi
done

echo "Deployment complete. API Gateway available at http://localhost:8080"

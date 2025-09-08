#!/bin/bash

echo "Deploying MediCare AI with Enhanced ML Features..."

export DB_PASSWORD=${DB_PASSWORD:-secure_password_123}
export SECRET_KEY=${SECRET_KEY:-your-secret-key-here-32-chars-min}

# Start infrastructure
echo "Starting infrastructure services..."
docker-compose -f docker-compose.enhanced.yml up -d postgres redis

# Wait for databases
echo "Waiting for databases..."
sleep 30

# Start enhanced ML service
echo "Starting enhanced ML service..."
docker-compose -f docker-compose.enhanced.yml up -d enhanced-ml-service

sleep 15

# Start recommendation service
echo "Starting recommendation service..."
docker-compose -f docker-compose.enhanced.yml up -d recommendation-service

sleep 10

# Start API gateway
echo "Starting API gateway..."
docker-compose -f docker-compose.enhanced.yml up -d api-gateway

# Health checks
echo "Checking service health..."
services=("enhanced-ml-service:5001" "recommendation-service:5003" "api-gateway:8080")

for service in "${services[@]}"; do
    IFS=':' read -r name port <<< "$service"
    if curl -f http://localhost:$port/health > /dev/null 2>&1; then
        echo "✓ $name is healthy"
    else
        echo "✗ $name is not responding"
    fi
done

echo ""
echo "Enhanced ML deployment complete!"
echo "API Gateway: http://localhost:8080"
echo "Enhanced ML Service: http://localhost:5001"
echo ""
echo "New Enhanced Endpoints:"
echo "- POST /predict/enhanced - Advanced predictions with confidence"
echo "- POST /recommendations/personalized - Personalized recommendations"
echo "- POST /feedback/outcome - Submit outcome feedback"
echo "- POST /feedback/user - Submit user satisfaction feedback"
echo "- GET /analytics/accuracy - Prediction accuracy analytics"
echo "- GET /analytics/satisfaction - User satisfaction metrics"
echo "- POST /profile/create - Create patient profile"

#!/bin/bash

echo "Deploying MediCare AI with PostgreSQL and Redis..."

# Set environment variables
export DB_PASSWORD=${DB_PASSWORD:-secure_password_123}
export SECRET_KEY=${SECRET_KEY:-your-secret-key-here-32-chars-min}

# Start database services first
echo "Starting PostgreSQL and Redis..."
docker-compose -f docker-compose.db.yml up -d postgres redis

# Wait for databases to be ready
echo "Waiting for databases to be ready..."
sleep 30

# Check database health
until docker-compose -f docker-compose.db.yml exec postgres pg_isready -U medicare_user -d medicare_db; do
    echo "Waiting for PostgreSQL..."
    sleep 5
done

until docker-compose -f docker-compose.db.yml exec redis redis-cli ping; do
    echo "Waiting for Redis..."
    sleep 5
done

echo "Databases are ready!"

# Run migration
echo "Running database migration..."
docker run --rm --network medicationrecommendationsystem_medicare-network \
    -v $(pwd):/app -w /app \
    -e DATABASE_URL=postgresql://medicare_user:$DB_PASSWORD@postgres:5432/medicare_db \
    python:3.11-slim bash -c "
        pip install -q sqlalchemy psycopg2-binary pandas &&
        python database/migrate.py
    "

# Start all services
echo "Starting all services..."
docker-compose -f docker-compose.db.yml up -d

# Wait for services to be healthy
echo "Waiting for services to be healthy..."
sleep 45

# Warm up cache
echo "Warming up cache..."
curl -X POST http://localhost:5003/cache/warm || echo "Cache warm-up failed"

# Health check
services=("api-gateway:8080" "ml-service:5001" "user-service:5002" "recommendation-service:5003")

echo "Checking service health..."
for service in "${services[@]}"; do
    IFS=':' read -r name port <<< "$service"
    if curl -f http://localhost:$port/health > /dev/null 2>&1; then
        echo "✓ $name is healthy"
    else
        echo "✗ $name is not responding"
    fi
done

echo "Deployment complete!"
echo "API Gateway: http://localhost:8080"
echo "PostgreSQL: localhost:5432 (medicare_db)"
echo "Redis: localhost:6379"

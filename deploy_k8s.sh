#!/bin/bash

echo "Deploying MediCare AI to Kubernetes..."

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "kubectl is not installed. Please install kubectl first."
    exit 1
fi

# Create namespace
kubectl create namespace medicare-ai --dry-run=client -o yaml | kubectl apply -f -

# Set namespace context
kubectl config set-context --current --namespace=medicare-ai

# Apply secrets and config first
echo "Creating secrets and configuration..."
kubectl apply -f k8s/secrets.yaml

# Deploy databases with persistent storage
echo "Deploying databases..."
kubectl apply -f k8s/postgres-deployment.yaml
kubectl apply -f k8s/redis-deployment.yaml

# Wait for databases to be ready
echo "Waiting for databases to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/postgres
kubectl wait --for=condition=available --timeout=300s deployment/redis

# Deploy application services
echo "Deploying application services..."
kubectl apply -f k8s/ml-service-deployment.yaml
kubectl apply -f k8s/recommendation-service-deployment.yaml
kubectl apply -f k8s/monitoring-deployment.yaml

# Wait for services to be ready
echo "Waiting for services to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/ml-service
kubectl wait --for=condition=available --timeout=300s deployment/recommendation-service
kubectl wait --for=condition=available --timeout=300s deployment/monitoring-service

# Deploy API Gateway and load balancer
echo "Deploying API Gateway..."
kubectl apply -f k8s/api-gateway-deployment.yaml

kubectl wait --for=condition=available --timeout=300s deployment/api-gateway

# Apply Horizontal Pod Autoscaler
echo "Setting up autoscaling..."
kubectl apply -f k8s/hpa.yaml

# Get service information
echo ""
echo "Deployment completed successfully!"
echo ""
echo "Services deployed:"
kubectl get deployments
echo ""
echo "Services:"
kubectl get services
echo ""
echo "Persistent Volumes:"
kubectl get pvc
echo ""
echo "Horizontal Pod Autoscalers:"
kubectl get hpa
echo ""

# Get external IP
EXTERNAL_IP=$(kubectl get service api-gateway-service -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
if [ -n "$EXTERNAL_IP" ]; then
    echo "External IP: $EXTERNAL_IP"
    echo "API Gateway URL: http://$EXTERNAL_IP"
else
    echo "External IP pending... Check with: kubectl get service api-gateway-service"
fi

echo ""
echo "To check pod status: kubectl get pods"
echo "To view logs: kubectl logs -f deployment/ml-service"
echo "To scale manually: kubectl scale deployment ml-service --replicas=5"

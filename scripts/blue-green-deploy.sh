#!/bin/bash

NAMESPACE="medicare-ai-prod"
SERVICE_NAME="ml-service"
NEW_IMAGE="ghcr.io/medicare-ai/ml-service:${GITHUB_SHA}"

echo "Starting blue-green deployment for ${SERVICE_NAME}..."

# Get current deployment
CURRENT_DEPLOYMENT=$(kubectl get deployment ${SERVICE_NAME} -n ${NAMESPACE} -o jsonpath='{.metadata.name}')

if [ -z "$CURRENT_DEPLOYMENT" ]; then
    echo "No existing deployment found, performing initial deployment"
    kubectl apply -k k8s/overlays/production/
    exit 0
fi

# Create green deployment
GREEN_DEPLOYMENT="${SERVICE_NAME}-green"
echo "Creating green deployment: ${GREEN_DEPLOYMENT}"

# Copy current deployment and modify
kubectl get deployment ${SERVICE_NAME} -n ${NAMESPACE} -o yaml | \
sed "s/name: ${SERVICE_NAME}/name: ${GREEN_DEPLOYMENT}/g" | \
sed "s/app: ${SERVICE_NAME}/app: ${GREEN_DEPLOYMENT}/g" | \
kubectl apply -f -

# Update green deployment with new image
kubectl set image deployment/${GREEN_DEPLOYMENT} ${SERVICE_NAME}=${NEW_IMAGE} -n ${NAMESPACE}

# Wait for green deployment to be ready
echo "Waiting for green deployment to be ready..."
kubectl rollout status deployment/${GREEN_DEPLOYMENT} -n ${NAMESPACE} --timeout=300s

if [ $? -ne 0 ]; then
    echo "Green deployment failed, cleaning up..."
    kubectl delete deployment ${GREEN_DEPLOYMENT} -n ${NAMESPACE}
    exit 1
fi

# Health check on green deployment
echo "Performing health check on green deployment..."
GREEN_POD=$(kubectl get pods -n ${NAMESPACE} -l app=${GREEN_DEPLOYMENT} -o jsonpath='{.items[0].metadata.name}')
kubectl exec ${GREEN_POD} -n ${NAMESPACE} -- curl -f http://localhost:5001/health

if [ $? -ne 0 ]; then
    echo "Health check failed, rolling back..."
    kubectl delete deployment ${GREEN_DEPLOYMENT} -n ${NAMESPACE}
    exit 1
fi

# Switch traffic to green deployment
echo "Switching traffic to green deployment..."
kubectl patch service ${SERVICE_NAME} -n ${NAMESPACE} -p '{"spec":{"selector":{"app":"'${GREEN_DEPLOYMENT}'"}}}'

# Wait a bit for traffic to switch
sleep 30

# Verify green deployment is receiving traffic
echo "Verifying green deployment..."
kubectl exec ${GREEN_POD} -n ${NAMESPACE} -- curl -f http://localhost:5001/health

if [ $? -eq 0 ]; then
    echo "Green deployment successful, cleaning up blue deployment..."
    kubectl delete deployment ${SERVICE_NAME} -n ${NAMESPACE}
    
    # Rename green to blue
    kubectl patch deployment ${GREEN_DEPLOYMENT} -n ${NAMESPACE} -p '{"metadata":{"name":"'${SERVICE_NAME}'"}}'
    kubectl patch service ${SERVICE_NAME} -n ${NAMESPACE} -p '{"spec":{"selector":{"app":"'${SERVICE_NAME}'"}}}'
    
    echo "Blue-green deployment completed successfully"
else
    echo "Green deployment verification failed, rolling back..."
    kubectl patch service ${SERVICE_NAME} -n ${NAMESPACE} -p '{"spec":{"selector":{"app":"'${SERVICE_NAME}'"}}}'
    kubectl delete deployment ${GREEN_DEPLOYMENT} -n ${NAMESPACE}
    exit 1
fi

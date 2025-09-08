#!/bin/bash

echo "Deploying comprehensive monitoring stack..."

# Create monitoring namespace
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -

# Create ConfigMaps for monitoring configuration
kubectl create configmap prometheus-config \
  --from-file=monitoring/prometheus.yml \
  --from-file=monitoring/alert_rules.yml \
  -n monitoring

kubectl create configmap grafana-dashboards \
  --from-file=monitoring/grafana-dashboard.json \
  -n monitoring

# Create secrets
kubectl create secret generic grafana-secret \
  --from-literal=admin-password=admin123 \
  -n monitoring --dry-run=client -o yaml | kubectl apply -f -

# Deploy monitoring stack
kubectl apply -f k8s/monitoring-stack.yaml -n monitoring

# Wait for services to be ready
echo "Waiting for monitoring services..."
kubectl wait --for=condition=available --timeout=300s deployment/prometheus -n monitoring
kubectl wait --for=condition=available --timeout=300s deployment/grafana -n monitoring
kubectl wait --for=condition=available --timeout=300s deployment/elasticsearch -n monitoring

# Get service URLs
echo ""
echo "Monitoring services deployed:"
echo "Prometheus: http://$(kubectl get service prometheus -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}'):9090"
echo "Grafana: http://$(kubectl get service grafana -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}'):3000"
echo "Elasticsearch: http://$(kubectl get service elasticsearch -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}'):9200"

echo ""
echo "Grafana login: admin/admin123"
echo "Import dashboard from monitoring/grafana-dashboard.json"

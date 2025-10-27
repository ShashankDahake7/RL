#!/bin/bash

# DynoRL Demo Cleanup Script
# This script cleans up the DynoRL demo environment

set -e

echo "🧹 Cleaning up DynoRL Demo Environment..."

# Stop DynoRL agent
echo "🛑 Stopping DynoRL agent..."
kubectl delete -f ../k8s/deployment.yaml --ignore-not-found=true
kubectl delete -f ../k8s/service.yaml --ignore-not-found=true
kubectl delete -f ../k8s/configmap.yaml --ignore-not-found=true

# Delete sample workload
echo "🗑️ Deleting sample workload..."
kubectl delete -f ../k8s/sample-workload.yaml --ignore-not-found=true

# Delete monitoring stack
echo "📊 Deleting monitoring stack..."
kubectl delete -f ../monitoring/prometheus/ --ignore-not-found=true
kubectl delete -f ../monitoring/grafana/ --ignore-not-found=true

# Delete DynoRL namespace
echo "🏷️ Deleting DynoRL namespace..."
kubectl delete namespace dynorl --ignore-not-found=true

# Stop minikube
echo "☸️ Stopping minikube cluster..."
minikube stop

# Clean up virtual environment
echo "🐍 Cleaning up virtual environment..."
if [ -d "venv" ]; then
    rm -rf venv
fi

# Clean up results
echo "📁 Cleaning up demo results..."
if [ -d "demo/results" ]; then
    rm -rf demo/results
fi

# Clean up logs
echo "📝 Cleaning up logs..."
if [ -f "demo.log" ]; then
    rm demo.log
fi
if [ -d "logs" ]; then
    rm -rf logs
fi

echo "✅ DynoRL Demo Environment Cleanup Complete!"
echo ""
echo "💡 To start fresh:"
echo "  ./demo/setup.sh"

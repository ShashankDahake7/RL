#!/bin/bash

# DynoRL Demo Setup Script
# This script sets up the DynoRL demo environment

set -e

echo "🚀 Setting up DynoRL Demo Environment..."

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check if Python 3.10+ is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.10+"
    exit 1
fi

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker"
    exit 1
fi

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl is not installed. Please install kubectl"
    exit 1
fi

# Check if minikube is available
if ! command -v minikube &> /dev/null; then
    echo "❌ minikube is not installed. Please install minikube"
    exit 1
fi

echo "✅ Prerequisites check passed"

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install --upgrade pip
pip install -r app/requirements.txt

# Start minikube
echo "☸️ Starting minikube cluster..."
minikube start --memory=4096 --cpus=2 --driver=docker

# Enable addons
echo "🔧 Enabling minikube addons..."
minikube addons enable metrics-server
minikube addons enable dashboard

# Deploy Prometheus and Grafana
echo "📊 Deploying monitoring stack..."
kubectl apply -f ../monitoring/prometheus/
kubectl apply -f ../monitoring/grafana/

# Wait for monitoring stack to be ready
echo "⏳ Waiting for monitoring stack to be ready..."
kubectl wait --for=condition=ready pod -l app=prometheus --timeout=300s
kubectl wait --for=condition=ready pod -l app=grafana --timeout=300s

# Deploy sample workload
echo "🏗️ Deploying sample workload..."
kubectl apply -f ../k8s/sample-workload.yaml

# Wait for workload to be ready
echo "⏳ Waiting for workload to be ready..."
kubectl wait --for=condition=ready pod -l app=sample-app --timeout=300s

# Create namespace for DynoRL
echo "🏷️ Creating DynoRL namespace..."
kubectl create namespace dynorl --dry-run=client -o yaml | kubectl apply -f -

# Deploy DynoRL agent
echo "🤖 Deploying DynoRL agent..."
kubectl apply -f ../k8s/deployment.yaml
kubectl apply -f ../k8s/service.yaml
kubectl apply -f ../k8s/configmap.yaml

# Wait for DynoRL agent to be ready
echo "⏳ Waiting for DynoRL agent to be ready..."
kubectl wait --for=condition=ready pod -l app=dynorl-agent --timeout=300s

# Get service URLs
echo "🌐 Getting service URLs..."
PROMETHEUS_URL=$(minikube service prometheus --url)
GRAFANA_URL=$(minikube service grafana --url)
DYNORL_URL=$(minikube service dynorl-agent --url)

echo "✅ DynoRL Demo Environment Setup Complete!"
echo ""
echo "🔗 Service URLs:"
echo "  Prometheus: $PROMETHEUS_URL"
echo "  Grafana: $GRAFANA_URL"
echo "  DynoRL Agent: $DYNORL_URL"
echo ""
echo "📊 To view Grafana dashboard:"
echo "  kubectl port-forward svc/grafana 3000:80"
echo "  Open http://localhost:3000 (admin/admin)"
echo ""
echo "🚀 To start the demo:"
echo "  python run_demo.py"
echo ""
echo "🧹 To cleanup:"
echo "  ./demo/cleanup.sh"

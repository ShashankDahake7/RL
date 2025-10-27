@echo off
REM DynoRL Demo Setup Script for Windows
REM This script sets up the DynoRL demo environment

echo 🚀 Setting up DynoRL Demo Environment...

REM Check prerequisites
echo 📋 Checking prerequisites...

REM Check if Python 3.10+ is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python 3 is not installed. Please install Python 3.10+
    exit /b 1
)

REM Check if Docker is available
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker is not installed. Please install Docker
    exit /b 1
)

REM Check if kubectl is available
kubectl version --client >nul 2>&1
if errorlevel 1 (
    echo ❌ kubectl is not installed. Please install kubectl
    exit /b 1
)

REM Check if minikube is available
minikube version >nul 2>&1
if errorlevel 1 (
    echo ❌ minikube is not installed. Please install minikube
    exit /b 1
)

echo ✅ Prerequisites check passed

REM Create virtual environment
echo 🐍 Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate.bat

REM Install dependencies
echo 📦 Installing Python dependencies...
pip install --upgrade pip
pip install -r app\requirements.txt

REM Start minikube
echo ☸️ Starting minikube cluster...
minikube start --memory=4096 --cpus=2 --driver=docker

REM Enable addons
echo 🔧 Enabling minikube addons...
minikube addons enable metrics-server
minikube addons enable dashboard

REM Deploy Prometheus and Grafana
echo 📊 Deploying monitoring stack...
kubectl apply -f ..\monitoring\prometheus\
kubectl apply -f ..\monitoring\grafana\

REM Wait for monitoring stack to be ready
echo ⏳ Waiting for monitoring stack to be ready...
kubectl wait --for=condition=ready pod -l app=prometheus --timeout=300s
kubectl wait --for=condition=ready pod -l app=grafana --timeout=300s

REM Deploy sample workload
echo 🏗️ Deploying sample workload...
kubectl apply -f ..\k8s\sample-workload.yaml

REM Wait for workload to be ready
echo ⏳ Waiting for workload to be ready...
kubectl wait --for=condition=ready pod -l app=sample-app --timeout=300s

REM Create namespace for DynoRL
echo 🏷️ Creating DynoRL namespace...
kubectl create namespace dynorl --dry-run=client -o yaml | kubectl apply -f -

REM Deploy DynoRL agent
echo 🤖 Deploying DynoRL agent...
kubectl apply -f ..\k8s\deployment.yaml
kubectl apply -f ..\k8s\service.yaml
kubectl apply -f ..\k8s\configmap.yaml

REM Wait for DynoRL agent to be ready
echo ⏳ Waiting for DynoRL agent to be ready...
kubectl wait --for=condition=ready pod -l app=dynorl-agent --timeout=300s

REM Get service URLs
echo 🌐 Getting service URLs...
for /f "tokens=*" %%i in ('minikube service prometheus --url') do set PROMETHEUS_URL=%%i
for /f "tokens=*" %%i in ('minikube service grafana --url') do set GRAFANA_URL=%%i
for /f "tokens=*" %%i in ('minikube service dynorl-agent --url') do set DYNORL_URL=%%i

echo ✅ DynoRL Demo Environment Setup Complete!
echo.
echo 🔗 Service URLs:
echo   Prometheus: %PROMETHEUS_URL%
echo   Grafana: %GRAFANA_URL%
echo   DynoRL Agent: %DYNORL_URL%
echo.
echo 📊 To view Grafana dashboard:
echo   kubectl port-forward svc/grafana 3000:80
echo   Open http://localhost:3000 (admin/admin)
echo.
echo 🚀 To start the demo:
echo   python run_demo.py
echo.
echo 🧹 To cleanup:
echo   demo\cleanup.bat

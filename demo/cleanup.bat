@echo off
REM DynoRL Demo Cleanup Script for Windows
REM This script cleans up the DynoRL demo environment

echo 🧹 Cleaning up DynoRL Demo Environment...

REM Stop DynoRL agent
echo 🛑 Stopping DynoRL agent...
kubectl delete -f ..\k8s\deployment.yaml --ignore-not-found=true
kubectl delete -f ..\k8s\service.yaml --ignore-not-found=true
kubectl delete -f ..\k8s\configmap.yaml --ignore-not-found=true

REM Delete sample workload
echo 🗑️ Deleting sample workload...
kubectl delete -f ..\k8s\sample-workload.yaml --ignore-not-found=true

REM Delete monitoring stack
echo 📊 Deleting monitoring stack...
kubectl delete -f ..\monitoring\prometheus\ --ignore-not-found=true
kubectl delete -f ..\monitoring\grafana\ --ignore-not-found=true

REM Delete DynoRL namespace
echo 🏷️ Deleting DynoRL namespace...
kubectl delete namespace dynorl --ignore-not-found=true

REM Stop minikube
echo ☸️ Stopping minikube cluster...
minikube stop

REM Clean up virtual environment
echo 🐍 Cleaning up virtual environment...
if exist "venv" (
    rmdir /s /q venv
)

REM Clean up results
echo 📁 Cleaning up demo results...
if exist "demo\results" (
    rmdir /s /q demo\results
)

REM Clean up logs
echo 📝 Cleaning up logs...
if exist "demo.log" (
    del demo.log
)
if exist "logs" (
    rmdir /s /q logs
)

echo ✅ DynoRL Demo Environment Cleanup Complete!
echo.
echo 💡 To start fresh:
echo   demo\setup.bat

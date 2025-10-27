# DynoRL Quick Start Guide

## 🚀 Quick Setup (Windows)

### Prerequisites
- Python 3.10+
- Docker Desktop
- Minikube
- kubectl

### 1. Setup Environment
```bash
# Clone and navigate to project
cd KubeRL

# Create virtual environment
python -m venv venv
venv\Scripts\activate.bat

# Install dependencies
pip install -r app\requirements.txt
```

### 2. Start Local Cluster
```bash
# Start minikube
minikube start --memory=4096 --cpus=2 --driver=docker

# Enable addons
minikube addons enable metrics-server
minikube addons enable dashboard
```

### 3. Deploy Monitoring Stack
```bash
# Deploy Prometheus and Grafana
kubectl apply -f monitoring\prometheus\
kubectl apply -f monitoring\grafana\datasources

# Wait for services to be ready
kubectl wait --for=condition=ready pod -l app=prometheus -n monitoring --timeout=300s
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=grafana -n monitoring --timeout=300s
```

### 4. Deploy Sample Workload
```bash
# Deploy sample microservices
kubectl apply -f k8s\sample-workload.yaml

# Wait for workload to be ready
kubectl wait --for=condition=ready pod -l app=sample-frontend --timeout=300s

if error:
minikube ssh 
then inside it run: docker pull nginx:alpine

```

### 5. Deploy DynoRL Agent
```bash
# Create namespace
kubectl create namespace dynorl

# Deploy DynoRL agent
kubectl apply -f k8s\deployment.yaml -n dynorl
kubectl apply -f k8s\service.yaml -n dynorl
kubectl apply -f k8s\configmap.yaml -n dynorl

# Wait for agent to be ready
kubectl wait --for=condition=ready pod -l app=dynorl-agent -n dynorl --timeout=300s
```

### 6. Run Demo
```bash
# Start the demo
python demo\run_demo.py --duration 1800 --workload burst

# Or use the automated setup
demo\setup.bat
```

## 🔧 Configuration

### Environment Variables
```bash
# Set configuration
set DYNORL_NAMESPACE=default
set DYNORL_PROMETHEUS_URL=http://prometheus:9090
set DYNORL_SLO_LATENCY_MS=200
set DYNORL_MIN_REPLICAS=1
set DYNORL_MAX_REPLICAS=8
```

### Custom Configuration
Edit `app/config.py` to modify:
- RL agent parameters
- Scaling thresholds
- SLO requirements
- Energy/cost weights

## 📊 Monitoring

### Access Services
```bash
# Get service URLs
minikube service prometheus --url
minikube service grafana --url
minikube service dynorl-agent --url

# Port forward for local access
kubectl port-forward svc/grafana 3000:80
kubectl port-forward svc/prometheus 9090:9090
kubectl port-forward svc/dynorl-agent 8000:8000
```

### Grafana Dashboard
- URL: http://localhost:3000
- Username: admin
- Password: admin
- Dashboard: DynoRL Performance Dashboard

### Prometheus Queries
```promql
# SLO violations
sum(rate(slo_violations_total[5m])) by (service)

# Energy consumption
energy_consumption_watts

# Replica counts
kube_deployment_status_replicas

# CPU utilization
rate(container_cpu_usage_seconds_total[5m])
```

## 🧪 Testing

### Run Benchmarks
```bash
# Compare with HPA
python evaluation\benchmark.py --baseline hpa --duration 1800

# Compare with VPA
python evaluation\benchmark.py --baseline vpa --duration 1800

# Compare with KEDA
python evaluation\benchmark.py --baseline keda --duration 1800
```

### API Testing
```bash
# Check agent status
curl http://localhost:8000/status

# Get metrics
curl http://localhost:8000/metrics

# Scale services
curl -X POST http://localhost:8000/scale \
  -H "Content-Type: application/json" \
  -d '[{"service": "sample-frontend", "replicas": 3}]'
```

## 🐳 Docker Setup

### Using Docker Compose
```bash
# Start all services
docker-compose -f docker\docker-compose.yml up -d

# View logs
docker-compose -f docker\docker-compose.yml logs -f dynorl-agent

# Stop services
docker-compose -f docker\docker-compose.yml down
```

### Build Custom Image
```bash
# Build DynoRL agent image
docker build -f docker\Dockerfile.app -t dynorl/agent:latest .

# Run container
docker run -p 8000:8000 -p 8001:8001 dynorl/agent:latest
```

## 📈 Performance Tuning

### RL Agent Parameters
```python
# In app/config.py
LEARNING_RATE = 0.001      # Lower for stability
EPSILON = 0.1              # Exploration rate
GAMMA = 0.99               # Discount factor
BUFFER_SIZE = 10000        # Experience replay buffer
BATCH_SIZE = 32            # Training batch size
```

### Scaling Parameters
```python
# Scaling thresholds
MIN_REPLICAS = 1
MAX_REPLICAS = 8
SCALING_INTERVAL = 30      # Seconds between scaling decisions
SLO_LATENCY_MS = 200       # SLO latency threshold
```

### Reward Weights
```python
# Reward function weights
LATENCY_WEIGHT = 0.5       # Weight for latency performance
ENERGY_WEIGHT = 0.3        # Weight for energy efficiency
COST_WEIGHT = 0.2          # Weight for cost efficiency
```

## 🧹 Cleanup

### Stop Demo
```bash
# Stop demo
demo\cleanup.bat

# Or manually
kubectl delete -f k8s\deployment.yaml
kubectl delete -f k8s\service.yaml
kubectl delete -f k8s\configmap.yaml
kubectl delete -f k8s\sample-workload.yaml
kubectl delete -f monitoring\prometheus\
kubectl delete -f monitoring\grafana\
kubectl delete namespace dynorl
minikube stop
```

## 🐛 Troubleshooting

### Common Issues

1. **Minikube not starting**
   ```bash
   minikube delete
   minikube start --memory=4096 --cpus=2 --driver=docker
   ```

2. **Prometheus not accessible**
   ```bash
   kubectl port-forward svc/prometheus 9090:9090
   ```

3. **DynoRL agent not ready**
   ```bash
   kubectl logs -l app=dynorl-agent
   kubectl describe pod -l app=dynorl-agent
   ```

4. **Permission issues**
   ```bash
   kubectl create clusterrolebinding dynorl-agent --clusterrole=cluster-admin --serviceaccount=dynorl:dynorl-agent
   ```

### Logs
```bash
# View agent logs
kubectl logs -f deployment/dynorl-agent

# View all logs
kubectl logs -f -l app=dynorl-agent

# View specific service logs
kubectl logs -f deployment/sample-frontend
```

## 📚 Next Steps

1. **Customize Workloads**: Modify `k8s/sample-workload.yaml` for your services
2. **Tune Parameters**: Adjust RL agent parameters in `app/config.py`
3. **Add Metrics**: Extend monitoring in `monitoring/metrics_collector.py`
4. **Scale Testing**: Test with larger workloads and more services
5. **Production**: Deploy to production Kubernetes cluster

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

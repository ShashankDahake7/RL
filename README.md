# DynoRL: Optimizing Cloud Workloads with RL-Driven Precision

DynoRL is a reinforcement learning-based autoscaling framework for Kubernetes that learns optimal scaling strategies in real-time using latency, CPU utilization, request throughput, and energy consumption as environmental cues.

## Project Objectives

1. **RL-Based Dynamic Autoscaling Policy Agent**
   - Develop a robust RL agent (DQN) capable of observing Kubernetes metrics
   - Take actions to scale replicas in response to observed load patterns
   - Receive reward signals based on latency, resource utilization, and energy/cost impact
   - Ensure safe exploration to avoid destabilizing production systems

2. **Custom Kubernetes Simulation Environment**
   - Use Minikube/K3s for small-scale cluster deployment
   - Simulate load using Locust/K6 for realistic traffic patterns
   - Monitor performance metrics using Prometheus + Grafana stack
   - Create OpenAI Gym-like wrappers for RL library integration

3. **Reward Engineering & Energy-Aware Optimization**
   - Penalty for over-provisioning or idle CPU cycles
   - Bonus for meeting SLA response time thresholds
   - Ensure RL policy generalizes across different workloads

4. **Evaluation Metrics & Benchmarking**
   - Test performance against baseline autoscalers (HPA, KEDA)
   - Compare SLA violation rate, cost efficiency, pod churn
   - Visualize results using Grafana dashboards
   - Conduct ablation studies for different reward terms

## Architecture

```
KubeRL/
├── agent/                 # RL Agent implementations
│   ├── rl_agent.py      # Main RL agent with DQN
│   ├── dqn_agent.py     # DQN implementation
│   └── reward_engine.py # Energy-aware reward functions
├── app/                  # Application components
│   ├── server.py        # FastAPI server for agent
│   ├── requirements.txt # Python dependencies
│   └── config.py        # Configuration management
├── docker/               # Docker configurations
│   ├── Dockerfile.app   # Application container
│   └── docker-compose.yml # Local development setup
├── k8s/                 # Kubernetes manifests
│   ├── deployment.yaml  # Agent deployment
│   ├── service.yaml     # Service definitions
│   └── configmap.yaml   # Configuration
├── monitoring/          # Monitoring setup
│   ├── prometheus/      # Prometheus configuration
│   ├── grafana/         # Grafana dashboards
│   └── metrics/         # Custom metrics collection
├── simulation/          # Simulation environment
│   ├── load_generator/  # Traffic simulation
│   ├── workload/        # Sample workloads
│   └── environment.py   # Gym-like environment wrapper
├── evaluation/          # Evaluation and benchmarking
│   ├── benchmarks/     # Baseline comparisons
│   ├── metrics/         # Evaluation metrics
│   └── visualization/   # Results visualization
└── demo/                # Demo setup and scripts
    ├── setup.sh        # Environment setup
    ├── run_demo.py     # Demo execution
    └── cleanup.sh      # Cleanup scripts
```

## Quick Start

### Prerequisites
- Python 3.10+
- Docker
- Minikube or K3s
- kubectl

### Setup

1. **Clone and setup environment:**
```bash
cd KubeRL
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r app/requirements.txt
```

2. **Start local cluster:**
```bash
minikube start --memory=4096 --cpus=2
```

3. **Deploy monitoring stack:**
```bash
kubectl apply -f monitoring/prometheus/
kubectl apply -f monitoring/grafana/
```

4. **Run demo:**
```bash
python demo/run_demo.py
```

## Features

- **Energy-Aware Scaling**: Integrates energy consumption signals into reward function
- **Adaptive Policy**: Learns optimal scaling strategies across different workload patterns
- **Safe Exploration**: Constrained exploration to prevent system destabilization
- **Real-time Learning**: Continuous learning from production metrics
- **Comprehensive Evaluation**: Benchmarking against traditional autoscalers

## Demo

The demo showcases DynoRL's capabilities with:
- Simulated microservices workload
- Real-time scaling decisions
- Performance comparison with HPA
- Energy efficiency metrics
- Grafana dashboards for visualization

## License

MIT License - see LICENSE file for details.

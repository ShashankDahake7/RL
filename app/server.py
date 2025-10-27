"""
FastAPI server for DynoRL agent
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from app.config import get_config
from agent.rl_agent import DynoRLAgent
from simulation.environment import KubernetesEnvironment
from monitoring.metrics_collector import MetricsCollector
from monitoring.kubernetes_client import KubernetesClient


# Pydantic models
class ScalingAction(BaseModel):
    service: str
    replicas: int


class MetricsResponse(BaseModel):
    timestamp: float
    metrics: Dict[str, float]
    performance: Dict[str, float]


class AgentStatus(BaseModel):
    status: str
    episode_count: int
    step_count: int
    epsilon: float
    performance_metrics: Dict[str, float]


# Global variables
config = get_config()
agent = None
environment = None
metrics_collector = None
k8s_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global agent, environment, metrics_collector, k8s_client
    
    # Initialize components
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    logger.info("Initializing DynoRL agent...")
    
    # Initialize components
    environment = KubernetesEnvironment(config)
    metrics_collector = MetricsCollector(config)
    k8s_client = KubernetesClient(config)
    agent = DynoRLAgent(
        state_dim=config.state_dim,
        action_dim=config.action_dim,
        config=config
    )
    
    logger.info("DynoRL agent initialized successfully")
    
    yield
    
    # Cleanup
    logger.info("Shutting down DynoRL agent...")


# Create FastAPI app
app = FastAPI(
    title="DynoRL Agent API",
    description="Reinforcement Learning-based Kubernetes Autoscaling Agent",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": time.time()}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not ready")
    return {"status": "ready", "timestamp": time.time()}


@app.get("/status")
async def get_status() -> AgentStatus:
    """Get agent status"""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not ready")
    
    performance_metrics = agent.get_performance_metrics()
    
    return AgentStatus(
        status="running",
        episode_count=performance_metrics.get("episode_count", 0),
        step_count=performance_metrics.get("step_count", 0),
        epsilon=config.epsilon,
        performance_metrics=performance_metrics
    )


@app.get("/metrics")
async def get_metrics() -> MetricsResponse:
    """Get current metrics"""
    if metrics_collector is None:
        raise HTTPException(status_code=503, detail="Metrics collector not ready")
    
    # Collect metrics
    metrics = metrics_collector.collect_metrics()
    
    # Calculate performance metrics
    performance = {
        "energy_consumption": metrics_collector.get_energy_consumption(metrics),
        "cost_estimate": metrics_collector.get_cost_estimate(metrics),
        "slo_violations": metrics_collector.get_slo_violations(metrics),
        "utilization": metrics_collector.get_utilization_metrics(metrics)
    }
    
    return MetricsResponse(
        timestamp=time.time(),
        metrics=metrics,
        performance=performance
    )


@app.post("/scale")
async def scale_services(actions: List[ScalingAction], background_tasks: BackgroundTasks):
    """Scale services"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    # Execute scaling actions
    results = []
    for action in actions:
        try:
            success = k8s_client.scale_deployment(action.service, action.replicas)
            results.append({
                "service": action.service,
                "replicas": action.replicas,
                "success": success
            })
        except Exception as e:
            results.append({
                "service": action.service,
                "replicas": action.replicas,
                "success": False,
                "error": str(e)
            })
    
    return {"results": results}


@app.post("/train")
async def start_training(background_tasks: BackgroundTasks):
    """Start training the RL agent"""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not ready")
    
    # Start training in background
    background_tasks.add_task(agent.train, num_episodes=1000)
    
    return {"message": "Training started", "timestamp": time.time()}


@app.get("/deployments")
async def get_deployments():
    """Get current deployments"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    deployments = k8s_client.get_deployments()
    return {"deployments": deployments}


@app.get("/pods")
async def get_pods(service: Optional[str] = None):
    """Get pods for a service or all pods"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    pods = k8s_client.get_pods(service)
    return {"pods": pods}


@app.get("/services")
async def get_services():
    """Get services"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    services = k8s_client.get_services()
    return {"services": services}


@app.get("/hpa")
async def get_hpa(service: Optional[str] = None):
    """Get HPA information"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    hpa = k8s_client.get_hpa(service)
    return {"hpa": hpa}


@app.post("/hpa")
async def create_hpa(service: str, min_replicas: int, max_replicas: int, 
                    target_cpu_utilization: int = 70):
    """Create HPA for a service"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    success = k8s_client.create_hpa(service, min_replicas, max_replicas, target_cpu_utilization)
    return {"success": success, "service": service}


@app.delete("/hpa/{service}")
async def delete_hpa(service: str):
    """Delete HPA for a service"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    success = k8s_client.delete_hpa(service)
    return {"success": success, "service": service}


@app.get("/nodes")
async def get_nodes():
    """Get node information"""
    if k8s_client is None:
        raise HTTPException(status_code=503, detail="Kubernetes client not ready")
    
    nodes = k8s_client.get_node_metrics()
    return {"nodes": nodes}


@app.get("/config")
async def get_config_info():
    """Get current configuration"""
    return {
        "namespace": config.namespace,
        "min_replicas": config.min_replicas,
        "max_replicas": config.max_replicas,
        "slo_latency_ms": config.slo_latency_ms,
        "scaling_interval": config.scaling_interval,
        "monitored_services_list": config.monitored_services_list
    }


@app.post("/demo")
async def start_demo(background_tasks: BackgroundTasks, duration: int = 1800):
    """Start demo"""
    if agent is None or environment is None:
        raise HTTPException(status_code=503, detail="Agent or environment not ready")
    
    # Start demo in background
    background_tasks.add_task(run_demo, duration)
    
    return {"message": "Demo started", "duration": duration, "timestamp": time.time()}


async def run_demo(duration: int):
    """Run demo in background"""
    logger = logging.getLogger(__name__)
    logger.info(f"Starting demo for {duration} seconds")
    
    try:
        # Reset environment
        state = environment.reset()
        
        start_time = time.time()
        step_count = 0
        
        while time.time() - start_time < duration:
            # Select action
            action = agent.select_action(state, training=False)
            
            # Execute action
            next_state, reward, done, info = environment.step(action)
            
            # Update agent
            agent.update(state, action, reward, next_state, done)
            
            # Update state
            state = next_state
            step_count += 1
            
            # Log progress
            if step_count % 10 == 0:
                logger.info(f"Demo step {step_count}: Reward={reward:.3f}")
            
            # Sleep between steps
            await asyncio.sleep(config.scaling_interval)
        
        logger.info("Demo completed successfully")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")


if __name__ == "__main__":
    uvicorn.run(
        "app.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

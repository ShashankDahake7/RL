#!/usr/bin/env python3
"""
DynoRL Dashboard Server
Serves the real-time dashboard and connects to the demo
"""
import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

# Add parent directory to path to import demo modules
sys.path.append(str(Path(__file__).parent.parent))

from app.config import get_config
from monitoring.metrics_collector import MetricsCollector
from simulation.environment import KubernetesEnvironment

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="DynoRL Dashboard", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
dashboard_state = {
    "is_training": False,
    "episode": 0,
    "metrics": {
        "avg_reward": 0.0,
        "slo_violations": 0,
        "energy_consumption": 0.0,
        "total_cost": 0.0
    },
    "services": {
        "frontend": {"replicas": 1, "cpu": 45, "memory": 67, "latency": 120},
        "backend": {"replicas": 1, "cpu": 32, "memory": 54, "latency": 95},
        "database": {"replicas": 1, "cpu": 78, "memory": 89, "latency": 200},
        "cache": {"replicas": 1, "cpu": 23, "memory": 34, "latency": 15}
    },
    "actions": [],
    "rewards": []
}

# WebSocket connections
active_connections: list[WebSocket] = []

class DashboardManager:
    def __init__(self):
        self.config = get_config()
        self.metrics_collector = MetricsCollector(self.config)
        self.environment = KubernetesEnvironment(self.config)
        
    async def broadcast_update(self, data: Dict[str, Any]):
        """Broadcast data to all connected clients"""
        if active_connections:
            message = json.dumps(data)
            for connection in active_connections[:]:  # Copy list to avoid modification during iteration
                try:
                    await connection.send_text(message)
                except:
                    active_connections.remove(connection)
    
    async def simulate_training_step(self):
        """Simulate a training step and update dashboard state"""
        if not dashboard_state["is_training"]:
            return
            
        # Increment episode
        dashboard_state["episode"] += 1
        
        # Simulate metrics collection
        try:
            metrics = self.metrics_collector.collect_metrics()
            
            # Update service metrics
            for service in dashboard_state["services"]:
                if f"{service}_cpu_usage" in metrics:
                    dashboard_state["services"][service]["cpu"] = min(100, max(0, metrics[f"{service}_cpu_usage"] * 100))
                if f"{service}_memory_usage" in metrics:
                    dashboard_state["services"][service]["memory"] = min(100, max(0, metrics[f"{service}_memory_usage"] / 10))
                if f"{service}_replicas" in metrics:
                    dashboard_state["services"][service]["replicas"] = int(metrics[f"{service}_replicas"])
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
        
        # Simulate reward calculation
        reward = (hash(str(time.time())) % 2000) - 1000  # Random reward between -1000 and 1000
        dashboard_state["rewards"].append(reward)
        
        # Keep only last 100 rewards
        if len(dashboard_state["rewards"]) > 100:
            dashboard_state["rewards"] = dashboard_state["rewards"][-100:]
        
        # Update metrics
        if dashboard_state["rewards"]:
            dashboard_state["metrics"]["avg_reward"] = sum(dashboard_state["rewards"][-10:]) / min(10, len(dashboard_state["rewards"]))
        
        dashboard_state["metrics"]["slo_violations"] = (hash(str(time.time())) % 5)
        dashboard_state["metrics"]["energy_consumption"] = 1000 + (hash(str(time.time())) % 1000)
        dashboard_state["metrics"]["total_cost"] = dashboard_state["episode"] * 0.001
        
        # Simulate action
        services = list(dashboard_state["services"].keys())
        service = services[hash(str(time.time())) % len(services)]
        action_type = hash(str(time.time())) % 3
        
        if action_type == 0:  # Scale up
            dashboard_state["services"][service]["replicas"] = min(8, dashboard_state["services"][service]["replicas"] + 1)
            action_text = f"{service} scaled up to {dashboard_state['services'][service]['replicas']} replicas"
        elif action_type == 1:  # Scale down
            dashboard_state["services"][service]["replicas"] = max(1, dashboard_state["services"][service]["replicas"] - 1)
            action_text = f"{service} scaled down to {dashboard_state['services'][service]['replicas']} replicas"
        else:  # No action
            action_text = f"No scaling action for {service}"
        
        # Add action to history
        action = {
            "timestamp": datetime.now().isoformat(),
            "text": action_text,
            "type": ["success", "warning", "info"][action_type],
            "service": service
        }
        dashboard_state["actions"].insert(0, action)
        
        # Keep only last 50 actions
        if len(dashboard_state["actions"]) > 50:
            dashboard_state["actions"] = dashboard_state["actions"][:50]
        
        # Broadcast update
        await self.broadcast_update({
            "type": "update",
            "data": dashboard_state
        })

# Initialize dashboard manager
dashboard_manager = DashboardManager()

@app.get("/")
async def serve_dashboard():
    """Serve the main dashboard page"""
    return FileResponse("index.html")


@app.get("/{asset_name}")
async def serve_static_asset(asset_name: str):
    """Serve top-level static assets like style.css or app.js"""
    allowed_suffixes = {".css", ".js", ".ico", ".png", ".jpg", ".jpeg", ".svg"}
    asset_path = Path(asset_name)
    if asset_path.suffix.lower() not in allowed_suffixes:
        raise HTTPException(status_code=404, detail="Asset not found")

    full_path = Path(__file__).parent / asset_path
    if not full_path.is_file():
        raise HTTPException(status_code=404, detail="Asset not found")

    return FileResponse(full_path)

@app.get("/api/status")
async def get_status():
    """Get current dashboard status"""
    return dashboard_state

@app.post("/api/start")
async def start_training():
    """Start training simulation"""
    dashboard_state["is_training"] = True
    dashboard_state["episode"] = 0
    dashboard_state["rewards"] = []
    dashboard_state["actions"] = []
    
    # Start simulation loop
    asyncio.create_task(training_loop())
    
    return {"status": "started"}

@app.post("/api/stop")
async def stop_training():
    """Stop training simulation"""
    dashboard_state["is_training"] = False
    return {"status": "stopped"}

@app.post("/api/reset")
async def reset_training():
    """Reset training simulation"""
    dashboard_state["is_training"] = False
    dashboard_state["episode"] = 0
    dashboard_state["rewards"] = []
    dashboard_state["actions"] = []
    dashboard_state["metrics"] = {
        "avg_reward": 0.0,
        "slo_violations": 0,
        "energy_consumption": 0.0,
        "total_cost": 0.0
    }
    dashboard_state["services"] = {
        "frontend": {"replicas": 1, "cpu": 45, "memory": 67, "latency": 120},
        "backend": {"replicas": 1, "cpu": 32, "memory": 54, "latency": 95},
        "database": {"replicas": 1, "cpu": 78, "memory": 89, "latency": 200},
        "cache": {"replicas": 1, "cpu": 23, "memory": 34, "latency": 15}
    }
    
    await dashboard_manager.broadcast_update({
        "type": "reset",
        "data": dashboard_state
    })
    
    return {"status": "reset"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        # Send initial state
        await websocket.send_text(json.dumps({
            "type": "init",
            "data": dashboard_state
        }))
        
        # Keep connection alive
        while True:
            await websocket.receive_text()
            
    except WebSocketDisconnect:
        active_connections.remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if websocket in active_connections:
            active_connections.remove(websocket)

async def training_loop():
    """Main training simulation loop"""
    while dashboard_state["is_training"]:
        await dashboard_manager.simulate_training_step()
        await asyncio.sleep(2)  # Update every 2 seconds

# Mount static files
app.mount("/static", StaticFiles(directory="."), name="static")

if __name__ == "__main__":
    print("🚀 Starting DynoRL Dashboard Server...")
    print("📊 Dashboard will be available at: http://localhost:8000")
    print("🔗 WebSocket endpoint: ws://localhost:8000/ws")
    print("📱 Open your browser and navigate to the dashboard URL")
    
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )



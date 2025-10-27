"""
Kubernetes simulation environment for DynoRL
"""
import gymnasium as gym
import numpy as np
import time
import logging
from typing import Dict, List, Tuple, Optional, Any
from abc import ABC, abstractmethod

from app.config import get_config
from monitoring.metrics_collector import MetricsCollector
from monitoring.kubernetes_client import KubernetesClient


class KubernetesEnvironment(gym.Env):
    """
    OpenAI Gym-like environment for Kubernetes autoscaling
    """
    
    def __init__(self, config=None):
        super().__init__()
        self.config = config or get_config()
        
        # Initialize components
        self.metrics_collector = MetricsCollector(self.config)
        self.k8s_client = KubernetesClient(self.config)
        
        # Environment state
        self.current_state = None
        self.episode_count = 0
        self.step_count = 0
        self.episode_reward = 0.0
        
        # Action and observation spaces
        self.action_space = gym.spaces.Box(
            low=self.config.min_replicas,
            high=self.config.max_replicas,
            shape=(len(self.config.monitored_services_list),),
            dtype=np.int32
        )
        
        self.observation_space = gym.spaces.Box(
            low=0.0,
            high=1.0,
            shape=(self.config.state_dim,),
            dtype=np.float32
        )
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
        # Performance tracking
        self.slo_violations = 0
        self.total_requests = 0
        self.energy_consumption = 0.0
        self.cost_accumulated = 0.0
    
    def reset(self) -> np.ndarray:
        """
        Reset the environment to initial state
        
        Returns:
            Initial state vector
        """
        self.episode_count += 1
        self.step_count = 0
        self.episode_reward = 0.0
        
        # Reset performance tracking
        self.slo_violations = 0
        self.total_requests = 0
        self.energy_consumption = 0.0
        self.cost_accumulated = 0.0
        
        # Get initial state
        self.current_state = self._get_state()
        
        self.logger.info(f"Environment reset for episode {self.episode_count}")
        return self.current_state
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute action and return next state, reward, done, and info
        
        Args:
            action: Action to execute (replica counts for each service)
            
        Returns:
            Tuple of (next_state, reward, done, info)
        """
        self.step_count += 1
        
        # Convert action to service replica mapping
        service_actions = {}
        for i, service in enumerate(self.config.monitored_services_list):
            service_actions[service] = int(action[i])
        
        # Execute scaling action
        self._execute_scaling_action(service_actions)
        
        # Wait for scaling to take effect
        time.sleep(self.config.scaling_interval)
        
        # Get next state
        next_state = self._get_state()
        
        # Calculate reward
        reward = self._calculate_reward(service_actions)
        
        # Check if episode is done
        done = self._is_done()
        
        # Update state
        self.current_state = next_state
        self.episode_reward += reward
        
        # Create info dictionary
        info = {
            'episode': self.episode_count,
            'step': self.step_count,
            'reward': reward,
            'cumulative_reward': self.episode_reward,
            'slo_violations': self.slo_violations,
            'total_requests': self.total_requests,
            'energy_consumption': self.energy_consumption,
            'cost_accumulated': self.cost_accumulated
        }
        
        return next_state, reward, done, info
    
    def _get_state(self) -> np.ndarray:
        """
        Get current state vector from metrics
        
        Returns:
            State vector
        """
        # Collect current metrics
        metrics = self.metrics_collector.collect_metrics()
        
        # Convert metrics to state vector
        state = []
        
        for service in self.config.monitored_services_list:
            # CPU utilization
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            state.append(cpu_usage)
            
            # Memory utilization
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            state.append(memory_usage)
            
            # Request latency
            latency = metrics.get(f"{service}_latency", 0.0)
            normalized_latency = min(latency / self.config.slo_latency_ms, 1.0)
            state.append(normalized_latency)
            
            # Request rate
            request_rate = metrics.get(f"{service}_request_rate", 0.0)
            normalized_rate = min(request_rate / 100.0, 1.0)
            state.append(normalized_rate)
            
            # Current replica count
            replica_count = metrics.get(f"{service}_replicas", 1)
            normalized_replicas = (replica_count - self.config.min_replicas) / (self.config.max_replicas - self.config.min_replicas)
            state.append(normalized_replicas)
        
        return np.array(state, dtype=np.float32)
    
    def _execute_scaling_action(self, service_actions: Dict[str, int]):
        """
        Execute scaling action in Kubernetes
        
        Args:
            service_actions: Dictionary mapping service names to replica counts
        """
        for service, replica_count in service_actions.items():
            try:
                self.k8s_client.scale_deployment(service, replica_count)
                self.logger.info(f"Scaled {service} to {replica_count} replicas")
            except Exception as e:
                self.logger.error(f"Failed to scale {service}: {e}")
    
    def _calculate_reward(self, action: Dict[str, int]) -> float:
        """
        Calculate reward for current action
        
        Args:
            action: Action taken
            
        Returns:
            Calculated reward
        """
        # Get current metrics
        metrics = self.metrics_collector.collect_metrics()
        
        # Initialize reward components
        latency_reward = 0.0
        energy_reward = 0.0
        cost_reward = 0.0
        stability_reward = 0.0
        
        # Calculate latency reward
        for service in self.config.monitored_services_list:
            latency = metrics.get(f"{service}_latency", 0.0)
            if latency <= self.config.slo_latency_ms:
                latency_reward += 1.0
            else:
                # Penalty for SLO violation
                violation_ratio = latency / self.config.slo_latency_ms
                latency_reward -= (violation_ratio - 1.0) * 2.0
                self.slo_violations += 1
        
        # Calculate energy reward
        total_energy = 0.0
        for service, replica_count in action.items():
            # Estimate energy consumption
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            
            # Base energy per pod (in watts)
            base_energy = 50.0
            cpu_energy = base_energy * cpu_usage * 0.8
            memory_energy = base_energy * memory_usage * 0.2
            
            service_energy = (base_energy + cpu_energy + memory_energy) * replica_count
            total_energy += service_energy
        
        self.energy_consumption = total_energy
        energy_reward = -total_energy / 1000.0  # Normalize energy reward
        
        # Calculate cost reward
        total_cost = 0.0
        for service, replica_count in action.items():
            cost_per_hour = replica_count * 0.05  # $0.05 per pod per hour
            total_cost += cost_per_hour
        
        self.cost_accumulated += total_cost / 3600.0  # Convert to per-second cost
        cost_reward = -total_cost / 100.0  # Normalize cost reward
        
        # Calculate stability reward
        stability_reward = 0.0
        for service, replica_count in action.items():
            # Penalty for frequent scaling
            if hasattr(self, 'previous_replicas'):
                prev_count = self.previous_replicas.get(service, replica_count)
                scaling_change = abs(replica_count - prev_count)
                stability_reward -= scaling_change * 0.1
            self.previous_replicas = action.copy()
        
        # Combine rewards
        total_reward = (
            self.config.latency_weight * latency_reward +
            self.config.energy_weight * energy_reward +
            self.config.cost_weight * cost_reward +
            0.1 * stability_reward
        )
        
        return total_reward
    
    def _is_done(self) -> bool:
        """
        Check if episode is done
        
        Returns:
            True if episode is done
        """
        # Episode ends after maximum steps or if system is unstable
        max_steps = 100
        return self.step_count >= max_steps
    
    def render(self, mode='human'):
        """Render the environment (for visualization)"""
        if mode == 'human':
            print(f"Episode: {self.episode_count}, Step: {self.step_count}")
            print(f"Reward: {self.episode_reward:.3f}")
            print(f"SLO Violations: {self.slo_violations}")
            print(f"Energy: {self.energy_consumption:.2f}W")
            print(f"Cost: ${self.cost_accumulated:.4f}")
    
    def close(self):
        """Close the environment"""
        self.logger.info("Environment closed")
    
    def get_performance_metrics(self) -> Dict:
        """Get current performance metrics"""
        return {
            'episode_count': self.episode_count,
            'step_count': self.step_count,
            'episode_reward': self.episode_reward,
            'slo_violations': self.slo_violations,
            'total_requests': self.total_requests,
            'energy_consumption': self.energy_consumption,
            'cost_accumulated': self.cost_accumulated
        }

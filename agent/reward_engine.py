"""
Energy-aware reward function for DynoRL
"""
import numpy as np
from typing import Dict, List, Tuple
import logging

from app.config import RewardConfig, MonitoringConfig


class RewardEngine:
    """
    Energy-aware reward function that balances performance, cost, and energy consumption
    """
    
    def __init__(self, config):
        self.config = config
        self.reward_config = RewardConfig()
        self.monitoring_config = MonitoringConfig()
        self.logger = logging.getLogger(__name__)
        
        # Track historical metrics for reward calculation
        self.previous_energy = 0.0
        self.previous_cost = 0.0
        self.previous_replicas = {}
    
    def calculate_reward(self, state: np.ndarray, action: Dict[str, int], 
                        next_state: np.ndarray, metrics: Dict, config) -> float:
        """
        Calculate comprehensive reward considering latency, energy, and cost
        
        Args:
            state: Current state vector
            action: Action taken (replica counts per service)
            next_state: Next state vector
            metrics: Current metrics dictionary
            config: Configuration object
            
        Returns:
            Calculated reward value
        """
        # Initialize reward components
        latency_reward = 0.0
        energy_reward = 0.0
        cost_reward = 0.0
        stability_reward = 0.0
        utilization_reward = 0.0
        
        # Calculate latency reward
        latency_reward = self._calculate_latency_reward(metrics, config)
        
        # Calculate energy reward
        energy_reward = self._calculate_energy_reward(action, metrics, config)
        
        # Calculate cost reward
        cost_reward = self._calculate_cost_reward(action, metrics, config)
        
        # Calculate stability reward
        stability_reward = self._calculate_stability_reward(action, config)
        
        # Calculate utilization reward
        utilization_reward = self._calculate_utilization_reward(metrics, config)
        
        # Combine rewards with weights
        total_reward = (
            config.latency_weight * latency_reward +
            config.energy_weight * energy_reward +
            config.cost_weight * cost_reward +
            0.1 * stability_reward +  # 10% weight for stability
            0.1 * utilization_reward  # 10% weight for utilization
        )
        
        # Log reward components for debugging
        self.logger.debug(f"Reward components - Latency: {latency_reward:.3f}, "
                         f"Energy: {energy_reward:.3f}, Cost: {cost_reward:.3f}, "
                         f"Stability: {stability_reward:.3f}, Utilization: {utilization_reward:.3f}")
        
        return total_reward
    
    def _calculate_latency_reward(self, metrics: Dict, config) -> float:
        """
        Calculate reward based on latency performance
        
        Args:
            metrics: Current metrics
            config: Configuration object
            
        Returns:
            Latency reward value
        """
        latency_reward = 0.0
        
        for service in config.monitored_services_list:
            latency = metrics.get(f"{service}_latency", 0.0)
            
            if latency <= config.slo_latency_ms:
                # Bonus for meeting SLO
                latency_reward += self.reward_config.LATENCY_BONUS_FACTOR
            else:
                # Penalty for SLO violation
                violation_ratio = latency / config.slo_latency_ms
                penalty = -self.reward_config.LATENCY_PENALTY_FACTOR * (violation_ratio - 1.0)
                latency_reward += penalty
        
        # Normalize by number of services
        return latency_reward / len(config.monitored_services_list)
    
    def _calculate_energy_reward(self, action: Dict[str, int], metrics: Dict, config) -> float:
        """
        Calculate reward based on energy consumption
        
        Args:
            action: Current action (replica counts)
            metrics: Current metrics
            config: Configuration object
            
        Returns:
            Energy reward value
        """
        total_energy = 0.0
        total_replicas = sum(action.values())
        
        # Calculate energy consumption for each service
        for service, replica_count in action.items():
            # Base energy per pod
            base_energy = self.monitoring_config.ENERGY_BASELINE_POD
            
            # CPU-based energy consumption
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            cpu_energy = base_energy * cpu_usage * self.monitoring_config.ENERGY_CPU_FACTOR
            
            # Memory-based energy consumption
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            memory_energy = base_energy * memory_usage * self.monitoring_config.ENERGY_MEMORY_FACTOR
            
            # Total energy for this service
            service_energy = (base_energy + cpu_energy + memory_energy) * replica_count
            total_energy += service_energy
        
        # Calculate energy efficiency reward
        if total_replicas > 0:
            energy_per_replica = total_energy / total_replicas
            # Reward lower energy per replica
            energy_reward = -energy_per_replica / self.monitoring_config.ENERGY_BASELINE_POD
        else:
            energy_reward = 0.0
        
        # Update previous energy for tracking
        self.previous_energy = total_energy
        
        return energy_reward
    
    def _calculate_cost_reward(self, action: Dict[str, int], metrics: Dict, config) -> float:
        """
        Calculate reward based on cost efficiency
        
        Args:
            action: Current action (replica counts)
            metrics: Current metrics
            config: Configuration object
            
        Returns:
            Cost reward value
        """
        total_cost = 0.0
        total_replicas = sum(action.values())
        
        # Calculate cost based on replica count
        for service, replica_count in action.items():
            # Cost per replica per hour
            service_cost = replica_count * self.reward_config.COST_PER_POD_PER_HOUR
            total_cost += service_cost
        
        # Calculate cost efficiency reward
        if total_replicas > 0:
            cost_per_replica = total_cost / total_replicas
            # Reward lower cost per replica
            cost_reward = -cost_per_replica * self.reward_config.COST_PENALTY_FACTOR
        else:
            cost_reward = 0.0
        
        # Update previous cost for tracking
        self.previous_cost = total_cost
        
        return cost_reward
    
    def _calculate_stability_reward(self, action: Dict[str, int], config) -> float:
        """
        Calculate reward based on scaling stability
        
        Args:
            action: Current action (replica counts)
            config: Configuration object
            
        Returns:
            Stability reward value
        """
        stability_reward = 0.0
        
        for service, replica_count in action.items():
            previous_count = self.previous_replicas.get(service, replica_count)
            
            # Calculate scaling change
            scaling_change = abs(replica_count - previous_count)
            
            if scaling_change == 0:
                # Bonus for stability
                stability_reward += self.reward_config.STABILITY_BONUS_FACTOR
            else:
                # Penalty for frequent scaling
                penalty = -scaling_change * self.reward_config.SCALING_PENALTY_FACTOR
                stability_reward += penalty
            
            # Update previous replica count
            self.previous_replicas[service] = replica_count
        
        # Normalize by number of services
        return stability_reward / len(config.monitored_services_list)
    
    def _calculate_utilization_reward(self, metrics: Dict, config) -> float:
        """
        Calculate reward based on resource utilization
        
        Args:
            metrics: Current metrics
            config: Configuration object
            
        Returns:
            Utilization reward value
        """
        utilization_reward = 0.0
        
        for service in config.monitored_services_list:
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            
            # CPU utilization reward
            cpu_target = self.reward_config.CPU_UTILIZATION_TARGET
            if cpu_usage <= cpu_target:
                cpu_reward = cpu_usage / cpu_target * self.reward_config.UTILIZATION_BONUS_FACTOR
            else:
                cpu_reward = self.reward_config.UTILIZATION_BONUS_FACTOR - (cpu_usage - cpu_target)
            
            # Memory utilization reward
            memory_target = self.reward_config.MEMORY_UTILIZATION_TARGET
            if memory_usage <= memory_target:
                memory_reward = memory_usage / memory_target * self.reward_config.UTILIZATION_BONUS_FACTOR
            else:
                memory_reward = self.reward_config.UTILIZATION_BONUS_FACTOR - (memory_usage - memory_target)
            
            utilization_reward += (cpu_reward + memory_reward) / 2
        
        # Normalize by number of services
        return utilization_reward / len(config.monitored_services_list)
    
    def get_energy_consumption(self, action: Dict[str, int], metrics: Dict) -> float:
        """
        Calculate total energy consumption for current action and metrics
        
        Args:
            action: Current action (replica counts)
            metrics: Current metrics
            
        Returns:
            Total energy consumption in watts
        """
        total_energy = 0.0
        
        for service, replica_count in action.items():
            # Base energy per pod
            base_energy = self.monitoring_config.ENERGY_BASELINE_POD
            
            # CPU-based energy consumption
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            cpu_energy = base_energy * cpu_usage * self.monitoring_config.ENERGY_CPU_FACTOR
            
            # Memory-based energy consumption
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            memory_energy = base_energy * memory_usage * self.monitoring_config.ENERGY_MEMORY_FACTOR
            
            # Total energy for this service
            service_energy = (base_energy + cpu_energy + memory_energy) * replica_count
            total_energy += service_energy
        
        return total_energy
    
    def get_cost_estimate(self, action: Dict[str, int]) -> float:
        """
        Calculate cost estimate for current action
        
        Args:
            action: Current action (replica counts)
            
        Returns:
            Total cost estimate
        """
        total_cost = 0.0
        
        for service, replica_count in action.items():
            service_cost = replica_count * self.reward_config.COST_PER_POD_PER_HOUR
            total_cost += service_cost
        
        return total_cost

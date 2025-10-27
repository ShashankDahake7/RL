"""
Main RL Agent implementation for DynoRL
"""
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random
from typing import Dict, List, Tuple, Optional
from collections import deque
import logging

from app.config import get_config, RewardConfig
from agent.dqn_agent import DQNAgent
from agent.reward_engine import RewardEngine


class DynoRLAgent:
    """
    Main RL Agent for Kubernetes autoscaling
    """
    
    def __init__(self, state_dim: int, action_dim: int, config=None):
        self.config = config or get_config()
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Initialize components
        self.dqn_agent = DQNAgent(state_dim, action_dim, self.config)
        self.reward_engine = RewardEngine(self.config)
        
        # Training state
        self.episode_count = 0
        self.total_reward = 0
        self.episode_rewards = []
        self.episode_lengths = []
        
        # Performance tracking
        self.slo_violations = 0
        self.total_actions = 0
        self.energy_consumption = 0.0
        self.cost_accumulated = 0.0
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
    def get_state(self, metrics: Dict) -> np.ndarray:
        """
        Convert metrics to state representation
        
        Args:
            metrics: Dictionary containing current metrics
            
        Returns:
            State vector for RL agent
        """
        state = []
        
        # CPU utilization for each service
        for service in self.config.monitored_services_list:
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            state.append(cpu_usage)
        
        # Memory utilization for each service
        for service in self.config.monitored_services_list:
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            state.append(memory_usage)
        
        # Request latency for each service
        for service in self.config.monitored_services_list:
            latency = metrics.get(f"{service}_latency", 0.0)
            # Normalize latency (0-1 scale, 1 = SLO violation)
            normalized_latency = min(latency / self.config.slo_latency_ms, 1.0)
            state.append(normalized_latency)
        
        # Request rate for each service
        for service in self.config.monitored_services_list:
            request_rate = metrics.get(f"{service}_request_rate", 0.0)
            # Normalize request rate (0-1 scale)
            normalized_rate = min(request_rate / 100.0, 1.0)  # Assuming max 100 req/s
            state.append(normalized_rate)
        
        # Current replica count for each service
        for service in self.config.monitored_services_list:
            replica_count = metrics.get(f"{service}_replicas", 1)
            # Normalize replica count (0-1 scale)
            normalized_replicas = (replica_count - self.config.min_replicas) / (self.config.max_replicas - self.config.min_replicas)
            state.append(normalized_replicas)
        
        return np.array(state, dtype=np.float32)
    
    def select_action(self, state: np.ndarray, training: bool = True) -> Dict[str, int]:
        """
        Select action based on current state
        
        Args:
            state: Current state vector
            training: Whether in training mode
            
        Returns:
            Dictionary mapping service names to replica counts
        """
        if training and random.random() < self.config.epsilon:
            # Random exploration
            action = self._random_action()
        else:
            # Greedy action selection
            action = self.dqn_agent.select_action(state)
        
        # Convert action to service replica mapping
        service_actions = {}
        for i, service in enumerate(self.config.monitored_services_list):
            service_actions[service] = action[i] + self.config.min_replicas
        
        return service_actions
    
    def _random_action(self) -> np.ndarray:
        """Generate random action for exploration"""
        return np.random.randint(
            0, 
            self.config.max_replicas - self.config.min_replicas + 1,
            size=len(self.config.monitored_services_list)
        )
    
    def calculate_reward(self, state: np.ndarray, action: Dict[str, int], 
                        next_state: np.ndarray, metrics: Dict) -> float:
        """
        Calculate reward based on current state, action, and metrics
        
        Args:
            state: Current state
            action: Action taken
            next_state: Next state
            metrics: Current metrics
            
        Returns:
            Calculated reward
        """
        return self.reward_engine.calculate_reward(
            state, action, next_state, metrics, self.config
        )
    
    def update(self, state: np.ndarray, action: Dict[str, int], 
               reward: float, next_state: np.ndarray, done: bool):
        """
        Update the RL agent with new experience
        
        Args:
            state: Current state
            action: Action taken
            reward: Reward received
            next_state: Next state
            done: Whether episode is done
        """
        # Convert action to vector format
        if isinstance(action, dict):
            # Action is a dictionary
            action_vector = np.array([
                action.get(service, self.config.min_replicas) - self.config.min_replicas
                for service in self.config.monitored_services_list
            ])
        else:
            # Action is already a numpy array
            action_vector = action - self.config.min_replicas
        
        # Store experience in replay buffer
        self.dqn_agent.store_experience(state, action_vector, reward, next_state, done)
        
        # Update agent if enough experiences
        if len(self.dqn_agent.replay_buffer) >= self.config.batch_size:
            self.dqn_agent.update()
        
        # Update epsilon
        if self.config.epsilon > self.config.epsilon_min:
            self.config.epsilon *= self.config.epsilon_decay
    
    def train(self, num_episodes: int = 1000):
        """
        Train the RL agent
        
        Args:
            num_episodes: Number of training episodes
        """
        self.logger.info(f"Starting training for {num_episodes} episodes")
        
        for episode in range(num_episodes):
            episode_reward = 0
            episode_length = 0
            
            # Reset environment (this would be implemented in the environment)
            state = self._reset_environment()
            
            done = False
            while not done:
                # Select action
                action = self.select_action(state, training=True)
                
                # Execute action and get next state
                next_state, reward, done, metrics = self._step_environment(action)
                
                # Update agent
                self.update(state, action, reward, next_state, done)
                
                # Update tracking
                episode_reward += reward
                episode_length += 1
                state = next_state
            
            # Log episode results
            self.episode_rewards.append(episode_reward)
            self.episode_lengths.append(episode_length)
            self.episode_count += 1
            
            if episode % 100 == 0:
                avg_reward = np.mean(self.episode_rewards[-100:])
                self.logger.info(f"Episode {episode}, Average Reward: {avg_reward:.2f}")
    
    def _reset_environment(self) -> np.ndarray:
        """Reset the environment and return initial state"""
        # This would be implemented by the environment
        # For now, return a random state
        return np.random.random(self.state_dim).astype(np.float32)
    
    def _step_environment(self, action: Dict[str, int]) -> Tuple[np.ndarray, float, bool, Dict]:
        """
        Execute action in environment and return next state, reward, done, and metrics
        
        Args:
            action: Action to execute
            
        Returns:
            Tuple of (next_state, reward, done, metrics)
        """
        # This would be implemented by the environment
        # For now, return dummy values
        next_state = np.random.random(self.state_dim).astype(np.float32)
        reward = random.uniform(-1, 1)
        done = random.random() < 0.1  # 10% chance of episode ending
        metrics = {}
        
        return next_state, reward, done, metrics
    
    def save_model(self, filepath: str):
        """Save the trained model"""
        self.dqn_agent.save_model(filepath)
        self.logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load a trained model"""
        self.dqn_agent.load_model(filepath)
        self.logger.info(f"Model loaded from {filepath}")
    
    def get_performance_metrics(self) -> Dict:
        """Get current performance metrics"""
        return {
            "episode_count": self.episode_count,
            "average_reward": np.mean(self.episode_rewards[-100:]) if self.episode_rewards else 0,
            "slo_violations": self.slo_violations,
            "total_actions": self.total_actions,
            "energy_consumption": self.energy_consumption,
            "cost_accumulated": self.cost_accumulated,
            "epsilon": self.config.epsilon
        }

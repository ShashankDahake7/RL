"""
Configuration management for DynoRL
"""
import os
from typing import Dict, List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class DynoRLConfig(BaseSettings):
    """Main configuration class for DynoRL"""
    
    # Kubernetes configuration
    namespace: str = Field(default="default", description="Kubernetes namespace")
    kube_config_path: Optional[str] = Field(default=None, description="Path to kubeconfig file")
    
    # Prometheus configuration
    prometheus_url: str = Field(default="http://localhost:9090", description="Prometheus server URL")
    prometheus_range_url: str = Field(default="http://localhost:9090/api/v1/query_range", description="Prometheus range query URL")
    prometheus_instant_url: str = Field(default="http://localhost:9090/api/v1/query", description="Prometheus instant query URL")
    
    # RL Agent configuration
    state_dim: int = Field(default=20, description="State dimension for RL agent")
    action_dim: int = Field(default=8, description="Action dimension (max replicas per service)")
    learning_rate: float = Field(default=0.001, description="Learning rate for RL agent")
    epsilon: float = Field(default=0.1, description="Exploration rate")
    epsilon_decay: float = Field(default=0.995, description="Epsilon decay rate")
    epsilon_min: float = Field(default=0.01, description="Minimum epsilon value")
    gamma: float = Field(default=0.99, description="Discount factor")
    buffer_size: int = Field(default=10000, description="Replay buffer size")
    batch_size: int = Field(default=32, description="Training batch size")
    
    # Scaling configuration
    min_replicas: int = Field(default=1, description="Minimum number of replicas")
    max_replicas: int = Field(default=8, description="Maximum number of replicas")
    scaling_interval: int = Field(default=30, description="Scaling decision interval in seconds")
    
    # SLO configuration
    slo_latency_ms: float = Field(default=200.0, description="SLO latency threshold in milliseconds")
    slo_availability: float = Field(default=0.99, description="SLO availability threshold")
    
    # Energy and cost configuration
    energy_weight: float = Field(default=0.3, description="Weight for energy consumption in reward")
    cost_weight: float = Field(default=0.2, description="Weight for cost in reward")
    latency_weight: float = Field(default=0.5, description="Weight for latency in reward")
    
    # Monitoring configuration
    metrics_collection_interval: int = Field(default=5, description="Metrics collection interval in seconds")
    evaluation_interval: int = Field(default=300, description="Evaluation interval in seconds")
    
    # Demo configuration
    demo_duration: int = Field(default=1800, description="Demo duration in seconds")
    demo_workload_pattern: str = Field(default="burst", description="Demo workload pattern")
    
    # Services to monitor (will be populated dynamically)
    monitored_services: str = Field(default="", description="Comma-separated list of services to monitor")
    
    @property
    def monitored_services_list(self) -> List[str]:
        """Convert comma-separated string to list"""
        if not self.monitored_services:
            return []
        return [s.strip() for s in self.monitored_services.split(',') if s.strip()]
    
    class Config:
        env_file = ".env"
        env_prefix = "DYNORL_"


class RewardConfig:
    """Configuration for reward function components"""
    
    # Latency rewards
    LATENCY_SLO_MS = 200.0
    LATENCY_PENALTY_FACTOR = 2.0
    LATENCY_BONUS_FACTOR = 1.0
    
    # Resource utilization rewards
    CPU_UTILIZATION_TARGET = 0.7
    MEMORY_UTILIZATION_TARGET = 0.8
    UTILIZATION_BONUS_FACTOR = 0.5
    
    # Energy consumption rewards
    ENERGY_BASELINE_WATT = 100.0  # Baseline energy consumption per pod
    ENERGY_EFFICIENCY_FACTOR = 0.3
    
    # Cost rewards
    COST_PER_POD_PER_HOUR = 0.05  # Cost per pod per hour
    COST_PENALTY_FACTOR = 0.2
    
    # Scaling stability rewards
    SCALING_PENALTY_FACTOR = 0.1
    STABILITY_BONUS_FACTOR = 0.2


class MonitoringConfig:
    """Configuration for monitoring and metrics"""
    
    # Prometheus queries
    CPU_USAGE_QUERY = 'rate(container_cpu_usage_seconds_total{{namespace="{namespace}"}}[1m])'
    MEMORY_USAGE_QUERY = 'container_memory_usage_bytes{{namespace="{namespace}"}}'
    REQUEST_LATENCY_QUERY = 'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{{namespace="{namespace}"}}[5m]))'
    REQUEST_RATE_QUERY = 'rate(http_requests_total{{namespace="{namespace}"}}[1m])'
    POD_COUNT_QUERY = 'kube_deployment_status_replicas{{namespace="{namespace}"}}'
    
    # Energy consumption estimation
    ENERGY_CPU_FACTOR = 0.8  # Energy consumption factor for CPU
    ENERGY_MEMORY_FACTOR = 0.2  # Energy consumption factor for memory
    ENERGY_BASELINE_POD = 50.0  # Baseline energy per pod in watts


# Global configuration instance
config = DynoRLConfig()


def get_config() -> DynoRLConfig:
    """Get the global configuration instance"""
    return config


def update_config(**kwargs) -> None:
    """Update configuration with new values"""
    global config
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)


def load_config_from_env() -> DynoRLConfig:
    """Load configuration from environment variables"""
    return DynoRLConfig()


    

    # Latency rewards

    LATENCY_SLO_MS = 200.0

    LATENCY_PENALTY_FACTOR = 2.0

    LATENCY_BONUS_FACTOR = 1.0

    

    # Resource utilization rewards

    CPU_UTILIZATION_TARGET = 0.7

    MEMORY_UTILIZATION_TARGET = 0.8

    UTILIZATION_BONUS_FACTOR = 0.5

    

    # Energy consumption rewards

    ENERGY_BASELINE_WATT = 100.0  # Baseline energy consumption per pod

    ENERGY_EFFICIENCY_FACTOR = 0.3

    

    # Cost rewards

    COST_PER_POD_PER_HOUR = 0.05  # Cost per pod per hour

    COST_PENALTY_FACTOR = 0.2

    

    # Scaling stability rewards

    SCALING_PENALTY_FACTOR = 0.1

    STABILITY_BONUS_FACTOR = 0.2





class MonitoringConfig:

    """Configuration for monitoring and metrics"""

    

    # Prometheus queries

    CPU_USAGE_QUERY = 'rate(container_cpu_usage_seconds_total{namespace="{namespace}"}[1m])'

    MEMORY_USAGE_QUERY = 'container_memory_usage_bytes{namespace="{namespace}"}'

    REQUEST_LATENCY_QUERY = 'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{namespace="{namespace}"}[5m]))'

    REQUEST_RATE_QUERY = 'rate(http_requests_total{namespace="{namespace}"}[1m])'

    POD_COUNT_QUERY = 'kube_deployment_status_replicas{namespace="{namespace}"}'

    

    # Energy consumption estimation

    ENERGY_CPU_FACTOR = 0.8  # Energy consumption factor for CPU

    ENERGY_MEMORY_FACTOR = 0.2  # Energy consumption factor for memory

    ENERGY_BASELINE_POD = 50.0  # Baseline energy per pod in watts





# Global configuration instance

config = DynoRLConfig()





def get_config() -> DynoRLConfig:

    """Get the global configuration instance"""

    return config





def update_config(**kwargs) -> None:

    """Update configuration with new values"""

    global config

    for key, value in kwargs.items():

        if hasattr(config, key):

            setattr(config, key, value)





def load_config_from_env() -> DynoRLConfig:

    """Load configuration from environment variables"""

    return DynoRLConfig()




    

    # Latency rewards

    LATENCY_SLO_MS = 200.0

    LATENCY_PENALTY_FACTOR = 2.0

    LATENCY_BONUS_FACTOR = 1.0

    

    # Resource utilization rewards

    CPU_UTILIZATION_TARGET = 0.7

    MEMORY_UTILIZATION_TARGET = 0.8

    UTILIZATION_BONUS_FACTOR = 0.5

    

    # Energy consumption rewards

    ENERGY_BASELINE_WATT = 100.0  # Baseline energy consumption per pod

    ENERGY_EFFICIENCY_FACTOR = 0.3

    

    # Cost rewards

    COST_PER_POD_PER_HOUR = 0.05  # Cost per pod per hour

    COST_PENALTY_FACTOR = 0.2

    

    # Scaling stability rewards

    SCALING_PENALTY_FACTOR = 0.1

    STABILITY_BONUS_FACTOR = 0.2





class MonitoringConfig:

    """Configuration for monitoring and metrics"""

    

    # Prometheus queries

    CPU_USAGE_QUERY = 'rate(container_cpu_usage_seconds_total{namespace="{namespace}"}[1m])'

    MEMORY_USAGE_QUERY = 'container_memory_usage_bytes{namespace="{namespace}"}'

    REQUEST_LATENCY_QUERY = 'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{namespace="{namespace}"}[5m]))'

    REQUEST_RATE_QUERY = 'rate(http_requests_total{namespace="{namespace}"}[1m])'

    POD_COUNT_QUERY = 'kube_deployment_status_replicas{namespace="{namespace}"}'

    

    # Energy consumption estimation

    ENERGY_CPU_FACTOR = 0.8  # Energy consumption factor for CPU

    ENERGY_MEMORY_FACTOR = 0.2  # Energy consumption factor for memory

    ENERGY_BASELINE_POD = 50.0  # Baseline energy per pod in watts





# Global configuration instance

config = DynoRLConfig()





def get_config() -> DynoRLConfig:

    """Get the global configuration instance"""

    return config





def update_config(**kwargs) -> None:

    """Update configuration with new values"""

    global config

    for key, value in kwargs.items():

        if hasattr(config, key):

            setattr(config, key, value)





def load_config_from_env() -> DynoRLConfig:

    """Load configuration from environment variables"""

    return DynoRLConfig()




    

    # Latency rewards

    LATENCY_SLO_MS = 200.0

    LATENCY_PENALTY_FACTOR = 2.0

    LATENCY_BONUS_FACTOR = 1.0

    

    # Resource utilization rewards

    CPU_UTILIZATION_TARGET = 0.7

    MEMORY_UTILIZATION_TARGET = 0.8

    UTILIZATION_BONUS_FACTOR = 0.5

    

    # Energy consumption rewards

    ENERGY_BASELINE_WATT = 100.0  # Baseline energy consumption per pod

    ENERGY_EFFICIENCY_FACTOR = 0.3

    

    # Cost rewards

    COST_PER_POD_PER_HOUR = 0.05  # Cost per pod per hour

    COST_PENALTY_FACTOR = 0.2

    

    # Scaling stability rewards

    SCALING_PENALTY_FACTOR = 0.1

    STABILITY_BONUS_FACTOR = 0.2





class MonitoringConfig:

    """Configuration for monitoring and metrics"""

    

    # Prometheus queries

    CPU_USAGE_QUERY = 'rate(container_cpu_usage_seconds_total{namespace="{namespace}"}[1m])'

    MEMORY_USAGE_QUERY = 'container_memory_usage_bytes{namespace="{namespace}"}'

    REQUEST_LATENCY_QUERY = 'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{namespace="{namespace}"}[5m]))'

    REQUEST_RATE_QUERY = 'rate(http_requests_total{namespace="{namespace}"}[1m])'

    POD_COUNT_QUERY = 'kube_deployment_status_replicas{namespace="{namespace}"}'

    

    # Energy consumption estimation

    ENERGY_CPU_FACTOR = 0.8  # Energy consumption factor for CPU

    ENERGY_MEMORY_FACTOR = 0.2  # Energy consumption factor for memory

    ENERGY_BASELINE_POD = 50.0  # Baseline energy per pod in watts





# Global configuration instance

config = DynoRLConfig()





def get_config() -> DynoRLConfig:

    """Get the global configuration instance"""

    return config





def update_config(**kwargs) -> None:

    """Update configuration with new values"""

    global config

    for key, value in kwargs.items():

        if hasattr(config, key):

            setattr(config, key, value)





def load_config_from_env() -> DynoRLConfig:

    """Load configuration from environment variables"""

    return DynoRLConfig()



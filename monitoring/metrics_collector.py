"""
Metrics collection for DynoRL
"""
import time
import requests
import logging
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np

from app.config import get_config, MonitoringConfig


class MetricsCollector:
    """
    Collects metrics from Prometheus for DynoRL
    """
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.monitoring_config = MonitoringConfig()
        self.logger = logging.getLogger(__name__)
        
        # Prometheus client
        self.prometheus_url = self.config.prometheus_url
        self.range_url = self.config.prometheus_range_url
        self.instant_url = self.config.prometheus_instant_url
        
        # Cache for metrics
        self.metrics_cache = {}
        self.cache_ttl = 30  # Cache TTL in seconds
        self.last_cache_time = 0
    
    def collect_metrics(self) -> Dict[str, float]:
        """
        Collect all relevant metrics for DynoRL
        
        Returns:
            Dictionary of metrics
        """
        current_time = time.time()
        
        # Use cache if available and not expired
        if (current_time - self.last_cache_time) < self.cache_ttl and self.metrics_cache:
            return self.metrics_cache
        
        metrics = {}
        
        try:
            # Collect metrics for each service
            for service in self.config.monitored_services_list:
                service_metrics = self._collect_service_metrics(service)
                metrics.update(service_metrics)
            
            # Update cache
            self.metrics_cache = metrics
            self.last_cache_time = current_time
            
        except Exception as e:
            self.logger.error(f"Failed to collect metrics: {e}")
            # Return cached metrics if available
            return self.metrics_cache
        
        return metrics
    
    def _collect_service_metrics(self, service: str) -> Dict[str, float]:
        """
        Collect metrics for a specific service
        
        Args:
            service: Service name
            
        Returns:
            Dictionary of metrics for the service
        """
        metrics = {}
        
        try:
            # CPU usage
            cpu_usage = self._query_prometheus(
                self.monitoring_config.CPU_USAGE_QUERY.format(namespace=self.config.namespace),
                service
            )
            metrics[f"{service}_cpu_usage"] = cpu_usage
            
            # Memory usage
            memory_usage = self._query_prometheus(
                self.monitoring_config.MEMORY_USAGE_QUERY.format(namespace=self.config.namespace),
                service
            )
            metrics[f"{service}_memory_usage"] = memory_usage / (1024 * 1024)  # Convert to MB
            
            # Request latency
            latency = self._query_prometheus(
                self.monitoring_config.REQUEST_LATENCY_QUERY.format(namespace=self.config.namespace),
                service
            )
            metrics[f"{service}_latency"] = latency * 1000  # Convert to milliseconds
            
            # Request rate
            request_rate = self._query_prometheus(
                self.monitoring_config.REQUEST_RATE_QUERY.format(namespace=self.config.namespace),
                service
            )
            metrics[f"{service}_request_rate"] = request_rate
            
            # Pod count
            pod_count = self._query_prometheus(
                self.monitoring_config.POD_COUNT_QUERY.format(namespace=self.config.namespace),
                service
            )
            metrics[f"{service}_replicas"] = int(pod_count) if pod_count else 1
            
        except Exception as e:
            self.logger.error(f"Failed to collect metrics for {service}: {e}")
            # Return default values
            metrics.update({
                f"{service}_cpu_usage": 0.0,
                f"{service}_memory_usage": 0.0,
                f"{service}_latency": 0.0,
                f"{service}_request_rate": 0.0,
                f"{service}_replicas": 1
            })
        
        return metrics
    
    def _query_prometheus(self, query: str, service: str) -> float:
        """
        Query Prometheus for a specific metric
        
        Args:
            query: Prometheus query
            service: Service name for filtering
            
        Returns:
            Metric value
        """
        # For demo purposes, skip Prometheus queries and return mock data
        return self._get_mock_metric_value(query, service)
    
    def _get_mock_metric_value(self, query: str, service: str) -> float:
        """Generate mock metric values for demo purposes"""
        import random
        
        if 'cpu' in query.lower():
            return random.uniform(0.1, 0.8)  # CPU usage between 10-80%
        elif 'memory' in query.lower():
            return random.uniform(100, 1000)  # Memory usage in MB
        elif 'latency' in query.lower():
            return random.uniform(50, 300)  # Latency in ms
        elif 'request' in query.lower():
            return random.uniform(10, 100)  # Request rate
        elif 'replicas' in query.lower():
            return random.randint(1, 5)  # Number of replicas
        else:
            return random.uniform(0, 1)  # Default random value
    
    def get_historical_metrics(self, duration: int = 300) -> pd.DataFrame:
        """
        Get historical metrics for the specified duration
        
        Args:
            duration: Duration in seconds
            
        Returns:
            DataFrame with historical metrics
        """
        end_time = int(time.time())
        start_time = end_time - duration
        
        try:
            # Query for historical data
            response = requests.get(
                self.range_url,
                params={
                    'query': self.monitoring_config.CPU_USAGE_QUERY.format(namespace=self.config.namespace),
                    'start': start_time,
                    'end': end_time,
                    'step': '30s'
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data['status'] == 'success':
                    # Process historical data
                    df = self._process_historical_data(data['data']['result'])
                    return df
            
            return pd.DataFrame()
            
        except Exception as e:
            self.logger.error(f"Failed to get historical metrics: {e}")
            return pd.DataFrame()
    
    def _process_historical_data(self, data: List[Dict]) -> pd.DataFrame:
        """
        Process historical data from Prometheus
        
        Args:
            data: Raw data from Prometheus
            
        Returns:
            Processed DataFrame
        """
        df = pd.DataFrame()
        
        for result in data:
            service = result['metric'].get('deployment', 'unknown')
            values = result['values']
            
            if values:
                timestamps = [int(v[0]) for v in values]
                values_list = [float(v[1]) for v in values]
                
                temp_df = pd.DataFrame({
                    'timestamp': timestamps,
                    f'{service}_cpu_usage': values_list
                })
                
                if df.empty:
                    df = temp_df
                else:
                    df = pd.merge(df, temp_df, on='timestamp', how='outer')
        
        return df
    
    def get_energy_consumption(self, metrics: Dict[str, float]) -> float:
        """
        Calculate energy consumption based on metrics
        
        Args:
            metrics: Current metrics
            
        Returns:
            Total energy consumption in watts
        """
        total_energy = 0.0
        
        for service in self.config.monitored_services_list:
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            replica_count = metrics.get(f"{service}_replicas", 1)
            
            # Base energy per pod
            base_energy = self.monitoring_config.ENERGY_BASELINE_POD
            
            # CPU-based energy consumption
            cpu_energy = base_energy * cpu_usage * self.monitoring_config.ENERGY_CPU_FACTOR
            
            # Memory-based energy consumption
            memory_energy = base_energy * memory_usage * self.monitoring_config.ENERGY_MEMORY_FACTOR
            
            # Total energy for this service
            service_energy = (base_energy + cpu_energy + memory_energy) * replica_count
            total_energy += service_energy
        
        return total_energy
    
    def get_cost_estimate(self, metrics: Dict[str, float]) -> float:
        """
        Calculate cost estimate based on metrics
        
        Args:
            metrics: Current metrics
            
        Returns:
            Total cost estimate per hour
        """
        total_cost = 0.0
        
        for service in self.config.monitored_services_list:
            replica_count = metrics.get(f"{service}_replicas", 1)
            cost_per_hour = replica_count * 0.05  # $0.05 per pod per hour
            total_cost += cost_per_hour
        
        return total_cost
    
    def get_slo_violations(self, metrics: Dict[str, float]) -> int:
        """
        Count SLO violations based on metrics
        
        Args:
            metrics: Current metrics
            
        Returns:
            Number of SLO violations
        """
        violations = 0
        
        for service in self.config.monitored_services_list:
            latency = metrics.get(f"{service}_latency", 0.0)
            if latency > self.config.slo_latency_ms:
                violations += 1
        
        return violations
    
    def get_utilization_metrics(self, metrics: Dict[str, float]) -> Dict[str, float]:
        """
        Get resource utilization metrics
        
        Args:
            metrics: Current metrics
            
        Returns:
            Dictionary of utilization metrics
        """
        utilization = {
            'cpu_utilization': 0.0,
            'memory_utilization': 0.0,
            'overall_utilization': 0.0
        }
        
        cpu_usage = []
        memory_usage = []
        
        for service in self.config.monitored_services_list:
            cpu_usage.append(metrics.get(f"{service}_cpu_usage", 0.0))
            memory_usage.append(metrics.get(f"{service}_memory_usage", 0.0))
        
        if cpu_usage:
            utilization['cpu_utilization'] = np.mean(cpu_usage)
        if memory_usage:
            utilization['memory_utilization'] = np.mean(memory_usage)
        
        utilization['overall_utilization'] = (utilization['cpu_utilization'] + utilization['memory_utilization']) / 2
        
        return utilization

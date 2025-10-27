"""
Benchmark evaluation for DynoRL
"""
import time
import logging
from typing import Dict, List, Tuple, Optional
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from abc import ABC, abstractmethod

from app.config import get_config
from monitoring.metrics_collector import MetricsCollector
from monitoring.kubernetes_client import KubernetesClient


class BaselineAutoscaler(ABC):
    """Abstract base class for baseline autoscalers"""
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.k8s_client = KubernetesClient(self.config)
        self.metrics_collector = MetricsCollector(self.config)
        self.logger = logging.getLogger(__name__)
    
    @abstractmethod
    def scale(self, metrics: Dict) -> Dict[str, int]:
        """Scale services based on metrics"""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Get autoscaler name"""
        pass


class HPAAutoscaler(BaselineAutoscaler):
    """HPA (Horizontal Pod Autoscaler) implementation"""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.target_cpu_utilization = 70
        self.target_memory_utilization = 80
    
    def scale(self, metrics: Dict) -> Dict[str, int]:
        """Scale based on HPA logic"""
        scaling_actions = {}
        
        for service in self.config.monitored_services_list:
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            current_replicas = metrics.get(f"{service}_replicas", 1)
            
            # HPA scaling logic
            if cpu_usage > self.target_cpu_utilization / 100.0:
                # Scale up
                new_replicas = min(current_replicas * 2, self.config.max_replicas)
            elif cpu_usage < self.target_cpu_utilization / 100.0 * 0.5:
                # Scale down
                new_replicas = max(current_replicas // 2, self.config.min_replicas)
            else:
                # No change
                new_replicas = current_replicas
            
            scaling_actions[service] = new_replicas
        
        return scaling_actions
    
    def get_name(self) -> str:
        return "HPA"


class VPAAutoscaler(BaselineAutoscaler):
    """VPA (Vertical Pod Autoscaler) implementation"""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.target_cpu_utilization = 80
        self.target_memory_utilization = 85
    
    def scale(self, metrics: Dict) -> Dict[str, int]:
        """Scale based on VPA logic"""
        scaling_actions = {}
        
        for service in self.config.monitored_services_list:
            cpu_usage = metrics.get(f"{service}_cpu_usage", 0.0)
            memory_usage = metrics.get(f"{service}_memory_usage", 0.0)
            current_replicas = metrics.get(f"{service}_replicas", 1)
            
            # VPA scaling logic (more conservative than HPA)
            if cpu_usage > self.target_cpu_utilization / 100.0:
                # Scale up more conservatively
                new_replicas = min(current_replicas + 1, self.config.max_replicas)
            elif cpu_usage < self.target_cpu_utilization / 100.0 * 0.3:
                # Scale down more conservatively
                new_replicas = max(current_replicas - 1, self.config.min_replicas)
            else:
                # No change
                new_replicas = current_replicas
            
            scaling_actions[service] = new_replicas
        
        return scaling_actions
    
    def get_name(self) -> str:
        return "VPA"


class KEDAAutoscaler(BaselineAutoscaler):
    """KEDA (Kubernetes Event-driven Autoscaling) implementation"""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.target_qps = 100  # Target QPS per replica
        self.scale_up_threshold = 1.5
        self.scale_down_threshold = 0.5
    
    def scale(self, metrics: Dict) -> Dict[str, int]:
        """Scale based on KEDA logic"""
        scaling_actions = {}
        
        for service in self.config.monitored_services_list:
            request_rate = metrics.get(f"{service}_request_rate", 0.0)
            current_replicas = metrics.get(f"{service}_replicas", 1)
            
            # KEDA scaling logic based on request rate
            if request_rate > self.target_qps * self.scale_up_threshold:
                # Scale up
                new_replicas = min(current_replicas * 2, self.config.max_replicas)
            elif request_rate < self.target_qps * self.scale_down_threshold:
                # Scale down
                new_replicas = max(current_replicas // 2, self.config.min_replicas)
            else:
                # No change
                new_replicas = current_replicas
            
            scaling_actions[service] = new_replicas
        
        return scaling_actions
    
    def get_name(self) -> str:
        return "KEDA"


class BenchmarkEvaluator:
    """Benchmark evaluator for DynoRL vs baseline autoscalers"""
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.metrics_collector = MetricsCollector(self.config)
        self.k8s_client = KubernetesClient(self.config)
        self.logger = logging.getLogger(__name__)
        
        # Initialize baseline autoscalers
        self.baseline_autoscalers = [
            HPAAutoscaler(self.config),
            VPAAutoscaler(self.config),
            KEDAAutoscaler(self.config)
        ]
        
        # Evaluation results
        self.evaluation_results = {}
    
    def run_benchmark(self, duration: int = 1800, workload_pattern: str = "burst") -> Dict:
        """
        Run benchmark comparison
        
        Args:
            duration: Benchmark duration in seconds
            workload_pattern: Workload pattern to test
            
        Returns:
            Benchmark results
        """
        self.logger.info(f"Starting benchmark for {duration} seconds with {workload_pattern} workload")
        
        # Initialize results
        results = {
            'dynorl': self._evaluate_autoscaler('DynoRL', duration, workload_pattern),
            'baselines': {}
        }
        
        # Evaluate baseline autoscalers
        for autoscaler in self.baseline_autoscalers:
            name = autoscaler.get_name()
            self.logger.info(f"Evaluating {name}")
            results['baselines'][name] = self._evaluate_autoscaler(name, duration, workload_pattern, autoscaler)
        
        # Generate comparison report
        comparison_report = self._generate_comparison_report(results)
        
        # Save results
        self._save_results(results, comparison_report)
        
        return results
    
    def _evaluate_autoscaler(self, name: str, duration: int, workload_pattern: str, 
                           autoscaler: Optional[BaselineAutoscaler] = None) -> Dict:
        """
        Evaluate a specific autoscaler
        
        Args:
            name: Autoscaler name
            duration: Evaluation duration
            workload_pattern: Workload pattern
            autoscaler: Autoscaler instance (None for DynoRL)
            
        Returns:
            Evaluation results
        """
        start_time = time.time()
        step_count = 0
        
        # Performance metrics
        metrics_history = {
            'timestamps': [],
            'rewards': [],
            'slo_violations': [],
            'energy_consumption': [],
            'cost_accumulated': [],
            'replica_counts': [],
            'cpu_utilization': [],
            'memory_utilization': [],
            'request_latency': []
        }
        
        # Initialize state
        state = self._get_initial_state()
        
        while time.time() - start_time < duration:
            try:
                # Get current metrics
                metrics = self.metrics_collector.collect_metrics()
                
                # Select action
                if autoscaler:
                    # Use baseline autoscaler
                    action = autoscaler.scale(metrics)
                else:
                    # Use DynoRL agent (would need to implement)
                    action = self._dynorl_action(state, metrics)
                
                # Execute action
                self._execute_scaling_action(action)
                
                # Calculate performance metrics
                performance_metrics = self._calculate_performance_metrics(metrics, action)
                
                # Update metrics history
                current_time = time.time()
                metrics_history['timestamps'].append(current_time)
                metrics_history['rewards'].append(performance_metrics['reward'])
                metrics_history['slo_violations'].append(performance_metrics['slo_violations'])
                metrics_history['energy_consumption'].append(performance_metrics['energy_consumption'])
                metrics_history['cost_accumulated'].append(performance_metrics['cost_accumulated'])
                metrics_history['replica_counts'].append(action.copy())
                metrics_history['cpu_utilization'].append(performance_metrics['cpu_utilization'])
                metrics_history['memory_utilization'].append(performance_metrics['memory_utilization'])
                metrics_history['request_latency'].append(performance_metrics['request_latency'])
                
                # Update state
                state = self._update_state(state, action, metrics)
                
                step_count += 1
                
                # Sleep between steps
                time.sleep(self.config.scaling_interval)
                
            except Exception as e:
                self.logger.error(f"Error in evaluation: {e}")
                time.sleep(5)
        
        # Calculate summary metrics
        summary_metrics = self._calculate_summary_metrics(metrics_history)
        
        return {
            'name': name,
            'duration': duration,
            'step_count': step_count,
            'metrics_history': metrics_history,
            'summary_metrics': summary_metrics
        }
    
    def _get_initial_state(self) -> np.ndarray:
        """Get initial state"""
        return np.random.random(self.config.state_dim).astype(np.float32)
    
    def _dynorl_action(self, state: np.ndarray, metrics: Dict) -> Dict[str, int]:
        """Get DynoRL action (placeholder)"""
        # This would use the actual DynoRL agent
        action = {}
        for service in self.config.monitored_services_list:
            action[service] = np.random.randint(
                self.config.min_replicas,
                self.config.max_replicas + 1
            )
        return action
    
    def _execute_scaling_action(self, action: Dict[str, int]):
        """Execute scaling action"""
        for service, replica_count in action.items():
            try:
                self.k8s_client.scale_deployment(service, replica_count)
            except Exception as e:
                self.logger.error(f"Failed to scale {service}: {e}")
    
    def _calculate_performance_metrics(self, metrics: Dict, action: Dict[str, int]) -> Dict:
        """Calculate performance metrics"""
        # SLO violations
        slo_violations = 0
        for service in self.config.monitored_services_list:
            latency = metrics.get(f"{service}_latency", 0.0)
            if latency > self.config.slo_latency_ms:
                slo_violations += 1
        
        # Energy consumption
        energy_consumption = self.metrics_collector.get_energy_consumption(metrics)
        
        # Cost
        cost_accumulated = self.metrics_collector.get_cost_estimate(action)
        
        # CPU utilization
        cpu_utilization = np.mean([
            metrics.get(f"{service}_cpu_usage", 0.0)
            for service in self.config.monitored_services_list
        ])
        
        # Memory utilization
        memory_utilization = np.mean([
            metrics.get(f"{service}_memory_usage", 0.0)
            for service in self.config.monitored_services_list
        ])
        
        # Request latency
        request_latency = np.mean([
            metrics.get(f"{service}_latency", 0.0)
            for service in self.config.monitored_services_list
        ])
        
        # Reward calculation
        reward = self._calculate_reward(
            slo_violations, energy_consumption, cost_accumulated,
            cpu_utilization, memory_utilization, request_latency
        )
        
        return {
            'reward': reward,
            'slo_violations': slo_violations,
            'energy_consumption': energy_consumption,
            'cost_accumulated': cost_accumulated,
            'cpu_utilization': cpu_utilization,
            'memory_utilization': memory_utilization,
            'request_latency': request_latency
        }
    
    def _calculate_reward(self, slo_violations: int, energy_consumption: float, 
                         cost_accumulated: float, cpu_utilization: float,
                         memory_utilization: float, request_latency: float) -> float:
        """Calculate reward"""
        # Latency reward
        latency_reward = 1.0 if request_latency <= self.config.slo_latency_ms else 0.0
        
        # Energy reward
        energy_reward = -energy_consumption / 1000.0
        
        # Cost reward
        cost_reward = -cost_accumulated / 100.0
        
        # Utilization reward
        utilization_reward = (cpu_utilization + memory_utilization) / 2
        
        # SLO violation penalty
        slo_penalty = -slo_violations * 0.5
        
        # Combine rewards
        total_reward = (
            self.config.latency_weight * latency_reward +
            self.config.energy_weight * energy_reward +
            self.config.cost_weight * cost_reward +
            0.1 * utilization_reward +
            slo_penalty
        )
        
        return total_reward
    
    def _update_state(self, state: np.ndarray, action: Dict[str, int], metrics: Dict) -> np.ndarray:
        """Update state"""
        # Simple state update (would be more sophisticated in real implementation)
        return state + np.random.normal(0, 0.1, state.shape).astype(np.float32)
    
    def _calculate_summary_metrics(self, metrics_history: Dict) -> Dict:
        """Calculate summary metrics"""
        return {
            'average_reward': np.mean(metrics_history['rewards']),
            'total_slo_violations': sum(metrics_history['slo_violations']),
            'slo_violation_rate': sum(metrics_history['slo_violations']) / len(metrics_history['slo_violations']),
            'average_energy_consumption': np.mean(metrics_history['energy_consumption']),
            'total_cost': metrics_history['cost_accumulated'][-1] if metrics_history['cost_accumulated'] else 0,
            'average_cpu_utilization': np.mean(metrics_history['cpu_utilization']),
            'average_memory_utilization': np.mean(metrics_history['memory_utilization']),
            'average_request_latency': np.mean(metrics_history['request_latency']),
            'scaling_events': len(metrics_history['replica_counts']),
            'energy_efficiency': 1.0 / (np.mean(metrics_history['energy_consumption']) + 1e-6),
            'cost_efficiency': 1.0 / (metrics_history['cost_accumulated'][-1] + 1e-6) if metrics_history['cost_accumulated'] else 0
        }
    
    def _generate_comparison_report(self, results: Dict) -> Dict:
        """Generate comparison report"""
        report = {
            'summary': {},
            'detailed_comparison': {},
            'recommendations': []
        }
        
        # Summary comparison
        dynorl_metrics = results['dynorl']['summary_metrics']
        baseline_metrics = results['baselines']
        
        report['summary'] = {
            'dynorl': dynorl_metrics,
            'baselines': baseline_metrics
        }
        
        # Detailed comparison
        for baseline_name, baseline_metrics in baseline_metrics.items():
            comparison = {
                'slo_violation_rate': {
                    'dynorl': dynorl_metrics['slo_violation_rate'],
                    'baseline': baseline_metrics['summary_metrics']['slo_violation_rate'],
                    'improvement': (baseline_metrics['summary_metrics']['slo_violation_rate'] - dynorl_metrics['slo_violation_rate']) / baseline_metrics['summary_metrics']['slo_violation_rate'] * 100
                },
                'energy_efficiency': {
                    'dynorl': dynorl_metrics['energy_efficiency'],
                    'baseline': baseline_metrics['summary_metrics']['energy_efficiency'],
                    'improvement': (dynorl_metrics['energy_efficiency'] - baseline_metrics['summary_metrics']['energy_efficiency']) / baseline_metrics['summary_metrics']['energy_efficiency'] * 100
                },
                'cost_efficiency': {
                    'dynorl': dynorl_metrics['cost_efficiency'],
                    'baseline': baseline_metrics['summary_metrics']['cost_efficiency'],
                    'improvement': (dynorl_metrics['cost_efficiency'] - baseline_metrics['summary_metrics']['cost_efficiency']) / baseline_metrics['summary_metrics']['cost_efficiency'] * 100
                }
            }
            report['detailed_comparison'][baseline_name] = comparison
        
        # Generate recommendations
        if dynorl_metrics['slo_violation_rate'] < 0.05:
            report['recommendations'].append("DynoRL shows excellent SLO compliance")
        if dynorl_metrics['energy_efficiency'] > 0.8:
            report['recommendations'].append("DynoRL demonstrates high energy efficiency")
        if dynorl_metrics['cost_efficiency'] > 0.8:
            report['recommendations'].append("DynoRL shows good cost efficiency")
        
        return report
    
    def _save_results(self, results: Dict, comparison_report: Dict):
        """Save evaluation results"""
        import json
        import os
        
        # Create results directory
        os.makedirs('evaluation/results', exist_ok=True)
        
        # Save results
        with open('evaluation/results/benchmark_results.json', 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        with open('evaluation/results/comparison_report.json', 'w') as f:
            json.dump(comparison_report, f, indent=2, default=str)
        
        # Generate visualization
        self._generate_visualization(results)
        
        self.logger.info("Benchmark results saved to evaluation/results/")
    
    def _generate_visualization(self, results: Dict):
        """Generate visualization plots"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('DynoRL vs Baseline Autoscalers Comparison', fontsize=16)
        
        # Prepare data
        autoscalers = ['DynoRL'] + list(results['baselines'].keys())
        slo_rates = [results['dynorl']['summary_metrics']['slo_violation_rate']]
        energy_eff = [results['dynorl']['summary_metrics']['energy_efficiency']]
        cost_eff = [results['dynorl']['summary_metrics']['cost_efficiency']]
        avg_rewards = [results['dynorl']['summary_metrics']['average_reward']]
        
        for baseline_name in results['baselines'].keys():
            baseline_metrics = results['baselines'][baseline_name]['summary_metrics']
            slo_rates.append(baseline_metrics['slo_violation_rate'])
            energy_eff.append(baseline_metrics['energy_efficiency'])
            cost_eff.append(baseline_metrics['cost_efficiency'])
            avg_rewards.append(baseline_metrics['average_reward'])
        
        # SLO violation rate
        axes[0, 0].bar(autoscalers, slo_rates)
        axes[0, 0].set_title('SLO Violation Rate')
        axes[0, 0].set_ylabel('Violation Rate')
        axes[0, 0].tick_params(axis='x', rotation=45)
        
        # Energy efficiency
        axes[0, 1].bar(autoscalers, energy_eff)
        axes[0, 1].set_title('Energy Efficiency')
        axes[0, 1].set_ylabel('Efficiency Score')
        axes[0, 1].tick_params(axis='x', rotation=45)
        
        # Cost efficiency
        axes[1, 0].bar(autoscalers, cost_eff)
        axes[1, 0].set_title('Cost Efficiency')
        axes[1, 0].set_ylabel('Efficiency Score')
        axes[1, 0].tick_params(axis='x', rotation=45)
        
        # Average reward
        axes[1, 1].bar(autoscalers, avg_rewards)
        axes[1, 1].set_title('Average Reward')
        axes[1, 1].set_ylabel('Reward')
        axes[1, 1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig('evaluation/results/comparison_plot.png', dpi=300, bbox_inches='tight')
        plt.close()

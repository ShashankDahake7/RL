"""
Simple DynoRL Demo - Standalone version without Kubernetes
"""
import os
import time
import logging
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List
import argparse

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SimpleDynoRLDemo:
    """
    Simple DynoRL Demo without Kubernetes dependencies
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Demo state
        self.demo_running = False
        self.demo_start_time = None
        self.step_count = 0
        
        # Performance tracking
        self.performance_history = {
            'timestamps': [],
            'rewards': [],
            'slo_violations': [],
            'energy_consumption': [],
            'cost_accumulated': [],
            'replica_counts': []
        }
        
        # Simulated services
        self.services = ['frontend', 'backend', 'database', 'cache']
        self.current_replicas = {service: 1 for service in self.services}
        
    def run_demo(self, duration: int = 300, workload_pattern: str = "burst"):
        """
        Run the DynoRL demo
        
        Args:
            duration: Demo duration in seconds
            workload_pattern: Workload pattern to simulate
        """
        self.logger.info(f"Starting DynoRL demo for {duration} seconds with {workload_pattern} workload")
        
        # Initialize demo
        self.demo_running = True
        self.demo_start_time = time.time()
        
        # Run demo loop
        while self.demo_running and (time.time() - self.demo_start_time) < duration:
            try:
                # Simulate metrics collection
                metrics = self._simulate_metrics()
                
                # Simulate RL agent decision
                action = self._simulate_rl_action(metrics)
                
                # Execute scaling action
                self._execute_scaling_action(action)
                
                # Calculate reward
                reward = self._calculate_reward(metrics, action)
                
                # Update performance tracking
                self._update_performance_tracking(reward, metrics, action)
                
                # Log progress
                if self.step_count % 10 == 0:
                    self.logger.info(f"Step {self.step_count}: Reward={reward:.3f}, "
                                   f"SLO Violations={metrics.get('slo_violations', 0)}, "
                                   f"Energy={metrics.get('energy_consumption', 0):.2f}W")
                
                self.step_count += 1
                
                # Sleep between steps
                time.sleep(5)  # 5 second intervals
                
            except Exception as e:
                self.logger.error(f"Error in demo loop: {e}")
                time.sleep(5)
        
        # Stop demo
        self.demo_running = False
        self.logger.info("Demo completed")
        
        # Generate results
        self._generate_results()
    
    def _simulate_metrics(self) -> Dict:
        """Simulate metrics collection"""
        metrics = {}
        
        for service in self.services:
            # Simulate CPU usage (0-1)
            metrics[f"{service}_cpu_usage"] = np.random.uniform(0.1, 0.9)
            
            # Simulate memory usage (0-1)
            metrics[f"{service}_memory_usage"] = np.random.uniform(0.2, 0.8)
            
            # Simulate latency (ms)
            base_latency = 50 + np.random.uniform(0, 100)
            metrics[f"{service}_latency"] = base_latency
            
            # Simulate request rate (req/s)
            metrics[f"{service}_request_rate"] = np.random.uniform(10, 100)
            
            # Current replica count
            metrics[f"{service}_replicas"] = self.current_replicas[service]
        
        # Calculate SLO violations
        slo_violations = sum(1 for service in self.services 
                           if metrics[f"{service}_latency"] > 200)
        metrics['slo_violations'] = slo_violations
        
        # Calculate energy consumption
        total_energy = sum(
            (50 + metrics[f"{service}_cpu_usage"] * 30) * self.current_replicas[service]
            for service in self.services
        )
        metrics['energy_consumption'] = total_energy
        
        return metrics
    
    def _simulate_rl_action(self, metrics: Dict) -> Dict[str, int]:
        """Simulate RL agent action"""
        action = {}
        
        for service in self.services:
            cpu_usage = metrics[f"{service}_cpu_usage"]
            latency = metrics[f"{service}_latency"]
            
            # Simple RL-like logic
            if cpu_usage > 0.8 or latency > 200:
                # Scale up
                new_replicas = min(self.current_replicas[service] + 1, 8)
            elif cpu_usage < 0.3 and latency < 100:
                # Scale down
                new_replicas = max(self.current_replicas[service] - 1, 1)
            else:
                # No change
                new_replicas = self.current_replicas[service]
            
            action[service] = new_replicas
        
        return action
    
    def _execute_scaling_action(self, action: Dict[str, int]):
        """Execute scaling action"""
        for service, replica_count in action.items():
            self.current_replicas[service] = replica_count
            self.logger.debug(f"Scaled {service} to {replica_count} replicas")
    
    def _calculate_reward(self, metrics: Dict, action: Dict[str, int]) -> float:
        """Calculate reward"""
        # Latency reward
        latency_reward = 0.0
        for service in self.services:
            latency = metrics[f"{service}_latency"]
            if latency <= 200:
                latency_reward += 1.0
            else:
                latency_reward -= (latency - 200) / 200.0
        
        # Energy reward
        energy_consumption = metrics['energy_consumption']
        energy_reward = -energy_consumption / 1000.0
        
        # Cost reward
        total_cost = sum(replica_count * 0.05 for replica_count in action.values())
        cost_reward = -total_cost / 100.0
        
        # SLO violation penalty
        slo_penalty = -metrics['slo_violations'] * 0.5
        
        # Combine rewards
        total_reward = (
            0.5 * latency_reward +
            0.3 * energy_reward +
            0.2 * cost_reward +
            slo_penalty
        )
        
        return total_reward
    
    def _update_performance_tracking(self, reward: float, metrics: Dict, action: Dict[str, int]):
        """Update performance tracking"""
        current_time = time.time()
        
        self.performance_history['timestamps'].append(current_time)
        self.performance_history['rewards'].append(reward)
        self.performance_history['slo_violations'].append(metrics.get('slo_violations', 0))
        self.performance_history['energy_consumption'].append(metrics.get('energy_consumption', 0))
        self.performance_history['cost_accumulated'].append(sum(replica_count * 0.05 for replica_count in action.values()))
        self.performance_history['replica_counts'].append(action.copy())
    
    def _generate_results(self):
        """Generate demo results and visualizations"""
        self.logger.info("Generating demo results...")
        
        # Create results directory
        import os
        results_dir = os.path.join(os.path.dirname(__file__), 'results')
        os.makedirs(results_dir, exist_ok=True)
        
        # Generate performance plots
        self._generate_performance_plots()
        
        # Generate metrics report
        self._generate_metrics_report()
        
        self.logger.info("Demo results generated in demo/results/")
    
    def _generate_performance_plots(self):
        """Generate performance visualization plots"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('DynoRL Performance Metrics', fontsize=16)
        
        # Reward over time
        axes[0, 0].plot(self.performance_history['timestamps'], 
                       self.performance_history['rewards'])
        axes[0, 0].set_title('Reward Over Time')
        axes[0, 0].set_xlabel('Time (s)')
        axes[0, 0].set_ylabel('Reward')
        axes[0, 0].grid(True)
        
        # SLO violations
        axes[0, 1].plot(self.performance_history['timestamps'], 
                       self.performance_history['slo_violations'])
        axes[0, 1].set_title('SLO Violations Over Time')
        axes[0, 1].set_xlabel('Time (s)')
        axes[0, 1].set_ylabel('SLO Violations')
        axes[0, 1].grid(True)
        
        # Energy consumption
        axes[1, 0].plot(self.performance_history['timestamps'], 
                       self.performance_history['energy_consumption'])
        axes[1, 0].set_title('Energy Consumption Over Time')
        axes[1, 0].set_xlabel('Time (s)')
        axes[1, 0].set_ylabel('Energy (W)')
        axes[1, 0].grid(True)
        
        # Cost accumulation
        axes[1, 1].plot(self.performance_history['timestamps'], 
                       self.performance_history['cost_accumulated'])
        axes[1, 1].set_title('Cost Accumulation Over Time')
        axes[1, 1].set_xlabel('Time (s)')
        axes[1, 1].set_ylabel('Cost ($)')
        axes[1, 1].grid(True)
        
        plt.tight_layout()
        results_dir = os.path.join(os.path.dirname(__file__), 'results')
        plt.savefig(os.path.join(results_dir, 'performance_metrics.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    def _generate_metrics_report(self):
        """Generate metrics report"""
        report = {
            'demo_duration': time.time() - self.demo_start_time,
            'total_steps': len(self.performance_history['rewards']),
            'average_reward': np.mean(self.performance_history['rewards']),
            'total_slo_violations': sum(self.performance_history['slo_violations']),
            'average_energy_consumption': np.mean(self.performance_history['energy_consumption']),
            'total_cost': self.performance_history['cost_accumulated'][-1] if self.performance_history['cost_accumulated'] else 0,
            'slo_violation_rate': sum(self.performance_history['slo_violations']) / len(self.performance_history['slo_violations']) if self.performance_history['slo_violations'] else 0
        }
        
        # Save report
        import json
        results_dir = os.path.join(os.path.dirname(__file__), 'results')
        with open(os.path.join(results_dir, 'metrics_report.json'), 'w') as f:
            json.dump(report, f, indent=2)
        
        # Print report
        print("\nDynoRL Demo Results:")
        print(f"  Demo Duration: {report['demo_duration']:.2f} seconds")
        print(f"  Total Steps: {report['total_steps']}")
        print(f"  Average Reward: {report['average_reward']:.3f}")
        print(f"  Total SLO Violations: {report['total_slo_violations']}")
        print(f"  SLO Violation Rate: {report['slo_violation_rate']:.3f}")
        print(f"  Average Energy Consumption: {report['average_energy_consumption']:.2f}W")
        print(f"  Total Cost: ${report['total_cost']:.4f}")
    
    def stop_demo(self):
        """Stop the demo"""
        self.demo_running = False
        self.logger.info("Demo stopped")


def main():
    """Main demo function"""
    parser = argparse.ArgumentParser(description='Simple DynoRL Demo')
    parser.add_argument('--duration', type=int, default=300, help='Demo duration in seconds')
    parser.add_argument('--workload', type=str, default='burst', help='Workload pattern')
    
    args = parser.parse_args()
    
    # Create and run demo
    demo = SimpleDynoRLDemo()
    
    try:
        demo.run_demo(duration=args.duration, workload_pattern=args.workload)
    except KeyboardInterrupt:
        demo.stop_demo()
        print("\nDemo stopped by user")
    except Exception as e:
        print(f"Demo failed: {e}")
        demo.stop_demo()


if __name__ == "__main__":
    main()

"""
Kubernetes client for DynoRL
"""
import logging
from typing import Dict, List, Optional, Any
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from app.config import get_config


class KubernetesClient:
    """
    Kubernetes client for DynoRL operations
    """
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.logger = logging.getLogger(__name__)
        self.connected = False
        
        # Load Kubernetes configuration
        try:
            if self.config.kube_config_path:
                from kubernetes import config as k8s_config
                k8s_config.load_kube_config(config_file=self.config.kube_config_path)
            else:
                from kubernetes import config as k8s_config
                k8s_config.load_incluster_config()  # For in-cluster deployment
            
            # Initialize API clients
            self.apps_v1 = client.AppsV1Api()
            self.core_v1 = client.CoreV1Api()
            self.autoscaling_v1 = client.AutoscalingV1Api()
            self.connected = True
            
        except Exception as e:
            # For demo purposes, run in simulation mode
            self.logger.info("Running in simulation mode - Kubernetes cluster not available")
            self.connected = False
            self.apps_v1 = None
            self.core_v1 = None
            self.autoscaling_v1 = None
        
        # Namespace
        self.namespace = self.config.namespace
    
    def get_deployments(self) -> List[Dict[str, Any]]:
        """
        Get all deployments in the namespace
        
        Returns:
            List of deployment information
        """
        if not self.connected:
            # Return mock deployments for simulation
            return [
                {"name": "frontend", "replicas": 1, "ready_replicas": 1},
                {"name": "backend", "replicas": 1, "ready_replicas": 1},
                {"name": "database", "replicas": 1, "ready_replicas": 1},
                {"name": "cache", "replicas": 1, "ready_replicas": 1}
            ]
        
        try:
            response = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
            deployments = []
            
            for deployment in response.items:
                deployment_info = {
                    'name': deployment.metadata.name,
                    'namespace': deployment.metadata.namespace,
                    'replicas': deployment.spec.replicas,
                    'ready_replicas': deployment.status.ready_replicas or 0,
                    'available_replicas': deployment.status.available_replicas or 0,
                    'labels': deployment.metadata.labels or {}
                }
                deployments.append(deployment_info)
            
            return deployments
            
        except ApiException as e:
            self.logger.error(f"Failed to get deployments: {e}")
            return []
    
    def get_deployment(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get specific deployment information
        
        Args:
            name: Deployment name
            
        Returns:
            Deployment information or None
        """
        try:
            deployment = self.apps_v1.read_namespaced_deployment(
                name=name,
                namespace=self.namespace
            )
            
            return {
                'name': deployment.metadata.name,
                'namespace': deployment.metadata.namespace,
                'replicas': deployment.spec.replicas,
                'ready_replicas': deployment.status.ready_replicas or 0,
                'available_replicas': deployment.status.available_replicas or 0,
                'labels': deployment.metadata.labels or {}
            }
            
        except ApiException as e:
            self.logger.error(f"Failed to get deployment {name}: {e}")
            return None
    
    def scale_deployment(self, name: str, replicas: int) -> bool:
        """
        Scale a deployment to the specified number of replicas
        
        Args:
            name: Deployment name
            replicas: Number of replicas
            
        Returns:
            True if successful, False otherwise
        """
        if not self.connected:
            # Simulation mode - just log the action
            self.logger.info(f"Simulation: Scaling {name} to {replicas} replicas")
            return True
        
        try:
            # Validate replica count
            if replicas < self.config.min_replicas:
                replicas = self.config.min_replicas
            elif replicas > self.config.max_replicas:
                replicas = self.config.max_replicas
            
            # Create scale object
            scale = client.V1Scale(
                spec=client.V1ScaleSpec(replicas=replicas)
            )
            
            # Update deployment scale
            self.apps_v1.patch_namespaced_deployment_scale(
                name=name,
                namespace=self.namespace,
                body=scale
            )
            
            self.logger.info(f"Scaled deployment {name} to {replicas} replicas")
            return True
            
        except ApiException as e:
            self.logger.error(f"Failed to scale deployment {name}: {e}")
            return False
    
    def get_pods(self, deployment_name: str = None) -> List[Dict[str, Any]]:
        """
        Get pods for a specific deployment or all pods
        
        Args:
            deployment_name: Optional deployment name filter
            
        Returns:
            List of pod information
        """
        try:
            if deployment_name:
                # Get pods for specific deployment
                label_selector = f"app={deployment_name}"
                response = self.core_v1.list_namespaced_pod(
                    namespace=self.namespace,
                    label_selector=label_selector
                )
            else:
                # Get all pods in namespace
                response = self.core_v1.list_namespaced_pod(namespace=self.namespace)
            
            pods = []
            for pod in response.items:
                pod_info = {
                    'name': pod.metadata.name,
                    'namespace': pod.metadata.namespace,
                    'status': pod.status.phase,
                    'ready': pod.status.conditions[0].status if pod.status.conditions else False,
                    'labels': pod.metadata.labels or {},
                    'node_name': pod.spec.node_name
                }
                pods.append(pod_info)
            
            return pods
            
        except ApiException as e:
            self.logger.error(f"Failed to get pods: {e}")
            return []
    
    def get_services(self) -> List[Dict[str, Any]]:
        """
        Get all services in the namespace
        
        Returns:
            List of service information
        """
        try:
            response = self.core_v1.list_namespaced_service(namespace=self.namespace)
            services = []
            
            for service in response.items:
                service_info = {
                    'name': service.metadata.name,
                    'namespace': service.metadata.namespace,
                    'type': service.spec.type,
                    'cluster_ip': service.spec.cluster_ip,
                    'ports': [port.port for port in service.spec.ports] if service.spec.ports else [],
                    'labels': service.metadata.labels or {}
                }
                services.append(service_info)
            
            return services
            
        except ApiException as e:
            self.logger.error(f"Failed to get services: {e}")
            return []
    
    def get_hpa(self, deployment_name: str = None) -> List[Dict[str, Any]]:
        """
        Get Horizontal Pod Autoscaler information
        
        Args:
            deployment_name: Optional deployment name filter
            
        Returns:
            List of HPA information
        """
        try:
            if deployment_name:
                # Get HPA for specific deployment
                hpa = self.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler(
                    name=deployment_name,
                    namespace=self.namespace
                )
                hpa_info = {
                    'name': hpa.metadata.name,
                    'namespace': hpa.metadata.namespace,
                    'min_replicas': hpa.spec.min_replicas,
                    'max_replicas': hpa.spec.max_replicas,
                    'current_replicas': hpa.status.current_replicas,
                    'desired_replicas': hpa.status.desired_replicas,
                    'target_cpu_utilization': hpa.spec.target_cpu_utilization_percentage
                }
                return [hpa_info]
            else:
                # Get all HPAs
                response = self.autoscaling_v1.list_namespaced_horizontal_pod_autoscaler(
                    namespace=self.namespace
                )
                hpas = []
                
                for hpa in response.items:
                    hpa_info = {
                        'name': hpa.metadata.name,
                        'namespace': hpa.metadata.namespace,
                        'min_replicas': hpa.spec.min_replicas,
                        'max_replicas': hpa.spec.max_replicas,
                        'current_replicas': hpa.status.current_replicas,
                        'desired_replicas': hpa.status.desired_replicas,
                        'target_cpu_utilization': hpa.spec.target_cpu_utilization_percentage
                    }
                    hpas.append(hpa_info)
                
                return hpas
                
        except ApiException as e:
            self.logger.error(f"Failed to get HPA: {e}")
            return []
    
    def create_hpa(self, deployment_name: str, min_replicas: int, max_replicas: int, 
                   target_cpu_utilization: int = 70) -> bool:
        """
        Create Horizontal Pod Autoscaler for a deployment
        
        Args:
            deployment_name: Deployment name
            min_replicas: Minimum replicas
            max_replicas: Maximum replicas
            target_cpu_utilization: Target CPU utilization percentage
            
        Returns:
            True if successful, False otherwise
        """
        try:
            hpa = client.V1HorizontalPodAutoscaler(
                metadata=client.V1ObjectMeta(name=deployment_name),
                spec=client.V1HorizontalPodAutoscalerSpec(
                    scale_target_ref=client.V1CrossVersionObjectReference(
                        api_version="apps/v1",
                        kind="Deployment",
                        name=deployment_name
                    ),
                    min_replicas=min_replicas,
                    max_replicas=max_replicas,
                    target_cpu_utilization_percentage=target_cpu_utilization
                )
            )
            
            self.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler(
                namespace=self.namespace,
                body=hpa
            )
            
            self.logger.info(f"Created HPA for deployment {deployment_name}")
            return True
            
        except ApiException as e:
            self.logger.error(f"Failed to create HPA for {deployment_name}: {e}")
            return False
    
    def delete_hpa(self, deployment_name: str) -> bool:
        """
        Delete Horizontal Pod Autoscaler for a deployment
        
        Args:
            deployment_name: Deployment name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler(
                name=deployment_name,
                namespace=self.namespace
            )
            
            self.logger.info(f"Deleted HPA for deployment {deployment_name}")
            return True
            
        except ApiException as e:
            self.logger.error(f"Failed to delete HPA for {deployment_name}: {e}")
            return False
    
    def get_node_metrics(self) -> List[Dict[str, Any]]:
        """
        Get node metrics and information
        
        Returns:
            List of node information
        """
        try:
            response = self.core_v1.list_node()
            nodes = []
            
            for node in response.items:
                node_info = {
                    'name': node.metadata.name,
                    'status': node.status.conditions[-1].type if node.status.conditions else 'Unknown',
                    'labels': node.metadata.labels or {},
                    'capacity': {
                        'cpu': node.status.capacity.get('cpu', '0'),
                        'memory': node.status.capacity.get('memory', '0')
                    },
                    'allocatable': {
                        'cpu': node.status.allocatable.get('cpu', '0'),
                        'memory': node.status.allocatable.get('memory', '0')
                    }
                }
                nodes.append(node_info)
            
            return nodes
            
        except ApiException as e:
            self.logger.error(f"Failed to get node metrics: {e}")
            return []
    
    def is_deployment_ready(self, name: str) -> bool:
        """
        Check if deployment is ready
        
        Args:
            name: Deployment name
            
        Returns:
            True if deployment is ready, False otherwise
        """
        try:
            deployment = self.apps_v1.read_namespaced_deployment(
                name=name,
                namespace=self.namespace
            )
            
            return (deployment.status.ready_replicas == deployment.spec.replicas and
                    deployment.status.available_replicas == deployment.spec.replicas)
            
        except ApiException as e:
            self.logger.error(f"Failed to check deployment readiness for {name}: {e}")
            return False
    
    def wait_for_deployment_ready(self, name: str, timeout: int = 300) -> bool:
        """
        Wait for deployment to be ready
        
        Args:
            name: Deployment name
            timeout: Timeout in seconds
            
        Returns:
            True if deployment becomes ready, False if timeout
        """
        import time
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.is_deployment_ready(name):
                return True
            time.sleep(5)
        
        return False

# Kubernetes for AI Agent Deployment

Production-grade orchestration for AI agents at scale.

## Why Kubernetes for AI Agents?

✅ **Auto-scaling** - Scale based on load
✅ **Self-healing** - Auto-restart failed containers
✅ **Load balancing** - Distribute traffic
✅ **Rolling updates** - Zero-downtime deployments
✅ **Resource management** - CPU/GPU scheduling

---

## Core Concepts

### Pod
Single instance of an agent container

### Deployment
Manages multiple replicas of pods

### Service
Exposes pods to network traffic

### Ingress
External access with routing rules

---

## Examples

### 1. Basic Agent Deployment

**deployment.yaml**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-agent
  labels:
    app: ai-agent
spec:
  replicas: 3  # Run 3 instances
  selector:
    matchLabels:
      app: ai-agent
  template:
    metadata:
      labels:
        app: ai-agent
    spec:
      containers:
      - name: agent
        image: gcr.io/project/agent:v1.0.0
        ports:
        - containerPort: 8080
        env:
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: anthropic-api-key
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
```

**Apply**:
```bash
kubectl apply -f deployment.yaml
kubectl get deployments
kubectl get pods
```

---

### 2. Service (Load Balancer)

**service.yaml**:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: ai-agent-service
spec:
  type: LoadBalancer
  selector:
    app: ai-agent
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
```

**Apply**:
```bash
kubectl apply -f service.yaml
kubectl get services

# Get external IP
kubectl get service ai-agent-service -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
```

---

### 3. Horizontal Pod Autoscaler (HPA)

**hpa.yaml**:
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ai-agent-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-agent
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

**Apply**:
```bash
kubectl apply -f hpa.yaml
kubectl get hpa

# Watch scaling
kubectl get hpa -w
```

---

### 4. Secrets Management

**secrets.yaml**:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: api-secrets
type: Opaque
stringData:
  anthropic-api-key: "sk-ant-..."
  openai-api-key: "sk-..."
```

**Or create from command**:
```bash
kubectl create secret generic api-secrets \
  --from-literal=anthropic-api-key=$ANTHROPIC_API_KEY \
  --from-literal=openai-api-key=$OPENAI_API_KEY
```

---

### 5. ConfigMap (Configuration)

**configmap.yaml**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: agent-config
data:
  MODEL_NAME: "claude-3-5-sonnet-20241022"
  MAX_TOKENS: "1024"
  TEMPERATURE: "0.7"
```

**Use in deployment**:
```yaml
spec:
  containers:
  - name: agent
    envFrom:
    - configMapRef:
        name: agent-config
```

---

### 6. GPU Workload (Training)

**training-job.yaml**:
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: agent-training
spec:
  template:
    spec:
      containers:
      - name: trainer
        image: gcr.io/project/agent-trainer:gpu
        resources:
          limits:
            nvidia.com/gpu: 1  # Request 1 GPU
        command: ["python", "train.py"]
        volumeMounts:
        - name: model-output
          mountPath: /models
      volumes:
      - name: model-output
        persistentVolumeClaim:
          claimName: model-storage
      restartPolicy: OnFailure
```

**Apply**:
```bash
kubectl apply -f training-job.yaml
kubectl logs -f job/agent-training
```

---

### 7. Persistent Storage

**pvc.yaml**:
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: model-storage
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
  storageClassName: standard
```

**Use in deployment**:
```yaml
spec:
  containers:
  - name: agent
    volumeMounts:
    - name: model-cache
      mountPath: /models
  volumes:
  - name: model-cache
    persistentVolumeClaim:
      claimName: model-storage
```

---

### 8. Ingress (External Access)

**ingress.yaml**:
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ai-agent-ingress
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  tls:
  - hosts:
    - agent.example.com
    secretName: agent-tls
  rules:
  - host: agent.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: ai-agent-service
            port:
              number: 80
```

---

## Production Patterns

### Rolling Update (Zero Downtime)

```bash
# Update image
kubectl set image deployment/ai-agent agent=gcr.io/project/agent:v2.0.0

# Watch rollout
kubectl rollout status deployment/ai-agent

# Rollback if needed
kubectl rollout undo deployment/ai-agent
```

### Blue-Green Deployment

```yaml
# Blue deployment (v1)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-agent-blue
spec:
  replicas: 3
  template:
    spec:
      containers:
      - image: agent:v1.0.0

---
# Green deployment (v2)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-agent-green
spec:
  replicas: 3
  template:
    spec:
      containers:
      - image: agent:v2.0.0

---
# Switch traffic by updating service selector
apiVersion: v1
kind: Service
metadata:
  name: ai-agent-service
spec:
  selector:
    app: ai-agent
    version: green  # Change from blue to green
```

### Canary Deployment

```yaml
# Primary deployment (90% traffic)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-agent-stable
spec:
  replicas: 9
  template:
    metadata:
      labels:
        version: stable

---
# Canary deployment (10% traffic)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-agent-canary
spec:
  replicas: 1
  template:
    metadata:
      labels:
        version: canary
```

---

## Monitoring

### Prometheus + Grafana

```yaml
# ServiceMonitor for Prometheus
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: ai-agent-metrics
spec:
  selector:
    matchLabels:
      app: ai-agent
  endpoints:
  - port: metrics
    interval: 30s
```

**Expose metrics from agent**:
```python
from prometheus_client import Counter, Histogram, start_http_server

# Metrics
requests_total = Counter('agent_requests_total', 'Total requests')
latency = Histogram('agent_latency_seconds', 'Request latency')

# Start metrics server
start_http_server(9090)
```

---

## Cost Optimization

### 1. Resource Requests/Limits
```yaml
resources:
  requests:
    memory: "256Mi"  # Minimum needed
    cpu: "250m"
  limits:
    memory: "512Mi"  # Maximum allowed
    cpu: "500m"
```

### 2. Spot/Preemptible Nodes
```yaml
# Node affinity for spot instances
affinity:
  nodeAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
    - weight: 100
      preference:
        matchExpressions:
        - key: cloud.google.com/gke-preemptible
          operator: In
          values:
          - "true"
```

### 3. Pod Disruption Budget
```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: ai-agent-pdb
spec:
  minAvailable: 2  # Keep at least 2 pods running
  selector:
    matchLabels:
      app: ai-agent
```

---

## Managed Kubernetes Services

| Provider | Service | Best For |
|----------|---------|----------|
| **AWS** | EKS | AWS-native integrations |
| **GCP** | GKE | Autopilot (managed) |
| **Azure** | AKS | Azure-native integrations |
| **DigitalOcean** | DOKS | Simple, cheap |

**Setup**:
```bash
# AWS EKS
eksctl create cluster --name agent-cluster --region us-east-1

# GCP GKE
gcloud container clusters create agent-cluster --zone us-central1-a

# Azure AKS
az aks create --resource-group rg --name agent-cluster
```

---

## Related

- **Docker**: [`../docker/README.md`](../docker/README.md) - Container basics
- **CI/CD**: [`../ci-cd/README.md`](../ci-cd/README.md) - Automated deployments
- **MLflow**: [`../mlflow/README.md`](../mlflow/README.md) - Model tracking

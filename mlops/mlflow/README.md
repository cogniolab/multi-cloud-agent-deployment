# MLflow for AI Agent Experiment Tracking

Track, version, and manage AI agent experiments and deployments.

## Why MLflow for AI Agents?

✅ **Experiment tracking** - Compare agent configurations
✅ **Model versioning** - Track agent iterations
✅ **Metrics logging** - Confidence, latency, CSAT
✅ **Artifact storage** - Save prompts, configs, outputs
✅ **Model registry** - Production model management

---

## Core Concepts

### Experiment
Collection of related runs (e.g., "Agent RCA Optimization")

### Run
Single execution with parameters, metrics, artifacts

### Model
Registered model with versions and stages (Staging, Production)

### Artifact
Files associated with a run (prompts, configs, logs)

---

## Installation

```bash
pip install mlflow boto3  # For AWS S3 artifact storage
```

---

## Basic Usage

### 1. Track Agent Performance

**track_agent.py**:
```python
import mlflow

# Start a run
with mlflow.start_run(run_name="agent-v1-test"):
    # Log parameters
    mlflow.log_param("model", "claude-3-5-sonnet-20241022")
    mlflow.log_param("temperature", 0.7)
    mlflow.log_param("max_tokens", 1024)

    # Simulate agent execution
    confidence = 0.92
    latency_ms = 450
    csat = 4.5

    # Log metrics
    mlflow.log_metric("confidence", confidence)
    mlflow.log_metric("latency_ms", latency_ms)
    mlflow.log_metric("csat", csat)

    # Log artifacts (prompt, response, etc.)
    with open("prompt.txt", "w") as f:
        f.write("System prompt goes here...")
    mlflow.log_artifact("prompt.txt")

    # Tag run
    mlflow.set_tag("environment", "staging")
    mlflow.set_tag("use_case", "itsm")
```

**Run and view**:
```bash
python track_agent.py
mlflow ui
# Navigate to http://localhost:5000
```

---

### 2. Compare Experiments

**compare_agents.py**:
```python
import mlflow
import pandas as pd

# Search runs
experiments = mlflow.search_experiments()
runs = mlflow.search_runs(
    experiment_ids=[exp.experiment_id for exp in experiments],
    filter_string="metrics.confidence > 0.9"
)

# Compare
print(runs[['run_id', 'params.model', 'metrics.confidence', 'metrics.latency_ms']])

# Best run by confidence
best_run = runs.loc[runs['metrics.confidence'].idxmax()]
print(f"\nBest run: {best_run['run_id']}")
print(f"Confidence: {best_run['metrics.confidence']}")
print(f"Model: {best_run['params.model']}")
```

---

### 3. Log Complex Metrics Over Time

**log_metrics_over_time.py**:
```python
import mlflow
import time

with mlflow.start_run():
    # Simulate processing 100 cases
    for i in range(100):
        confidence = 0.8 + (i * 0.002)  # Gradual improvement
        mlflow.log_metric("confidence", confidence, step=i)

        latency = 500 - (i * 2)  # Gradual optimization
        mlflow.log_metric("latency_ms", latency, step=i)

        time.sleep(0.1)
```

**Result**: Line charts showing metrics over time in MLflow UI.

---

### 4. Register Model

**register_model.py**:
```python
import mlflow

# Log model
with mlflow.start_run():
    # ... train or configure agent ...

    # Register model
    model_uri = f"runs:/{mlflow.active_run().info.run_id}/model"
    mlflow.register_model(model_uri, "AgentRCA")

# Transition to production
client = mlflow.tracking.MlflowClient()
client.transition_model_version_stage(
    name="AgentRCA",
    version=1,
    stage="Production"
)
```

---

### 5. Load Production Model

**load_model.py**:
```python
import mlflow

# Load latest production model
model = mlflow.pyfunc.load_model("models:/AgentRCA/Production")

# Use model
result = model.predict({"query": "User can't access VPN"})
print(result)
```

---

## Production Setup

### 1. Remote Tracking Server (AWS)

**Deploy MLflow on EC2**:
```bash
# Install MLflow on EC2 instance
pip install mlflow boto3 psycopg2-binary

# Start server with S3 artifact storage and RDS backend
mlflow server \
  --backend-store-uri postgresql://user:pass@rds-endpoint:5432/mlflow \
  --default-artifact-root s3://my-mlflow-bucket/artifacts \
  --host 0.0.0.0 \
  --port 5000
```

**Configure client**:
```python
import mlflow

# Point to remote server
mlflow.set_tracking_uri("http://mlflow-server:5000")

# Use as before
with mlflow.start_run():
    mlflow.log_metric("confidence", 0.92)
```

---

### 2. Kubernetes Deployment

**mlflow-deployment.yaml**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mlflow
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: mlflow
        image: ghcr.io/mlflow/mlflow:v2.7.1
        ports:
        - containerPort: 5000
        env:
        - name: MLFLOW_BACKEND_STORE_URI
          value: "postgresql://user:pass@postgres:5432/mlflow"
        - name: MLFLOW_DEFAULT_ARTIFACT_ROOT
          value: "s3://mlflow-artifacts"
        - name: AWS_ACCESS_KEY_ID
          valueFrom:
            secretKeyRef:
              name: aws-credentials
              key: access-key-id
        - name: AWS_SECRET_ACCESS_KEY
          valueFrom:
            secretKeyRef:
              name: aws-credentials
              key: secret-access-key
        command:
          - mlflow
          - server
          - --backend-store-uri
          - $(MLFLOW_BACKEND_STORE_URI)
          - --default-artifact-root
          - $(MLFLOW_DEFAULT_ARTIFACT_ROOT)
          - --host
          - 0.0.0.0
---
apiVersion: v1
kind: Service
metadata:
  name: mlflow
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 5000
  selector:
    app: mlflow
```

---

### 3. Docker Compose (Local Development)

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_USER: mlflow
      POSTGRES_PASSWORD: mlflow
      POSTGRES_DB: mlflow
    volumes:
      - postgres_data:/var/lib/postgresql/data

  mlflow:
    image: ghcr.io/mlflow/mlflow:v2.7.1
    ports:
      - "5000:5000"
    environment:
      MLFLOW_BACKEND_STORE_URI: postgresql://mlflow:mlflow@postgres:5432/mlflow
      MLFLOW_DEFAULT_ARTIFACT_ROOT: /mlflow/artifacts
    volumes:
      - ./artifacts:/mlflow/artifacts
    command: >
      mlflow server
      --backend-store-uri postgresql://mlflow:mlflow@postgres:5432/mlflow
      --default-artifact-root /mlflow/artifacts
      --host 0.0.0.0
    depends_on:
      - postgres

volumes:
  postgres_data:
```

**Run**:
```bash
docker-compose up -d
# Access at http://localhost:5000
```

---

## Agent-Specific Tracking

### Multi-Perspective Metrics

**track_multi_perspective.py**:
```python
import mlflow

with mlflow.start_run():
    # Log agent configuration
    mlflow.log_param("agent_type", "RCA")
    mlflow.log_param("model", "claude-3-5-sonnet")

    # Log multi-perspective metrics (like cognio-rlaf)
    mlflow.log_metric("accuracy_score", 0.95)
    mlflow.log_metric("reasoning_score", 0.88)
    mlflow.log_metric("policy_compliance_score", 0.92)
    mlflow.log_metric("business_impact_score", 0.85)

    # Composite score
    composite = (0.95 + 0.88 + 0.92 + 0.85) / 4
    mlflow.log_metric("composite_score", composite)

    # Log business metrics
    mlflow.log_metric("csat", 4.5)
    mlflow.log_metric("auto_resolution_rate", 0.85)
    mlflow.log_metric("cost_per_case", 0.42)
```

---

### A/B Testing

**ab_test_agents.py**:
```python
import mlflow
import random

# Simulate A/B test: old vs new agent
for i in range(100):
    variant = random.choice(["control", "treatment"])

    with mlflow.start_run():
        mlflow.log_param("variant", variant)

        if variant == "control":
            # Old agent (claude-3-haiku)
            mlflow.log_param("model", "claude-3-haiku")
            confidence = random.uniform(0.75, 0.85)
            latency = random.uniform(300, 500)
        else:
            # New agent (claude-3-5-sonnet)
            mlflow.log_param("model", "claude-3-5-sonnet")
            confidence = random.uniform(0.85, 0.95)
            latency = random.uniform(400, 600)

        mlflow.log_metric("confidence", confidence)
        mlflow.log_metric("latency_ms", latency)

# Compare results
runs = mlflow.search_runs()
control = runs[runs['params.variant'] == 'control']['metrics.confidence'].mean()
treatment = runs[runs['params.variant'] == 'treatment']['metrics.confidence'].mean()

print(f"Control avg confidence: {control:.3f}")
print(f"Treatment avg confidence: {treatment:.3f}")
print(f"Improvement: {((treatment - control) / control * 100):.1f}%")
```

---

### Prompt Versioning

**version_prompts.py**:
```python
import mlflow

prompts = {
    "v1": "You are a helpful IT support agent.",
    "v2": "You are an expert IT support agent. Analyze the issue carefully and provide step-by-step solutions.",
    "v3": "You are an expert IT support agent with deep knowledge of enterprise systems. For each issue: 1) Diagnose root cause 2) Provide solution 3) Explain reasoning."
}

for version, prompt in prompts.items():
    with mlflow.start_run(run_name=f"prompt-{version}"):
        # Save prompt
        with open("prompt.txt", "w") as f:
            f.write(prompt)
        mlflow.log_artifact("prompt.txt")

        # Log metadata
        mlflow.log_param("prompt_version", version)
        mlflow.log_param("prompt_length", len(prompt))

        # Simulate performance
        confidence = 0.80 + (int(version[1:]) * 0.05)
        mlflow.log_metric("confidence", confidence)
```

---

## Integration with CI/CD

**GitHub Actions + MLflow**:
```yaml
name: Train and Track

on: [push]

jobs:
  train:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: pip install mlflow boto3

      - name: Train agent
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        run: python train_agent.py

      - name: Register model if improved
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
        run: python register_if_improved.py
```

---

## Best Practices

### 1. Consistent Naming
```python
# Use hierarchical experiment names
mlflow.set_experiment("AgentRCA/ITSM/Production")
mlflow.set_experiment("AgentRCA/CSM/Development")
```

### 2. Rich Tags
```python
with mlflow.start_run():
    mlflow.set_tag("team", "ai-platform")
    mlflow.set_tag("environment", "production")
    mlflow.set_tag("git_commit", os.getenv("GITHUB_SHA"))
    mlflow.set_tag("deployed_by", os.getenv("USER"))
```

### 3. Parameterize Everything
```python
# Log all configuration
config = {
    "model": "claude-3-5-sonnet",
    "temperature": 0.7,
    "max_tokens": 1024,
    "timeout_seconds": 30
}

for key, value in config.items():
    mlflow.log_param(key, value)
```

### 4. Log Failures Too
```python
try:
    with mlflow.start_run():
        result = run_agent(query)
        mlflow.log_metric("success", 1)
except Exception as e:
    mlflow.log_metric("success", 0)
    mlflow.log_param("error", str(e))
```

---

## Cost Optimization

### 1. Use S3 for Artifacts (Not Local)
```python
# Cheap storage, scales infinitely
mlflow.set_tracking_uri("http://mlflow-server:5000")
# Artifacts automatically stored in S3
```

### 2. Prune Old Runs
```python
from mlflow.tracking import MlflowClient
import datetime

client = MlflowClient()
experiments = client.search_experiments()

for exp in experiments:
    runs = client.search_runs(exp.experiment_id)
    for run in runs:
        # Delete runs older than 90 days
        if (datetime.datetime.now() - run.info.start_time).days > 90:
            client.delete_run(run.info.run_id)
```

---

## Related

- **Docker**: [`../docker/README.md`](../docker/README.md) - Containerize MLflow
- **Kubernetes**: [`../kubernetes/README.md`](../kubernetes/README.md) - Deploy MLflow
- **CI/CD**: [`../ci-cd/README.md`](../ci-cd/README.md) - Automate tracking

# Docker for AI Agent Deployment

Containerization best practices for deploying AI agents.

## Why Docker for AI Agents?

✅ **Consistency** - Same environment in dev, staging, prod
✅ **Isolation** - Dependencies don't conflict
✅ **Portability** - Deploy anywhere (AWS, GCP, Azure, on-prem)
✅ **Scalability** - Easy horizontal scaling with orchestrators

---

## Examples

### 1. Basic Agent Container

**Dockerfile.agent**:
```dockerfile
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy agent code
COPY . .

# Expose port
EXPOSE 8080

# Run agent
CMD ["python", "agent.py"]
```

**requirements.txt**:
```
anthropic==0.18.0
fastapi==0.104.1
uvicorn==0.24.0
```

**Build and run**:
```bash
docker build -f Dockerfile.agent -t ai-agent:latest .
docker run -p 8080:8080 -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY ai-agent:latest
```

---

### 2. Lambda Container (AWS)

**Dockerfile.lambda**:
```dockerfile
FROM public.ecr.aws/lambda/python:3.10

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy function code
COPY lambda_function.py ${LAMBDA_TASK_ROOT}

# Set handler
CMD ["lambda_function.handler"]
```

**Deploy to AWS**:
```bash
# Build
docker build -f Dockerfile.lambda -t agent-lambda:latest .

# Tag for ECR
docker tag agent-lambda:latest 123456789012.dkr.ecr.us-east-1.amazonaws.com/agent-lambda:latest

# Push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 123456789012.dkr.ecr.us-east-1.amazonaws.com
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/agent-lambda:latest

# Update Lambda function
aws lambda update-function-code \
  --function-name agent-function \
  --image-uri 123456789012.dkr.ecr.us-east-1.amazonaws.com/agent-lambda:latest
```

---

### 3. Cloud Run Container (GCP)

**Dockerfile.cloudrun**:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Cloud Run expects PORT env variable
CMD exec uvicorn agent:app --host 0.0.0.0 --port ${PORT:-8080}
```

**Deploy to GCP**:
```bash
# Build with Cloud Build
gcloud builds submit --tag gcr.io/PROJECT_ID/agent

# Deploy to Cloud Run
gcloud run deploy agent \
  --image gcr.io/PROJECT_ID/agent \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY
```

---

### 4. Multi-Stage Build (Production)

**Dockerfile.production**:
```dockerfile
# Stage 1: Build dependencies
FROM python:3.10 as builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Runtime
FROM python:3.10-slim

# Copy only necessary files from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

WORKDIR /app

# Copy application code
COPY . .

# Non-root user for security
RUN useradd -m -u 1000 agent && chown -R agent:agent /app
USER agent

EXPOSE 8080

CMD ["python", "agent.py"]
```

**Benefits**:
- ✅ Smaller image size (no build tools in final image)
- ✅ Faster deployment (less to transfer)
- ✅ More secure (non-root user)

---

### 5. GPU-Enabled Container (Training)

**Dockerfile.gpu**:
```dockerfile
FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04

# Install Python
RUN apt-get update && apt-get install -y python3.10 python3-pip

WORKDIR /app

# Install PyTorch with CUDA support
COPY requirements-gpu.txt .
RUN pip install --no-cache-dir -r requirements-gpu.txt

COPY . .

CMD ["python3", "train_agent.py"]
```

**requirements-gpu.txt**:
```
torch==2.0.0+cu118
transformers==4.30.0
accelerate==0.20.0
```

**Run with GPU**:
```bash
docker build -f Dockerfile.gpu -t agent-trainer:gpu .
docker run --gpus all agent-trainer:gpu
```

---

## Docker Compose (Local Development)

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  agent:
    build:
      context: .
      dockerfile: Dockerfile.agent
    ports:
      - "8080:8080"
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - REDIS_URL=redis://redis:6379
    depends_on:
      - redis
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  mlflow:
    image: ghcr.io/mlflow/mlflow:v2.7.1
    ports:
      - "5000:5000"
    command: mlflow server --host 0.0.0.0 --backend-store-uri sqlite:///mlflow.db
    volumes:
      - mlflow_data:/mlflow

volumes:
  redis_data:
  mlflow_data:
```

**Run stack**:
```bash
docker-compose up -d

# View logs
docker-compose logs -f agent

# Stop
docker-compose down
```

---

## Best Practices

### 1. Layer Caching
```dockerfile
# ❌ Bad: Cache invalidated every time code changes
COPY . .
RUN pip install -r requirements.txt

# ✅ Good: Dependencies cached separately
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
```

### 2. Small Image Size
```dockerfile
# Use slim/alpine base images
FROM python:3.10-slim  # 125 MB
# vs
FROM python:3.10       # 1.01 GB

# Clean up after apt-get
RUN apt-get update && apt-get install -y package \
    && rm -rf /var/lib/apt/lists/*

# Use .dockerignore
# .dockerignore:
__pycache__
*.pyc
.git
.env
```

### 3. Security
```dockerfile
# Non-root user
RUN useradd -m -u 1000 appuser
USER appuser

# Scan for vulnerabilities
# docker scan agent:latest

# Use specific versions (not :latest)
FROM python:3.10-slim  # ✅ Good
FROM python:latest     # ❌ Bad
```

### 4. Health Checks
```dockerfile
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1
```

---

## Comparison: VMs vs Containers

| Feature | VMs | Containers |
|---------|-----|------------|
| **Size** | GBs | MBs |
| **Startup** | Minutes | Seconds |
| **Isolation** | Complete | Process-level |
| **Overhead** | High | Low |
| **Portability** | Low | High |

**For AI Agents**: Containers are usually better due to faster deployment and lower cost.

---

## Related

- **Kubernetes**: [`../kubernetes/README.md`](../kubernetes/README.md) - Orchestrate containers
- **CI/CD**: [`../ci-cd/README.md`](../ci-cd/README.md) - Automate builds
- **MLflow**: [`../mlflow/README.md`](../mlflow/README.md) - Track experiments

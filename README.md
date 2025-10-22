# Multi-Cloud Agent Deployment

**Framework examples** for deploying AI agents on AWS, GCP, and Azure with full MLOps best practices.

## Overview

This repository demonstrates **production deployment patterns** for agentic AI across multiple cloud platforms:

-  **AWS** - Bedrock, Lambda, DynamoDB
- ☁️ **GCP** - Vertex AI, Cloud Run, Firestore
- 🔷 **Azure** - OpenAI, Functions, Cosmos DB
- 🛠️ **MLOps** - Docker, Kubernetes, CI/CD, MLflow

Each cloud deployment is **architecturally equivalent** but uses cloud-specific services.

---

## Repository Structure

```
multi-cloud-agent-deployment/
├── aws/
│   ├── bedrock-agent/          # AWS Bedrock + Lambda agent
│   ├── docker/                 # Containerized Lambda deployment
│   ├── terraform/              # Infrastructure as Code
│   └── README.md
├── gcp/
│   ├── vertex-ai-agent/        # GCP Vertex AI + Cloud Run agent
│   ├── docker/                 # Cloud Run container
│   ├── terraform/              # Infrastructure as Code
│   └── README.md
├── azure/
│   ├── openai-agent/           # Azure OpenAI + Functions agent
│   ├── docker/                 # Functions container
│   ├── bicep/                  # Infrastructure as Code
│   └── README.md
└── mlops/
    ├── docker/                 # Docker best practices
    ├── kubernetes/             # K8s deployment manifests
    ├── ci-cd/                  # GitHub Actions, Azure DevOps, Cloud Build
    └── mlflow/                 # Experiment tracking examples
```

---

## Quick Start

### Prerequisites

```bash
# Install cloud CLIs
# AWS
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o "AWSCLIV2.pkg"
sudo installer -pkg AWSCLIV2.pkg -target /

# GCP
curl https://sdk.cloud.google.com | bash

# Azure
brew install azure-cli

# Terraform (for IaC)
brew install terraform

# Docker
# Install from https://www.docker.com/products/docker-desktop
```

### Cloud Authentication

```bash
# AWS
aws configure

# GCP
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Azure
az login
```

---

## Cloud Comparison

| Feature | AWS | GCP | Azure |
|---------|-----|-----|-------|
| **LLM Service** | Bedrock (Claude, Titan) | Vertex AI (PaLM, Claude) | OpenAI (GPT-4, Claude) |
| **Serverless Compute** | Lambda | Cloud Run | Functions |
| **NoSQL Database** | DynamoDB | Firestore | Cosmos DB |
| **Vector Search** | OpenSearch | Vertex AI Vector Search | Cognitive Search |
| **IaC Tool** | Terraform, CloudFormation | Terraform, Deployment Manager | Terraform, Bicep |
| **Observability** | CloudWatch | Cloud Monitoring | Application Insights |
| **Cost (Estimate)** | ~$50-100/month | ~$60-120/month | ~$70-130/month |

---

## Deployment Guides

### 🟧 AWS Deployment

**Services Used**: Bedrock, Lambda, DynamoDB, API Gateway

```bash
cd aws/terraform
terraform init
terraform plan
terraform apply

# Get API endpoint
terraform output api_gateway_url
```

**Architecture**:
```
User → API Gateway → Lambda (Agent) → Bedrock (Claude)
                                    ↓
                              DynamoDB (Vector Store)
```

**See**: [`aws/README.md`](./aws/README.md)

---

### ☁️ GCP Deployment

**Services Used**: Vertex AI, Cloud Run, Firestore

```bash
cd gcp/terraform
terraform init
terraform plan
terraform apply

# Get service URL
terraform output cloud_run_url
```

**Architecture**:
```
User → Cloud Run (Agent) → Vertex AI (PaLM/Claude)
                         ↓
                   Firestore (Vector Store)
```

**See**: [`gcp/README.md`](./gcp/README.md)

---

### 🔷 Azure Deployment

**Services Used**: Azure OpenAI, Functions, Cosmos DB

```bash
cd azure/bicep
az deployment group create \
  --resource-group rg-agent-deployment \
  --template-file main.bicep

# Get function URL
az functionapp show --name agent-function --resource-group rg-agent-deployment --query defaultHostName
```

**Architecture**:
```
User → Azure Functions (Agent) → Azure OpenAI (GPT-4)
                               ↓
                         Cosmos DB (Vector Store)
```

**See**: [`azure/README.md`](./azure/README.md)

---

## MLOps Practices

### 🐳 Docker Containerization

**See**: [`mlops/docker/README.md`](./mlops/docker/README.md)

```dockerfile
# Example: Containerized agent
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "agent.py"]
```

**Build and run**:
```bash
docker build -t agent:latest .
docker run -p 8080:8080 agent:latest
```

---

### ☸️ Kubernetes Deployment

**See**: [`mlops/kubernetes/README.md`](./mlops/kubernetes/README.md)

```yaml
# Example: K8s deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-deployment
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: agent
        image: agent:latest
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
```

**Deploy**:
```bash
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

---

### 🔄 CI/CD Pipelines

**See**: [`mlops/ci-cd/README.md`](./mlops/ci-cd/README.md)

**GitHub Actions** (AWS):
```yaml
# .github/workflows/deploy-aws.yml
name: Deploy to AWS
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Configure AWS
        uses: aws-actions/configure-aws-credentials@v2
      - name: Deploy with Terraform
        run: |
          cd aws/terraform
          terraform init
          terraform apply -auto-approve
```

---

### 📊 MLflow Experiment Tracking

**See**: [`mlops/mlflow/README.md`](./mlops/mlflow/README.md)

```python
import mlflow

# Track agent performance
mlflow.start_run()
mlflow.log_param("model", "claude-3-5-sonnet")
mlflow.log_metric("confidence", 0.92)
mlflow.log_metric("latency_ms", 450)
mlflow.end_run()
```

**View experiments**:
```bash
mlflow ui
# Navigate to http://localhost:5000
```

---

## 💰 Cost Calculator

**New!** Interactive cost calculator to compare AWS, GCP, and Azure pricing for your specific workload.

### Quick Cost Comparison

| Scenario | AWS | GCP | Azure | Winner |
|----------|-----|-----|-------|--------|
| **Startup** (1K req/month) | $5 | $4 | $13 | 🏆 GCP |
| **Growing** (10K req/month) | $137 | $142 | $346 | 🏆 AWS |
| **Enterprise** (100K req/month) | $1,367 | $1,428 | $3,440 | 🏆 AWS |

*Optimized pricing with model routing, caching, and enterprise discounts*

### Use the Calculator

```bash
# Interactive mode
cd cost-calculator
python calculator.py

# Quick scenario
python calculator.py --scenario itsm

# Custom values
python calculator.py --requests 5000 --input-tokens 150 --output-tokens 400
```

**Features:**
- ✅ Real pricing data from AWS, GCP, Azure
- ✅ Predefined scenarios (ITSM, Customer Service, Sales, Code Gen)
- ✅ Cost breakdown by component (LLM, compute, storage, networking)
- ✅ Optimization recommendations
- ✅ ROI calculator vs manual processes
- ✅ Export to CSV for presentations

**See full documentation**: [cost-calculator/README.md](./cost-calculator/README.md)

---

## Cost Optimization

### General Strategies
- 🎯 **Model routing**: Use Haiku for simple tasks, Sonnet for complex (60% savings)
- 💾 **Caching**: Cache common responses (30-50% reduction)
- 📊 **Monitoring**: Track cost per request, optimize expensive queries
- 🤝 **Enterprise agreements**: Negotiate 25-40% discounts at scale

### Cloud-Specific Tips

**AWS**: Reserved Lambda capacity (-40%), DynamoDB on-demand
**GCP**: Scale-to-zero with Cloud Run, sustained-use discounts (auto 30% off)
**Azure**: Consumption plan, Cosmos DB serverless, reserved instances (-72%)

---

## Production Considerations

### Security
- ✅ Use IAM roles (AWS), service accounts (GCP), managed identities (Azure)
- ✅ Encrypt data at rest and in transit
- ✅ Implement rate limiting and API key rotation
- ✅ Use secrets management (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault)

### Observability
- ✅ Enable logging (CloudWatch, Cloud Logging, Application Insights)
- ✅ Set up alerts for errors and latency
- ✅ Track token usage and costs
- ✅ Monitor uptime and SLAs

### Scalability
- ✅ Design for auto-scaling (Lambda, Cloud Run, Functions)
- ✅ Use managed databases (DynamoDB, Firestore, Cosmos DB)
- ✅ Implement caching (Redis, Memcached)
- ✅ Load test before production

---

## Use Cases

### IT Support Agent (AWS Example)
- **Frontend**: Web app → API Gateway
- **Agent**: Lambda function with Bedrock Claude
- **Knowledge Base**: DynamoDB with vector embeddings
- **Metrics**: CloudWatch dashboard

**Cost**: ~$50/month for 5K tickets/month

### Customer Service Agent (GCP Example)
- **Frontend**: Mobile app → Cloud Run
- **Agent**: Cloud Run container with Vertex AI PaLM
- **Knowledge Base**: Firestore with vector search
- **Metrics**: Cloud Monitoring

**Cost**: ~$70/month for 5K conversations/month

### Sales Assistant (Azure Example)
- **Frontend**: Teams bot → Azure Functions
- **Agent**: Functions with Azure OpenAI GPT-4
- **CRM Integration**: Cosmos DB + Dynamics 365
- **Metrics**: Application Insights

**Cost**: ~$90/month for 5K interactions/month

---

## Related Projects

- **[agentic-ai-frameworks](https://github.com/cogniolab/agentic-ai-frameworks)** - LangChain, Hugging Face, PyTorch, TensorFlow examples
- **[cognio-rlaf](https://github.com/cogniolab/cognio-rlaf)** - RL framework for agent training
- **[hybrid-agent-framework](https://github.com/cogniolab/hybrid-agent-framework)** - OpenAI + Claude orchestration
- **[agent-monitor](https://github.com/cogniolab/agent-monitor)** - Production observability

---

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add deployment examples or MLOps patterns
4. Test on real cloud environments
5. Submit a pull request

---

## License

MIT License - free to use in your own projects.

---

## Support

Open an issue on GitHub for questions or issues.

**Built with ❤️ for the AI engineering community**

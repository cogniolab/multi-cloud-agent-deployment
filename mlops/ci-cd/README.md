# CI/CD for AI Agent Deployment

Automated pipelines for building, testing, and deploying AI agents.

## Why CI/CD for AI Agents?

✅ **Automation** - Deploy with `git push`
✅ **Testing** - Catch bugs before production
✅ **Consistency** - Same process every time
✅ **Rollback** - Easy revert to previous version
✅ **Audit trail** - Track all changes

---

## Pipeline Stages

```
1. Trigger → 2. Build → 3. Test → 4. Deploy → 5. Monitor
```

**1. Trigger**: Code push, PR, schedule
**2. Build**: Docker image, compile, package
**3. Test**: Unit tests, integration tests, smoke tests
**4. Deploy**: Dev → Staging → Production
**5. Monitor**: Health checks, alerts

---

## GitHub Actions

### AWS Deployment

**.github/workflows/deploy-aws.yml**:
```yaml
name: Deploy to AWS

on:
  push:
    branches: [main]
  workflow_dispatch:

env:
  AWS_REGION: us-east-1
  ECR_REPOSITORY: ai-agent
  LAMBDA_FUNCTION: agent-function

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov

      - name: Run tests
        run: pytest --cov=. --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  build-and-deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Login to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v1

      - name: Build, tag, and push image to Amazon ECR
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest

      - name: Deploy to Lambda
        env:
          IMAGE_URI: ${{ steps.login-ecr.outputs.registry }}/${{ env.ECR_REPOSITORY }}:${{ github.sha }}
        run: |
          aws lambda update-function-code \
            --function-name ${{ env.LAMBDA_FUNCTION }} \
            --image-uri $IMAGE_URI

      - name: Wait for Lambda update
        run: |
          aws lambda wait function-updated \
            --function-name ${{ env.LAMBDA_FUNCTION }}

      - name: Smoke test
        run: |
          FUNCTION_URL=$(aws lambda get-function-url-config --function-name ${{ env.LAMBDA_FUNCTION }} --query 'FunctionUrl' --output text)
          curl -f $FUNCTION_URL/health || exit 1
```

---

### GCP Deployment

**.github/workflows/deploy-gcp.yml**:
```yaml
name: Deploy to GCP

on:
  push:
    branches: [main]

env:
  GCP_PROJECT: my-project
  GCP_REGION: us-central1
  SERVICE_NAME: ai-agent

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v1
        with:
          credentials_json: ${{ secrets.GCP_SERVICE_ACCOUNT_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v1

      - name: Configure Docker for GCR
        run: gcloud auth configure-docker

      - name: Build and push image
        run: |
          IMAGE=gcr.io/${{ env.GCP_PROJECT }}/${{ env.SERVICE_NAME }}:${{ github.sha }}
          docker build -t $IMAGE .
          docker push $IMAGE
          docker tag $IMAGE gcr.io/${{ env.GCP_PROJECT }}/${{ env.SERVICE_NAME }}:latest
          docker push gcr.io/${{ env.GCP_PROJECT }}/${{ env.SERVICE_NAME }}:latest

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy ${{ env.SERVICE_NAME }} \
            --image gcr.io/${{ env.GCP_PROJECT }}/${{ env.SERVICE_NAME }}:${{ github.sha }} \
            --platform managed \
            --region ${{ env.GCP_REGION }} \
            --allow-unauthenticated \
            --set-env-vars ANTHROPIC_API_KEY=${{ secrets.ANTHROPIC_API_KEY }}

      - name: Smoke test
        run: |
          SERVICE_URL=$(gcloud run services describe ${{ env.SERVICE_NAME }} --platform managed --region ${{ env.GCP_REGION }} --format 'value(status.url)')
          curl -f $SERVICE_URL/health || exit 1
```

---

### Azure Deployment

**.github/workflows/deploy-azure.yml**:
```yaml
name: Deploy to Azure

on:
  push:
    branches: [main]

env:
  AZURE_FUNCTIONAPP_NAME: agent-function
  AZURE_FUNCTIONAPP_PACKAGE_PATH: '.'

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt

      - name: Azure Login
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}

      - name: Deploy to Azure Functions
        uses: Azure/functions-action@v1
        with:
          app-name: ${{ env.AZURE_FUNCTIONAPP_NAME }}
          package: ${{ env.AZURE_FUNCTIONAPP_PACKAGE_PATH }}
          publish-profile: ${{ secrets.AZURE_FUNCTIONAPP_PUBLISH_PROFILE }}

      - name: Smoke test
        run: |
          FUNCTION_URL=https://${{ env.AZURE_FUNCTIONAPP_NAME }}.azurewebsites.net
          curl -f $FUNCTION_URL/api/health || exit 1
```

---

## Azure DevOps

**azure-pipelines.yml**:
```yaml
trigger:
  branches:
    include:
    - main

pool:
  vmImage: 'ubuntu-latest'

variables:
  dockerRegistryServiceConnection: 'MyACR'
  imageRepository: 'ai-agent'
  containerRegistry: 'myregistry.azurecr.io'
  dockerfilePath: '$(Build.SourcesDirectory)/Dockerfile'
  tag: '$(Build.BuildId)'

stages:
- stage: Build
  jobs:
  - job: BuildJob
    steps:
    - task: Docker@2
      displayName: Build and push image
      inputs:
        command: buildAndPush
        repository: $(imageRepository)
        dockerfile: $(dockerfilePath)
        containerRegistry: $(dockerRegistryServiceConnection)
        tags: |
          $(tag)
          latest

- stage: Test
  jobs:
  - job: TestJob
    steps:
    - task: UsePythonVersion@0
      inputs:
        versionSpec: '3.10'

    - script: |
        pip install -r requirements.txt
        pip install pytest
        pytest
      displayName: 'Run tests'

- stage: Deploy
  dependsOn: [Build, Test]
  jobs:
  - deployment: DeployJob
    environment: 'production'
    strategy:
      runOnce:
        deploy:
          steps:
          - task: AzureFunctionApp@1
            inputs:
              azureSubscription: 'MyAzureSubscription'
              appType: 'functionAppLinux'
              appName: 'agent-function'
              package: '$(Pipeline.Workspace)/drop'
```

---

## Google Cloud Build

**cloudbuild.yaml**:
```yaml
steps:
  # Build the container image
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/ai-agent:$SHORT_SHA', '.']

  # Push the image to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/ai-agent:$SHORT_SHA']

  # Run tests
  - name: 'gcr.io/$PROJECT_ID/ai-agent:$SHORT_SHA'
    entrypoint: 'pytest'
    args: ['--cov=.']

  # Deploy to Cloud Run
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'ai-agent'
      - '--image=gcr.io/$PROJECT_ID/ai-agent:$SHORT_SHA'
      - '--region=us-central1'
      - '--platform=managed'
      - '--allow-unauthenticated'

images:
  - 'gcr.io/$PROJECT_ID/ai-agent:$SHORT_SHA'
  - 'gcr.io/$PROJECT_ID/ai-agent:latest'

options:
  machineType: 'N1_HIGHCPU_8'
```

**Trigger**:
```bash
gcloud builds submit --config cloudbuild.yaml
```

---

## Testing Strategies

### 1. Unit Tests

**test_agent.py**:
```python
import pytest
from agent import AgentHandler

def test_agent_response():
    handler = AgentHandler()
    response = handler.process_query("Test query")
    assert response is not None
    assert len(response) > 0

def test_agent_confidence():
    handler = AgentHandler()
    result = handler.analyze("Test case")
    assert result['confidence'] >= 0.0
    assert result['confidence'] <= 1.0
```

### 2. Integration Tests

**test_integration.py**:
```python
import pytest
import requests

@pytest.mark.integration
def test_api_health():
    response = requests.get("http://localhost:8080/health")
    assert response.status_code == 200
    assert response.json()['status'] == 'healthy'

@pytest.mark.integration
def test_agent_endpoint():
    payload = {"query": "Test query"}
    response = requests.post("http://localhost:8080/query", json=payload)
    assert response.status_code == 200
    assert 'response' in response.json()
```

### 3. Smoke Tests (Post-Deployment)

```bash
#!/bin/bash
# smoke-test.sh

# Health check
curl -f $DEPLOYMENT_URL/health || exit 1

# Functional test
RESPONSE=$(curl -s -X POST $DEPLOYMENT_URL/query \
  -H "Content-Type: application/json" \
  -d '{"query":"test"}')

# Verify response
echo $RESPONSE | jq -e '.response' || exit 1

echo "✅ Smoke tests passed"
```

---

## Deployment Strategies

### 1. Rolling Deployment (Kubernetes)

```yaml
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

### 2. Blue-Green Deployment

```bash
# Deploy green (new version)
kubectl apply -f deployment-green.yaml

# Switch traffic
kubectl patch service agent-service -p '{"spec":{"selector":{"version":"green"}}}'

# Rollback if needed
kubectl patch service agent-service -p '{"spec":{"selector":{"version":"blue"}}}'
```

### 3. Canary Deployment

```yaml
# GitHub Actions canary workflow
- name: Deploy canary (10%)
  run: kubectl scale deployment agent-canary --replicas=1

- name: Monitor canary
  run: ./monitor-canary.sh

- name: Deploy full (100%)
  if: success()
  run: kubectl scale deployment agent-canary --replicas=10
```

---

## Secrets Management

### GitHub Secrets
```bash
# Set secrets
gh secret set AWS_ACCESS_KEY_ID
gh secret set AWS_SECRET_ACCESS_KEY
gh secret set ANTHROPIC_API_KEY
```

### Azure Key Vault
```yaml
- task: AzureKeyVault@2
  inputs:
    azureSubscription: 'MySubscription'
    KeyVaultName: 'my-keyvault'
    SecretsFilter: '*'
```

### GCP Secret Manager
```yaml
- name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
  entrypoint: 'bash'
  args:
    - '-c'
    - |
      gcloud secrets versions access latest --secret=anthropic-api-key > /workspace/api-key
      export ANTHROPIC_API_KEY=$(cat /workspace/api-key)
```

---

## Cost Optimization

### 1. Caching
```yaml
# Cache dependencies
- uses: actions/cache@v3
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}
```

### 2. Parallel Jobs
```yaml
jobs:
  test-unit:
    runs-on: ubuntu-latest
  test-integration:
    runs-on: ubuntu-latest
  build:
    needs: [test-unit, test-integration]
```

### 3. Self-Hosted Runners (Save costs)
```yaml
runs-on: self-hosted
```

---

## Monitoring

### Deployment Notifications (Slack)

```yaml
- name: Notify Slack
  if: always()
  uses: slackapi/slack-github-action@v1
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK }}
    payload: |
      {
        "text": "Deployment ${{ job.status }}: ${{ github.repository }}"
      }
```

### Deployment Tracking (Datadog)

```yaml
- name: Record deployment
  run: |
    curl -X POST "https://api.datadoghq.com/api/v1/events" \
      -H "DD-API-KEY: ${{ secrets.DATADOG_API_KEY }}" \
      -d '{
        "title": "Agent deployed",
        "text": "Version ${{ github.sha }}",
        "tags": ["env:production", "service:ai-agent"]
      }'
```

---

## Related

- **Docker**: [`../docker/README.md`](../docker/README.md) - Container builds
- **Kubernetes**: [`../kubernetes/README.md`](../kubernetes/README.md) - Deployment targets
- **MLflow**: [`../mlflow/README.md`](../mlflow/README.md) - Model versioning

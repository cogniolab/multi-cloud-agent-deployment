# Contributing to Multi-Cloud Agent Deployment

Thank you for contributing to this production MLOps repository! Please follow these guidelines to ensure quality and consistency.

## Getting Started

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Set up development environment:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install
```

## Code Standards

### Python
- Follow PEP 8 with Black formatter (line length: 100)
- Type hints required for all functions
- Minimum test coverage: 80%
- Use pytest for testing

### Kubernetes & Docker
- Include security best practices (non-root users, minimal base images)
- Document resource requirements and scaling policies
- Version all container images explicitly

### CI/CD & MLflow
- Include integration tests with actual cloud provider SDKs
- Document MLflow tracking server configuration
- Provide examples for each supported cloud (AWS, GCP, Azure)

## Submission Process

1. **Create an issue first** for significant changes
2. **Write tests** for new features:
```python
def test_deployment_agent_initialization():
    agent = DeploymentAgent(cloud_provider="aws")
    assert agent.is_authenticated
```

3. **Update documentation** including:
   - README.md with usage examples
   - Inline code comments
   - Architecture diagrams for complex features

4. **Commit messages** follow conventional commits:
   - `feat: add GCP Cloud Run deployment template`
   - `fix: resolve Kubernetes RBAC permission issue`
   - `docs: update MLflow configuration guide`

## Review Checklist

- [ ] Code follows style guidelines
- [ ] Tests pass locally and in CI
- [ ] Documentation is updated
- [ ] No credentials or sensitive data in code
- [ ] Follows cloud-agnostic patterns where applicable
- [ ] Includes example configurations for all supported clouds

## Reporting Issues

Include:
- Cloud provider(s) affected (AWS/GCP/Azure)
- Reproduction steps
- Expected vs actual behavior
- Environment details (Python version, Kubernetes version, etc.)

## Code of Conduct

Be respectful, inclusive, and professional. We value all contributors regardless of experience level.

Questions? Open a discussion in the repository.
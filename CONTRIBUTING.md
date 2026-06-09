# Contributing to Vibe Infra Architect

Thank you for your interest in contributing!

## Development Setup

1. Fork and clone the repository
2. Create a virtual environment: python -m venv venv && source venv/bin/activate
3. Install in development mode: pip install -e .
4. Run the CLI: vibe-infra scan ./path/to/project

## Code Style

- Python 3.11+
- Use type hints on all function signatures
- Follow PEP 8 with line length of 120
- Use Pydantic v2 models for all data structures
- Write docstrings for all public functions and classes

## Pull Request Process

1. Create a feature branch: git checkout -b feature/my-feature
2. Make your changes with clear, descriptive commits
3. Add or update tests for your changes
4. Run the test suite: pytest tests/
5. Run linting: ruff check src/
6. Submit a PR with a clear description of the changes

## Reporting Issues

- Use GitHub Issues
- Include reproduction steps
- Include the output of vibe-infra --version

## Architecture

The project follows an 8-layer pipeline architecture:
1. Repository Intelligence - Scan and detect frameworks
2. Architecture Planner - Plan deployment strategy
3. Infrastructure Generator - Generate all infrastructure configs
4. Security Engine - SSL, secrets, firewall, container scanning
5. Validation Sandbox - Validate generated infrastructure
6. Cloud Deployment Engine - AWS, GCP, Azure configurations
7. Cost Optimization Engine - Cost estimation and recommendations
8. Knowledge Brain - Learn and enrich from best practices

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

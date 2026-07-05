# TCC-ST: CI/CD Pipeline Setup

This document describes the CI/CD pipeline for the TCC-ST (Cash Usage Prediction) project.

## Overview

The CI/CD pipeline automatically runs:
- **Lint** - Code quality checks (flake8, pylint)
- **Format** - Code formatting verification (black, isort)
- **Test** - Unit tests with coverage
- **Build** - Docker image creation
- **Security** - Vulnerability scanning (Trivy)

## Quick Start

### Local Development

```bash
# Install development dependencies
make install-dev

# Format code
make format

# Run linting
make lint

# Run tests
make test

# Full local check (format, lint, test)
make all

# Build Docker image locally
make build

# Clean up
make clean
```

### Running Individual Commands

```bash
# Format with black and isort
black .
isort .

# Check formatting without changes
black --check .
isort --check-only .

# Lint with flake8
flake8 src tests

# Lint with pylint
pylint src

# Run pytest
pytest -v
pytest -v --cov=src --cov-report=html

# Build Docker image
docker build -t tcc-st:latest .
```

## GitHub Actions Workflow

The pipeline runs automatically on:
- **Push** to `main` or `develop` branches
- **Pull requests** to `main` or `develop` branches

### Workflow Jobs

#### 1. Lint
- Checks code formatting with `black`
- Verifies import ordering with `isort`
- Runs `flake8` for code quality
- Runs `pylint` for additional linting

#### 2. Test
- Runs unit tests with `pytest`
- Generates code coverage reports
- Uploads coverage to Codecov

#### 3. Build & Push (Push only)
- Builds Docker image
- Pushes to GitHub Container Registry (GHCR)
- Tags with branch name, semver, and commit SHA

#### 4. Security Check
- Runs Trivy vulnerability scanner
- Uploads results to GitHub Security tab

## Configuration Files

### `pyproject.toml`
- Project metadata
- Dependencies and dev dependencies
- Tool configurations (pytest, coverage, black, isort, flake8, mypy)

### `.github/workflows/ci-cd.yml`
- GitHub Actions workflow definition
- Job definitions and order
- Environment variables and secrets

### `Dockerfile`
- Multi-stage build for containerization
- Python 3.11 base image
- Installs dependencies and runs application

### `Makefile`
- Local development commands
- Shortcuts for common tasks

### `.gitignore`
- Files to exclude from git
- Python cache files, IDE files, data files

## Configuring Docker Registry

The pipeline pushes Docker images to GitHub Container Registry (GHCR) by default.

### Using GHCR (Recommended)

No additional configuration needed! The workflow uses `GITHUB_TOKEN` automatically.

Push and tag are automatic on any push to `main` or `develop`:
```
ghcr.io/username/repo:main
ghcr.io/username/repo:develop
ghcr.io/username/repo:sha-abc123
```

### Using Docker Hub

To push to Docker Hub instead:

1. Create a Docker Hub account and personal access token
2. Add GitHub Secrets:
   - `DOCKERHUB_USERNAME`
   - `DOCKERHUB_TOKEN`

3. Modify `.github/workflows/ci-cd.yml`:
```yaml
- name: Log in to Docker Hub
  uses: docker/login-action@v2
  with:
    username: ${{ secrets.DOCKERHUB_USERNAME }}
    password: ${{ secrets.DOCKERHUB_TOKEN }}

- name: Extract metadata
  id: meta
  uses: docker/metadata-action@v4
  with:
    images: ${{ secrets.DOCKERHUB_USERNAME }}/tcc-st
```

## Setting Up GitHub Actions

1. **Push repository to GitHub**:
```bash
git remote add origin https://github.com/username/repo.git
git branch -M main
git push -u origin main
```

2. **Enable GitHub Actions** (usually enabled by default)
   - Go to repository Settings → Actions → General
   - Ensure "Allow all actions and reusable workflows" is selected

3. **View workflow runs**:
   - Go to Actions tab on GitHub
   - Click on workflow runs to see details

## Dependencies

### Core Dependencies
- pandas
- numpy
- scikit-learn
- matplotlib
- seaborn
- requests
- wbgapi
- jupyter

### Development Dependencies
- pytest
- black
- flake8
- pylint
- isort
- mypy
- pytest-cov

## Code Quality Standards

### Black Formatting
- Line length: 100 characters
- Target Python versions: 3.9, 3.10, 3.11

### Flake8 Linting
- Max line length: 100 characters
- Ignores: E203, W503, E501
- Checks: E9, F63, F7, F82

### isort Import Ordering
- Profile: black
- Compatible with black formatting

## Best Practices

1. **Always run locally before pushing**:
   ```bash
   make all
   ```

2. **Write tests** for new features:
   ```bash
   # Create tests/test_feature.py
   pytest tests/test_feature.py -v
   ```

3. **Keep code formatted**:
   ```bash
   make format
   ```

4. **Check coverage**:
   ```bash
   make coverage
   ```

5. **Pull latest changes**:
   ```bash
   git pull origin main
   ```

## Troubleshooting

### Workflow fails due to formatting
```bash
make format
git add .
git commit -m "Fix code formatting"
git push
```

### Tests fail locally but pass in GitHub Actions
- Check Python version: `python --version` (should be 3.11+)
- Reinstall dependencies: `pip install -e ".[dev]"`
- Clear cache: `make clean`

### Docker build fails
```bash
docker build -t tcc-st:latest . --no-cache
```

## Next Steps

1. Push this repository to GitHub
2. Configure secrets for external deployments if needed
3. Monitor GitHub Actions runs
4. Integrate with project management tools (Issues, Projects)
5. Set up branch protection rules requiring passing checks

## Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [pytest Documentation](https://docs.pytest.org/)
- [Black Code Formatter](https://black.readthedocs.io/)
- [Docker Documentation](https://docs.docker.com/)

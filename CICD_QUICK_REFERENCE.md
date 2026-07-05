# CI/CD Pipeline Quick Reference

## What's Been Set Up

### ✅ GitHub Actions Workflow (`.github/workflows/ci-cd.yml`)
- **Lint** - Black, Flake8, Pylint, isort
- **Test** - Pytest with coverage reporting
- **Build & Push** - Docker image to GitHub Container Registry
- **Security** - Trivy vulnerability scanning
- Runs on: Push to `main`/`develop`, PRs to `main`/`develop`

### ✅ Development Tools
- **Black** - Code formatting
- **isort** - Import organization
- **Flake8** - Linting
- **Pylint** - Code analysis
- **Pytest** - Testing framework
- **Pre-commit hooks** - Automated checks before commits

### ✅ Docker Support
- Dockerfile for containerization
- Automatic Docker image builds and pushes to GitHub Container Registry

### ✅ Project Configuration
- `pyproject.toml` - Central config for pytest, coverage, black, isort, flake8, mypy
- `Makefile` - Easy command shortcuts
- `.gitignore` - Git exclusions
- `.pre-commit-config.yaml` - Pre-commit hook configuration

---

## Next Steps

### 1. Push to GitHub
```bash
git remote add origin https://github.com/YOUR_USERNAME/TCC-ST.git
git branch -M main
git push -u origin main
```

### 2. Set Up Local Development
```bash
./setup-dev.sh
# Or manually:
pip install pre-commit
pre-commit install
pip install -e ".[dev]"
```

### 3. Test Locally Before Pushing
```bash
make all          # Run formatting check, linting, and tests
make format       # Auto-format code
make test         # Run tests
make coverage     # Run tests with coverage report
```

### 4. Configure Docker Registry (Optional)
- GHCR (GitHub Container Registry) is already configured
- Uses `GITHUB_TOKEN` automatically
- Images push to: `ghcr.io/username/repo`
- No additional configuration needed!

### 5. Monitor Workflows
- Go to GitHub → Actions tab
- View workflow runs and logs
- Check for any failures and review logs

---

## Common Commands

| Command | Purpose |
|---------|---------|
| `make install-dev` | Install dev dependencies |
| `make format` | Auto-format code |
| `make format-check` | Check formatting without changes |
| `make lint` | Run linting checks |
| `make test` | Run unit tests |
| `make coverage` | Run tests with coverage report |
| `make build` | Build Docker image locally |
| `make clean` | Remove generated files |
| `make all` | Run full check (format, lint, test) |

---

## GitHub Actions Features

### Automatic Triggers
- ✅ Lint on every push and PR
- ✅ Test on every push and PR
- ✅ Build & push Docker image on push (not PR)
- ✅ Security scanning on every push

### Docker Image Tags
When you push to GitHub, images are automatically tagged with:
- Branch name: `ghcr.io/user/repo:main`
- Commit SHA: `ghcr.io/user/repo:sha-abc123`
- Semver (future): `ghcr.io/user/repo:v1.0.0`

### Pull Requests
- Workflow runs on every PR
- Results shown in PR checks
- Must pass all checks to merge (if branch protection enabled)

---

## File Structure

```
.github/workflows/ci-cd.yml     ← GitHub Actions workflow
.pre-commit-config.yaml         ← Pre-commit hooks
Dockerfile                      ← Docker configuration
Makefile                        ← Local commands
pyproject.toml                  ← Project config & tool settings
CI_CD_SETUP.md                  ← Full documentation
setup-dev.sh                    ← Dev environment setup
.gitignore                      ← Git exclusions
tests/                          ← Test directory
```

---

## Troubleshooting

**Workflow fails on format check?**
```bash
make format
git add .
git commit -m "Fix formatting"
git push
```

**Tests fail locally?**
```bash
make clean
pip install -e ".[dev]"
make test
```

**Docker build fails?**
```bash
docker build -t tcc-st:latest . --no-cache
```

**Pre-commit hooks too strict?**
```bash
pre-commit run --all-files    # Test hooks on all files
pre-commit uninstall          # Disable temporarily
pre-commit install            # Re-enable
```

---

## Key Features

✅ **Automated Testing** - Tests run on every push and PR
✅ **Code Quality** - Linting and formatting enforced
✅ **Security Scanning** - Trivy checks for vulnerabilities
✅ **Docker Ready** - Images auto-built and pushed to registry
✅ **Coverage Reports** - Test coverage tracked and reported
✅ **Local Mirrors** - Makefile commands match CI/CD pipeline
✅ **Pre-commit Hooks** - Catch issues before they reach CI

---

## Resources

- GitHub Actions Docs: https://docs.github.com/en/actions
- Pytest Docs: https://docs.pytest.org/
- Black Formatter: https://black.readthedocs.io/
- Docker Docs: https://docs.docker.com/
- Trivy Scanner: https://github.com/aquasecurity/trivy

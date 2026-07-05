.PHONY: help install install-dev lint format test coverage build clean

help:
	@echo "TCC-ST Project Commands"
	@echo "========================"
	@echo "  make install       - Install project dependencies"
	@echo "  make install-dev   - Install development dependencies"
	@echo "  make lint          - Run linting checks (flake8, pylint)"
	@echo "  make format        - Format code with black and isort"
	@echo "  make format-check  - Check formatting without changes"
	@echo "  make test          - Run tests with pytest"
	@echo "  make coverage      - Run tests with coverage report"
	@echo "  make build         - Build Docker image"
	@echo "  make clean         - Clean up generated files"
	@echo "  make all           - Run lint, format check, and tests"

install:
	pip install --upgrade pip
	pip install -e .

install-dev:
	pip install --upgrade pip
	pip install -e ".[dev]"

lint:
	@echo "Running flake8..."
	flake8 src tests
	@echo "Running pylint..."
	pylint src --exit-zero
	@echo "Linting complete!"

format:
	@echo "Formatting with black..."
	black .
	@echo "Sorting imports with isort..."
	isort .
	@echo "Formatting complete!"

format-check:
	@echo "Checking code formatting..."
	black --check .
	@echo "Checking import ordering..."
	isort --check-only .
	@echo "Format check complete!"

test:
	pytest -v

coverage:
	pytest -v --cov=src --cov-report=html --cov-report=term-missing

build:
	docker build -t tcc-st:latest .

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .coverage -exec rm -rf {} +
	find . -type d -name htmlcov -exec rm -rf {} +
	find . -type d -name ".eggs" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build dist

all: format-check lint test
	@echo "All checks passed!"

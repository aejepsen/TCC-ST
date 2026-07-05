#!/bin/bash
set -e

echo "Setting up CI/CD environment..."

if command -v pre-commit &> /dev/null; then
    echo "Installing pre-commit hooks..."
    pre-commit install
    echo "Pre-commit hooks installed successfully!"
else
    echo "Installing pre-commit..."
    pip install pre-commit
    echo "Installing pre-commit hooks..."
    pre-commit install
    echo "Pre-commit hooks installed successfully!"
fi

echo "Installing development dependencies..."
pip install -e ".[dev]"

echo ""
echo "=========================================="
echo "Setup complete! You can now:"
echo "  - Make code changes"
echo "  - Pre-commit hooks will run on git commit"
echo "  - Use 'make all' to run all checks locally"
echo "=========================================="

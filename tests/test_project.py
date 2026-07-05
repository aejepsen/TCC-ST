import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest


def test_project_structure():
    src_dir = Path(__file__).parent.parent / "src"
    assert src_dir.exists(), "src directory should exist"
    assert (src_dir / "__init__.py").exists(), "__init__.py should exist"


def test_requirements():
    project_root = Path(__file__).parent.parent
    requirements = project_root / "requirements.txt"
    pyproject = project_root / "pyproject.toml"
    assert requirements.exists(), "requirements.txt should exist"
    assert pyproject.exists(), "pyproject.toml should exist"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

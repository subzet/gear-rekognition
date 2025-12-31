#!/usr/bin/env python3
"""
Generate requirements.txt from pyproject.toml for backwards compatibility.

Usage:
    python scripts/generate_requirements.py
"""

import tomli
from pathlib import Path


def generate_requirements():
    """Generate requirements.txt from pyproject.toml."""
    # Read pyproject.toml
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"

    with open(pyproject_path, "rb") as f:
        data = tomli.load(f)

    # Get dependencies
    dependencies = data["project"]["dependencies"]
    dev_dependencies = data["project"]["optional-dependencies"]["dev"]

    # Write requirements.txt (production)
    requirements_path = Path(__file__).parent.parent / "requirements.txt"
    with open(requirements_path, "w") as f:
        f.write("# Auto-generated from pyproject.toml\n")
        f.write("# To update: python scripts/generate_requirements.py\n\n")
        for dep in dependencies:
            f.write(f"{dep}\n")

    print(f"✅ Generated requirements.txt with {len(dependencies)} dependencies")

    # Write requirements-dev.txt
    requirements_dev_path = Path(__file__).parent.parent / "requirements-dev.txt"
    with open(requirements_dev_path, "w") as f:
        f.write("# Auto-generated from pyproject.toml\n")
        f.write("# To update: python scripts/generate_requirements.py\n\n")
        f.write("# Include production dependencies\n")
        f.write("-r requirements.txt\n\n")
        f.write("# Development dependencies\n")
        for dep in dev_dependencies:
            f.write(f"{dep}\n")

    print(f"✅ Generated requirements-dev.txt with {len(dev_dependencies)} dev dependencies")


if __name__ == "__main__":
    # Install tomli if not available
    try:
        import tomli
    except ImportError:
        print("Installing tomli...")
        import subprocess
        subprocess.check_call(["pip", "install", "tomli"])
        import tomli

    generate_requirements()

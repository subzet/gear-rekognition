#!/bin/bash
set -e

echo "🚀 Setting up Gear Rekognition API local development environment"

# Function to check Python version
check_python_version() {
    local version=$1
    if ! command -v python3 &> /dev/null; then
        echo "❌ Python 3 is not installed. Please install Python $version or higher"
        exit 1
    fi

    local current_version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    local required_major=$(echo $version | cut -d. -f1)
    local required_minor=$(echo $version | cut -d. -f2)
    local current_major=$(echo $current_version | cut -d. -f1)
    local current_minor=$(echo $current_version | cut -d. -f2)

    if [ "$current_major" -lt "$required_major" ] || ([ "$current_major" -eq "$required_major" ] && [ "$current_minor" -lt "$required_minor" ]); then
        echo "❌ Python $version or higher is required (you have $current_version)"
        exit 1
    fi

    echo "✅ Python $current_version detected"
}

# Check Python version (3.11+ required by pyproject.toml)
MIN_PYTHON_VERSION="3.11"
echo "🐍 Checking Python version..."
check_python_version $MIN_PYTHON_VERSION

# Get script directory and repo root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Navigate to repo root
cd "$REPO_ROOT"

# Create virtual environment
VENV_DIR="venv"
echo "🔧 Creating virtual environment: $VENV_DIR"

if [ -d "$VENV_DIR" ]; then
    echo "♻️  Removing existing virtual environment..."
    rm -rf "$VENV_DIR"
fi

python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install uv for faster installs (optional)
echo "📦 Installing uv (fast package installer)..."
pip install uv

# Install project dependencies
echo "📚 Installing project dependencies..."
uv pip install -e ".[dev]"

# Check for .env file
echo "🔍 Checking for .env file..."
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file. Please update it with your credentials!"
else
    echo "✅ .env file exists"
fi
# Check for ML models
echo "🤖 Checking ML models..."
MODELS_DIR="${REPO_ROOT}/../models"
mkdir -p "$MODELS_DIR"

if [ ! -f "$MODELS_DIR/deepfashion2_yolov8s-seg.pt" ]; then
    echo "📥 Downloading Fashion model..."
    cd "$REPO_ROOT/.."
    python3 download_fashion_model.py
    cd "$REPO_ROOT"
else
    echo "✅ Fashion model found"
fi

if [ ! -f "$MODELS_DIR/yolov8n.pt" ]; then
    echo "ℹ️  YOLOv8n will be downloaded automatically on first use"
else
    echo "✅ YOLO model found"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "  1. Update .env with your credentials (Turso, B2, Stripe, etc.)"
echo "  2. Activate the virtual environment:"
echo "     source venv/bin/activate"
echo "  3. Start the development server:"
echo "     uvicorn app.main:app --reload"
echo "  4. Visit API docs at: http://localhost:8000/api/v1/docs"
echo ""
echo "🧪 To run tests:"
echo "     pytest"
echo ""
echo "🎨 To format code:"
echo "     black app/ tests/"
echo "     ruff check app/ tests/"
echo ""

#!/bin/bash
set -e

# Helper script to initialize or reset the local SQLite database.
# Usage: ./scripts/init-db.sh [--force] [--clean]

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DB_PATH="$API_DIR/data/local.db"
MIGRATIONS_DIR="$API_DIR/alembic/versions"

cd "$API_DIR"

# Parse arguments
FORCE=false
CLEAN=false
for arg in "$@"; do
    case $arg in
        --force) FORCE=true ;;
        --clean) CLEAN=true ;;
    esac
done

echo "🗄️  Initializing local database..."

# Handle existing migrations if --clean is used
if [ "$CLEAN" = true ]; then
    echo "🧹 Cleaning existing migrations in $MIGRATIONS_DIR..."
    rm -rf "$MIGRATIONS_DIR"/*.py
    # Remove pycache if it exists
    rm -rf "$MIGRATIONS_DIR/__pycache__"
    mkdir -p "$MIGRATIONS_DIR"
    # Create an empty __init__.py if needed
    touch "$MIGRATIONS_DIR/__init__.py"
fi

# Handle existing database
if [ -f "$DB_PATH" ]; then
    if [ "$FORCE" = true ] || [ "$CLEAN" = true ]; then
        echo "♻️  Removing existing database at $DB_PATH"
        rm "$DB_PATH"
    else
        read -p "⚠️  A database already exists at $DB_PATH. Do you want to replace it? (y/N) " confirm
        if [[ $confirm == [yY] || $confirm == [yY][eE][sS] ]]; then
            echo "♻️  Removing existing database..."
            rm "$DB_PATH"
        else
            echo "⏭️  Skipping database removal. Running migrations on existing database..."
        fi
    fi
fi

# Ensure data directories exist
mkdir -p data/indexes data/uploads

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

# Check if alembic is installed
if ! command -v alembic &> /dev/null; then
    echo "❌ Error: alembic not found. Please install dependencies first (pip install -e .)"
    exit 1
fi

# Determine if we need to create an initial migration
MIGRATION_COUNT=$(ls -1 "$MIGRATIONS_DIR"/*.py 2>/dev/null | grep -v "__init__.py" | wc -l)

if [ "$MIGRATION_COUNT" -eq 0 ]; then
    echo "📝 Creating fresh initial migration for new BaseModel structure..."
    alembic revision --autogenerate -m "Initial schema with BaseModel"
fi

# Run migrations
echo "📊 Running database migrations..."
alembic upgrade head

# Check for ML models
echo "🤖 Checking ML models..."
MODELS_DIR="$API_DIR/../models"
mkdir -p "$MODELS_DIR"

if [ ! -f "$MODELS_DIR/deepfashion2_yolov8s-seg.pt" ]; then
    echo "📥 Downloading Fashion model..."
    # Save current dir and go to root to run downloader
    pushd "$API_DIR/.." > /dev/null
    python3 download_fashion_model.py
    popd > /dev/null
else
    echo "✅ Fashion model found"
fi

# Enable WAL mode for better concurrency
echo "⚡ Enabling WAL mode..."
python3 -c "import sqlite3; conn = sqlite3.connect('$DB_PATH'); conn.execute('PRAGMA journal_mode=WAL;'); conn.close()"

echo "✅ Database initialization complete!"
echo "📍 Location: $DB_PATH"
echo ""
echo "🔍 To inspect the database using sqlit, run:"
echo "   sqlit connect sqlite --file-path \"$DB_PATH\""

# Copy to clipboard if on macOS
if command -v pbcopy &> /dev/null; then
    echo "sqlit connect sqlite --file-path \"$DB_PATH\"" | pbcopy
    echo "📋 Connection command copied to clipboard!"
fi

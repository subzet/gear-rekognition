#!/bin/bash
set -e

# Helper script to run the API with a specific environment file.
# Usage: ./scripts/run-api.sh [development|staging|production] [--reload]

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$API_DIR"

ENV=${1:-development}
RELOAD=""

# Shift arguments so we can check for --reload
shift || true
for arg in "$@"; do
    case $arg in
        --reload) RELOAD="--reload" ;;
    esac
done

ENV_FILE=".env.$ENV"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: Environment file $ENV_FILE not found."
    echo "Available environments: development, staging, production"
    exit 1
fi

echo "🚀 Starting API with environment: $ENV"
echo "📂 Loading variables from $ENV_FILE"

export ENV_FILE="$ENV_FILE"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

# Load environment variables from the file
# This method correctly handles spaces and quotes
set -a
source <(grep -v '^#' "$ENV_FILE" | sed -E 's/^([^=]+)=(.*)$/\1=\2/')
set +a

# Run uvicorn
uvicorn app.main:app $RELOAD --host 0.0.0.0 --port 8000

#!/bin/bash
set -e

# Helper script to run migrations with a specific environment file.
# Usage: ./scripts/migrate.sh [development|staging|production] [alembic_command]
# Default: ./scripts/migrate.sh development upgrade head

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$API_DIR"

ENV=${1:-development}
shift || true

# Default command if none provided
if [ $# -eq 0 ]; then
    CMD="upgrade head"
else
    CMD="$@"
fi

ENV_FILE=".env.$ENV"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: Environment file $ENV_FILE not found."
    echo "Available environments: development, staging, production"
    exit 1
fi

echo "📊 Running migrations for environment: $ENV"
echo "📂 Loading variables from $ENV_FILE"

export ENV_FILE="$ENV_FILE"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

echo "🛠️  Command: alembic $CMD"

# Load environment variables from the file
set -a
source <(grep -v '^#' "$ENV_FILE" | sed -E 's/^([^=]+)=(.*)$/\1=\2/')
set +a

# Run alembic
alembic $CMD


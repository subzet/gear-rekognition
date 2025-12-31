#!/bin/bash
set -e

# Helper script to generate a new migration file based on model changes.
# Usage: ./scripts/generate-migration.sh "migration message"

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$API_DIR"

MESSAGE=$1

if [ -z "$MESSAGE" ]; then
    echo "❌ Error: Please provide a migration message."
    echo "Usage: ./scripts/generate-migration.sh \"your description here\""
    exit 1
fi

ENV_FILE=".env.development"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: Environment file $ENV_FILE not found. Autogenerate requires a local development environment."
    exit 1
fi

echo "📝 Generating new migration: $MESSAGE"
echo "📂 Loading variables from $ENV_FILE"

export ENV_FILE="$ENV_FILE"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

# Load environment variables from the file
set -a
source <(grep -v '^#' "$ENV_FILE" | sed -E 's/^([^=]+)=(.*)$/\1=\2/')
set +a

# Generate migration
alembic revision --autogenerate -m "$MESSAGE"

echo "✅ Migration file created in alembic/versions/"


#!/bin/bash
set -e

# Script to RESET the staging database and run migrations again.
# Usage: ./scripts/reset-staging-db.sh

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$API_DIR"

ENV="staging"
ENV_FILE=".env.$ENV"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: Environment file $ENV_FILE not found."
    exit 1
fi

echo "🚨 RESETTING STAGING DATABASE 🚨"
echo "📂 Loading variables from $ENV_FILE"

export ENV_FILE="$ENV_FILE"

# Activate virtual environment
if [ -d "venv" ]; then
    echo "🐍 Activating virtual environment..."
    source venv/bin/activate
fi

# Load environment variables
set -a
source <(grep -v '^#' "$ENV_FILE" | sed -E 's/^([^=]+)=(.*)$/\1=\2/')
set +a

# 1. Run the Python reset script
python3 scripts/reset_db.py

# 2. Run migrations
echo "🛠️  Running migrations..."
alembic upgrade head

echo "✨ Staging database has been reset and migrated to head."


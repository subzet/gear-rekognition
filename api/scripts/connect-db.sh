#!/bin/bash

# Helper script to connect to the local SQLite database using sqlit.
# Usage: ./scripts/connect-db.sh

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DB_PATH="$API_DIR/data/local.db"

if [ ! -f "$DB_PATH" ]; then
    echo "❌ Error: Database file not found at $DB_PATH"
    echo "   Run ./scripts/init-db.sh first."
    exit 1
fi

echo "🔌 Connecting to database at $DB_PATH..."
sqlit connect sqlite --file-path "$DB_PATH"


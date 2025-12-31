"""
Internal utility script to drop all tables in the database.
Used by reset-staging-db.sh.
"""
import sys
import os
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.schema import DropTable, ForeignKeyConstraint, DropConstraint

# Add parent directory to path to import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import settings
from app.db.session import create_turso_engine

def reset_database():
    engine = create_turso_engine()
    
    print(f"⚠️  WARNING: You are about to drop all tables in {settings.TURSO_DATABASE_URL}")
    print("This will DELETE ALL DATA.")
    
    confirm = input("Are you absolutely sure? (type 'yes' to confirm): ")
    if confirm.lower() != 'yes':
        print("❌ Reset cancelled.")
        return

    # For SQLite/libsql, we need to disable foreign keys to drop everything easily
    with engine.connect() as conn:
        print("🔄 Disabling foreign key checks...")
        conn.execute(text("PRAGMA foreign_keys = OFF;"))
        
        # Get all table names
        inspector = MetaData()
        inspector.reflect(bind=engine)
        
        print(f"🗑️  Dropping {len(inspector.tables)} tables...")
        for table in reversed(inspector.sorted_tables):
            print(f"   - {table.name}")
            conn.execute(DropTable(table))
            
        # Also drop the alembic_version table if it exists
        conn.execute(text("DROP TABLE IF EXISTS alembic_version;"))
        
        conn.commit()
        print("✅ Database reset successful.")

if __name__ == "__main__":
    reset_database()


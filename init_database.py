#!/usr/bin/env python3
"""
Database initialization script.
This script will create all database tables based on the SQLAlchemy models.
"""

import sys
import os

# Add the app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.db.init_db import init_db
from app.db.session import engine
from sqlalchemy import text

def main():
    print("Initializing database...")
    
    try:
        # Test database connection
        with engine.connect() as connection:
            result = connection.execute(text("SELECT current_database();"))
            db_name = result.fetchone()[0]
            print(f"Connected to database: {db_name}")
        
        # Create all tables
        init_db()
        print("✅ Database tables created successfully!")
        
        # Verify tables were created
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """))
            tables = [row[0] for row in result.fetchall()]
            
            if tables:
                print(f"Created tables: {', '.join(tables)}")
            else:
                print("No tables found after creation attempt.")
                
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

import os
import sqlite3
import sqlalchemy as sa
from app.core.database import engine, Base
from app.models.domain import *

def sync_missing_columns():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "infera.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Map of SQLAlchemy type to SQLite type
    def get_sqlite_type(sa_type):
        type_str = str(sa_type).upper()
        if "INT" in type_str:
            return "INTEGER"
        elif "FLOAT" in type_str:
            return "REAL"
        elif "BOOL" in type_str:
            return "BOOLEAN"
        elif "JSON" in type_str or "TEXT" in type_str:
            return "TEXT"
        elif "DATE" in type_str or "TIME" in type_str:
            return "DATETIME"
        else:
            return "VARCHAR"

    # Ensure all tables exist
    Base.metadata.create_all(bind=engine)

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    existing_tables = set(r[0] for r in cursor.fetchall())

    for table_name, table in Base.metadata.tables.items():
        if table_name not in existing_tables:
            continue
        
        cursor.execute(f"PRAGMA table_info({table_name});")
        current_cols = set(r[1] for r in cursor.fetchall())

        for col in table.columns:
            if col.name not in current_cols:
                sql_type = get_sqlite_type(col.type)
                print(f"Adding column '{col.name}' ({sql_type}) to table '{table_name}'...")
                try:
                    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {sql_type};")
                    print(f"Successfully added {col.name} to {table_name}")
                except Exception as e:
                    print(f"Failed to add {col.name} to {table_name}: {e}")

    conn.commit()
    conn.close()
    print("Schema sync complete.")

if __name__ == "__main__":
    sync_missing_columns()

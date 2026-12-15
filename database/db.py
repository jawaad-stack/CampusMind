"""Simple SQLite database helper functions for CampusMind."""

from pathlib import Path
import sqlite3

# Store the SQLite database file in the main project folder.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "campusmind.db"


def get_connection(db_path=None):
    """Create and return a SQLite connection with dictionary-like row access."""
    target_path = Path(db_path) if db_path else DB_PATH
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def fetch_all(query, params=(), db_path=None):
    """Run a SELECT query and return all rows as a list of dictionaries."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def fetch_one(query, params=(), db_path=None):
    """Run a SELECT query and return one row as a dictionary, or None."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def execute_query(query, params=(), db_path=None):
    """Run an INSERT, UPDATE, or DELETE query and return the last inserted row id."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(query, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_table_counts(db_path=None):
    """Return row counts for all tables in the database (useful for diagnostics)."""
    tables = [
        "students",
        "courses",
        "enrollments",
        "assignments",
        "marks",
        "attendance",
        "documents",
        "extracted_document_info",
        "study_sessions",
        "notifications",
        "knowledge_base_records",
        "app_settings",
    ]
    counts = {}
    conn = get_connection(db_path)
    try:
        for table in tables:
            row = conn.execute(f"SELECT COUNT(*) AS count FROM {table}").fetchone()
            counts[table] = row["count"] if row else 0
    finally:
        conn.close()
    return counts

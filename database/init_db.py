"""Create all SQLite tables required by CampusMind."""

from database.db import get_connection


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    registration_number TEXT NOT NULL UNIQUE,
    department TEXT NOT NULL,
    semester INTEGER NOT NULL,
    email TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT NOT NULL UNIQUE,
    course_name TEXT NOT NULL,
    instructor_name TEXT NOT NULL,
    credit_hours INTEGER NOT NULL DEFAULT 3,
    department TEXT DEFAULT 'Computer Science',
    semester INTEGER DEFAULT 4,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'enrolled',
    enrolled_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    priority TEXT NOT NULL DEFAULT 'Medium',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS marks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    assessment_name TEXT NOT NULL,
    obtained_marks REAL NOT NULL,
    total_marks REAL NOT NULL,
    recorded_date TEXT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    total_classes INTEGER NOT NULL DEFAULT 0,
    attended_classes INTEGER NOT NULL DEFAULT 0,
    missed_classes INTEGER NOT NULL DEFAULT 0,
    last_updated TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_path TEXT,
    raw_text TEXT,
    uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS extracted_document_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    course_name TEXT,
    info_type TEXT,
    title TEXT,
    detected_date TEXT,
    summary TEXT,
    is_confirmed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER,
    subject_name TEXT NOT NULL,
    day_of_week TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    duration_hours REAL NOT NULL DEFAULT 1.0,
    method TEXT NOT NULL DEFAULT 'Manual',
    priority TEXT NOT NULL DEFAULT 'Medium',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'System',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge_base_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name TEXT NOT NULL UNIQUE,
    rule_type TEXT NOT NULL,
    condition_text TEXT NOT NULL,
    conclusion_text TEXT NOT NULL,
    threshold_value REAL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_settings (
    setting_key TEXT PRIMARY KEY,
    setting_value TEXT NOT NULL,
    description TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cui_news_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL UNIQUE,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'official_html',
    is_enabled INTEGER NOT NULL DEFAULT 1,
    baseline_established INTEGER NOT NULL DEFAULT 0,
    last_checked_at TEXT,
    last_successful_at TEXT,
    last_discovered_title TEXT,
    last_status TEXT DEFAULT 'Not checked yet',
    last_error TEXT,
    requires_api_approval INTEGER NOT NULL DEFAULT 0,
    permission_note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS cui_news_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    source_name TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    department TEXT DEFAULT 'General / University-Wide',
    published_date TEXT,
    summary TEXT,
    url TEXT,
    content_hash TEXT NOT NULL UNIQUE,
    is_real_source INTEGER NOT NULL DEFAULT 1,
    is_new INTEGER NOT NULL DEFAULT 0,
    is_read INTEGER NOT NULL DEFAULT 0,
    is_bookmarked INTEGER NOT NULL DEFAULT 0,
    notified INTEGER NOT NULL DEFAULT 0,
    discovered_at TEXT DEFAULT CURRENT_TIMESTAMP,
    fetched_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def _ensure_news_column_migrations(conn):
    """Safely add new News Hub columns to existing SQLite databases without losing data."""
    source_cols = {row[1] for row in conn.execute("PRAGMA table_info(cui_news_sources)").fetchall()}
    source_additions = {
        "baseline_established": "INTEGER NOT NULL DEFAULT 0",
        "last_successful_at": "TEXT",
        "last_discovered_title": "TEXT",
        "requires_api_approval": "INTEGER NOT NULL DEFAULT 0",
        "permission_note": "TEXT DEFAULT ''",
    }
    for col_name, col_def in source_additions.items():
        if col_name not in source_cols:
            conn.execute(f"ALTER TABLE cui_news_sources ADD COLUMN {col_name} {col_def}")

    item_cols = {row[1] for row in conn.execute("PRAGMA table_info(cui_news_items)").fetchall()}
    item_additions = {
        "department": "TEXT DEFAULT 'General / University-Wide'",
        "is_new": "INTEGER NOT NULL DEFAULT 0",
        "is_read": "INTEGER NOT NULL DEFAULT 0",
        "is_bookmarked": "INTEGER NOT NULL DEFAULT 0",
        "discovered_at": "TEXT",
    }
    for col_name, col_def in item_additions.items():
        if col_name not in item_cols:
            conn.execute(f"ALTER TABLE cui_news_items ADD COLUMN {col_name} {col_def}")

    conn.execute("UPDATE cui_news_items SET discovered_at = fetched_at WHERE discovered_at IS NULL")


def create_tables(db_path=None):
    """Create all CampusMind tables if they do not already exist and apply safe column migrations."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        _ensure_news_column_migrations(conn)
        conn.commit()
    finally:
        conn.close()


def initialize_database(db_path=None):
    """Create tables and insert starter sample data on first run."""
    from database.sample_data import insert_sample_data

    create_tables(db_path=db_path)
    insert_sample_data(db_path=db_path)


if __name__ == "__main__":
    initialize_database()
    print("CampusMind SQLite database initialized successfully.")

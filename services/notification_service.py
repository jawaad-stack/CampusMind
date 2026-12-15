"""Notification management service backed by SQLite."""

from database.db import execute_query, fetch_all, fetch_one


NOTIFICATION_CATEGORIES = [
    "New assignment",
    "Upcoming assignment deadline",
    "New examination announcement",
    "Attendance warning",
    "Marks update",
    "Study timetable reminder",
    "Important university notice",
]


def get_notifications(category="All", read_filter="All", db_path=None):
    """Retrieve notifications optionally filtered by category and read status."""
    conditions = []
    params = []

    if category and category != "All":
        conditions.append("category = ?")
        params.append(category)

    if read_filter == "Unread":
        conditions.append("is_read = 0")
    elif read_filter == "Read":
        conditions.append("is_read = 1")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"SELECT * FROM notifications {where_clause} ORDER BY is_read ASC, id DESC"
    return fetch_all(query, tuple(params), db_path=db_path)


def get_unread_count(db_path=None):
    """Return total number of unread notifications."""
    row = fetch_one("SELECT COUNT(*) AS count FROM notifications WHERE is_read = 0", db_path=db_path)
    return row["count"] if row else 0


def create_notification(category, title, message, source="System", db_path=None):
    """Insert a new notification into SQLite."""
    clean_title = title.strip()
    clean_message = message.strip()
    if not clean_title or not clean_message:
        return False, "Notification title and message are required.", None

    new_id = execute_query(
        """
        INSERT INTO notifications (category, title, message, is_read, source)
        VALUES (?, ?, ?, 0, ?)
        """,
        (category, clean_title, clean_message, source),
        db_path=db_path,
    )
    return True, "Notification created.", new_id


def mark_notification_read(notification_id, is_read=True, db_path=None):
    """Mark a single notification as read or unread."""
    execute_query(
        "UPDATE notifications SET is_read = ? WHERE id = ?",
        (1 if is_read else 0, notification_id),
        db_path=db_path,
    )


def mark_all_notifications_read(db_path=None):
    """Mark all unread notifications as read."""
    execute_query("UPDATE notifications SET is_read = 1 WHERE is_read = 0", db_path=db_path)


def delete_notification(notification_id, db_path=None):
    """Delete a single notification by ID."""
    execute_query("DELETE FROM notifications WHERE id = ?", (notification_id,), db_path=db_path)


def delete_read_notifications(db_path=None):
    """Remove all notifications already marked as read."""
    execute_query("DELETE FROM notifications WHERE is_read = 1", db_path=db_path)

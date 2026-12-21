import sqlite3
from contextlib import closing
from datetime import UTC, datetime

from config import (
    MIB,
    PUBLIC_UPLOAD_MIB_PER_DAY,
    PUBLIC_UPLOAD_MIB_PER_USER_PER_DAY,
    PUBLIC_UPLOADS_PER_DAY,
    PUBLIC_UPLOADS_PER_USER_PER_DAY,
    UPLOAD_QUOTA_DB,
)


def reserve_upload_quota(user_id: int, size_bytes: int) -> str | None:
    with closing(sqlite3.connect(UPLOAD_QUOTA_DB)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        day = datetime.now(UTC).date().isoformat()
        connection.execute("""
            CREATE TABLE IF NOT EXISTS daily_usage (
                day TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                uploads INTEGER NOT NULL,
                bytes INTEGER NOT NULL,
                PRIMARY KEY (day, user_id)
            )
        """)
        connection.execute("DELETE FROM daily_usage WHERE day < ?", (day,))
        usage = {
            account: (uploads, used_bytes)
            for account, uploads, used_bytes in connection.execute(
                "SELECT user_id, uploads, bytes FROM daily_usage WHERE day = ? AND user_id IN (0, ?)",
                (day, user_id),
            )
        }
        user_uploads, user_bytes = usage.get(user_id, (0, 0))
        total_uploads, total_bytes = usage.get(0, (0, 0))

        if (
            user_uploads >= PUBLIC_UPLOADS_PER_USER_PER_DAY
            or user_bytes + size_bytes > PUBLIC_UPLOAD_MIB_PER_USER_PER_DAY * MIB
        ):
            return "Your daily upload limit has been reached. Try again after midnight UTC."
        if (
            total_uploads >= PUBLIC_UPLOADS_PER_DAY
            or total_bytes + size_bytes > PUBLIC_UPLOAD_MIB_PER_DAY * MIB
        ):
            return "The bot's daily upload limit has been reached. Try again after midnight UTC."

        connection.executemany(
            """
            INSERT INTO daily_usage (day, user_id, uploads, bytes) VALUES (?, ?, 1, ?)
            ON CONFLICT (day, user_id) DO UPDATE SET
                uploads = uploads + 1,
                bytes = bytes + excluded.bytes
            """,
            ((day, user_id, size_bytes), (day, 0, size_bytes)),
        )

    return None

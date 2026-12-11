
import sqlite3
import json
from pathlib import Path


# Database location
DATABASE_PATH = Path(__file__).parent / "events.db"


def get_connection():
    """Connect to the SQLite database."""

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection



def initialize_database():
    """Create the events table and update its schema if needed."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                event_id TEXT NOT NULL,
                recurring_id TEXT,

                library TEXT NOT NULL,

                title TEXT,
                start_time TEXT,
                end_time TEXT,
                age_group TEXT,
                description TEXT,
                long_description TEXT,
                category TEXT,
                venue TEXT,
                event_type TEXT,
                registration_open INTEGER,
                registration_url TEXT,
                event_url TEXT,
                total_registrants INTEGER,
                total_waitlist INTEGER,
                max_attendee INTEGER,
                image_url TEXT,

                UNIQUE(event_id, library)
            )
        """)

        # Check whether recurring_id already exists
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(events)"
            ).fetchall()
        ]

        # Add it if upgrading an older database
        if "recurring_id" not in columns:
            connection.execute("""
                ALTER TABLE events
                ADD COLUMN recurring_id TEXT
            """)


def save_events(events):
    """Save events and update existing records."""

    with get_connection() as connection:

        for event in events:

            connection.execute("""
                INSERT INTO events (
                    event_id,
                    recurring_id,
                    library,
                    title,
                    start_time,
                    end_time,
                    age_group,
                    description,
                    long_description,
                    category,
                    venue,
                    event_type,
                    registration_open,
                    registration_url,
                    event_url,
                    total_registrants,
                    total_waitlist,
                    max_attendee,
                    image_url
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?
                )

                ON CONFLICT(event_id, library)
                DO UPDATE SET
                    recurring_id = excluded.recurring_id,
                    title = excluded.title,
                    start_time = excluded.start_time,
                    end_time = excluded.end_time,
                    age_group = excluded.age_group,
                    description = excluded.description,
                    long_description = excluded.long_description,
                    category = excluded.category,
                    venue = excluded.venue,
                    event_type = excluded.event_type,
                    registration_open = excluded.registration_open,
                    registration_url = excluded.registration_url,
                    event_url = excluded.event_url,
                    total_registrants = excluded.total_registrants,
                    total_waitlist = excluded.total_waitlist,
                    max_attendee = excluded.max_attendee,
                    image_url = excluded.image_url
            """, (
                event.get("event_id"),
                event.get("recurring_id"),
                event.get("library"),
                event.get("title"),
                event.get("start_time"),
                event.get("end_time"),
                json.dumps(event.get("age_group", [])),
                event.get("description"),
                event.get("long_description"),
                json.dumps(event.get("category", [])),
                json.dumps(event.get("venue", [])),
                str(event.get("event_type") or ""),
                event.get("registration_open"),
                event.get("registration_url"),
                event.get("event_url"),
                event.get("total_registrants"),
                event.get("total_waitlist"),
                event.get("max_attendee"),
                event.get("image_url")
            ))


def get_all_events():
    """Retrieve all stored library events."""

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM events
            ORDER BY start_time ASC
        """).fetchall()

        return [dict(row) for row in rows]

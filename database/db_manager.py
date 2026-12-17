
import sqlite3
from pathlib import Path

# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_NAME = BASE_DIR / "data" / "smartcampus.db"


def get_connection():
    """Create a connection to the SQLite database."""

    DATABASE_NAME.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create all SmartCampus AI database tables."""

    connection = get_connection()

    try:
        connection.executescript("""

            CREATE TABLE IF NOT EXISTS rooms (
                room_id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name TEXT NOT NULL UNIQUE,
                building TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK(capacity > 0),
                room_type TEXT NOT NULL,
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS facilities (
                facility_id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                facility_name TEXT NOT NULL,

                FOREIGN KEY (room_id)
                    REFERENCES rooms(room_id)
                    ON DELETE CASCADE,

                UNIQUE(room_id, facility_name)
            );

            CREATE TABLE IF NOT EXISTS booking_requests (
                request_id INTEGER PRIMARY KEY AUTOINCREMENT,
                requester_name TEXT NOT NULL,
                purpose TEXT NOT NULL,
                participant_count INTEGER NOT NULL,
                booking_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                priority TEXT NOT NULL
                    CHECK(priority IN ('Low', 'Medium', 'High')),
                required_facilities TEXT DEFAULT '',
                status TEXT DEFAULT 'Pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS allocations (
                allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL UNIQUE,
                room_id INTEGER NOT NULL,
                status TEXT DEFAULT 'Confirmed',
                allocated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,

                FOREIGN KEY (request_id)
                    REFERENCES booking_requests(request_id),

                FOREIGN KEY (room_id)
                    REFERENCES rooms(room_id)
            );

        """)

        connection.commit()
        print("Database tables created successfully!")

    except sqlite3.Error as error:
        print("Database error:", error)
        raise

    finally:
        connection.close()

## add sample data to the database

def insert_sample_data():
    """Insert sample campus rooms and facilities."""

    connection = get_connection()

    try:
        rooms = [
            ("Computer Lab A", "Building A", 40, "Computer Lab"),
            ("Lecture Hall B", "Building B", 100, "Lecture Hall"),
            ("Seminar Room C", "Building A", 30, "Seminar Room"),
            ("Computer Lab D", "Building C", 60, "Computer Lab"),
            ("Classroom E", "Building B", 25, "Classroom")
        ]

        connection.executemany("""
            INSERT OR IGNORE INTO rooms
            (room_name, building, capacity, room_type)
            VALUES (?, ?, ?, ?)
        """, rooms)

        facilities = {
            "Computer Lab A": ["Computers", "Projector", "Wi-Fi"],
            "Lecture Hall B": ["Projector", "Sound System", "Wi-Fi"],
            "Seminar Room C": ["Projector", "Wi-Fi"],
            "Computer Lab D": ["Computers", "Projector", "Wi-Fi"],
            "Classroom E": ["Whiteboard", "Wi-Fi"]
        }

        for room_name, room_facilities in facilities.items():

            room = connection.execute(
                "SELECT room_id FROM rooms WHERE room_name = ?",
                (room_name,)
            ).fetchone()

            for facility in room_facilities:
                connection.execute("""
                    INSERT OR IGNORE INTO facilities
                    (room_id, facility_name)
                    VALUES (?, ?)
                """, (room["room_id"], facility))

        connection.commit()
        print("Sample campus data inserted successfully!")

    except sqlite3.Error as error:
        connection.rollback()
        print("Sample data error:", error)
        raise

    finally:
        connection.close()


## create functions to handle booking requests


def add_booking_request(
    requester_name,
    purpose,
    participant_count,
    booking_date,
    start_time,
    end_time,
    priority,
    required_facilities
):
    """Save a new campus resource booking request."""

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO booking_requests (
                requester_name,
                purpose,
                participant_count,
                booking_date,
                start_time,
                end_time,
                priority,
                required_facilities
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            requester_name,
            purpose,
            participant_count,
            booking_date,
            start_time,
            end_time,
            priority,
            required_facilities
        ))

        connection.commit()

        print("Booking request created successfully!")
        return cursor.lastrowid

    except sqlite3.Error as error:
        connection.rollback()
        print("Booking request error:", error)
        raise

    finally:
        connection.close()


def get_booking_requests():
    """Retrieve all campus booking requests."""

    connection = get_connection()

    try:
        requests = connection.execute("""
            SELECT * FROM booking_requests
            ORDER BY request_id DESC
        """).fetchall()

        return [dict(request) for request in requests]

    finally:
        connection.close()


## Get pending booking requests ordered by priority and date/time

def get_pending_requests_by_priority():
    connection = get_connection()

    try:
        requests = connection.execute("""
            SELECT *
            FROM booking_requests
            WHERE status = 'Pending'
            ORDER BY
                CASE priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                END,
                booking_date ASC,
                start_time ASC
        """).fetchall()

        return [dict(request) for request in requests]

    finally:
        connection.close()


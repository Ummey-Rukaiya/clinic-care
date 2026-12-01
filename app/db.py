"""SQLite persistence: schema and connection helper."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    age INTEGER NOT NULL,
    insured INTEGER NOT NULL DEFAULT 0,
    preferred_channel TEXT NOT NULL DEFAULT 'email'
);
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    fee REAL NOT NULL,
    start_hour INTEGER NOT NULL,
    end_hour INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    doctor_id INTEGER NOT NULL REFERENCES doctors(id),
    start TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked'
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
    amount REAL NOT NULL,
    strategy TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'unpaid',
    receipt TEXT
);
"""


def connect(path=":memory:"):
    """Open a connection (creating tables if needed) with dict-like rows."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn

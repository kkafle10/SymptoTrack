"""
database.py - Everything that touches storage lives here.

SymptoTrack keeps all symptom entries in ONE SQLite table. SQLite is a
database stored in a single file (data/symptotrack.db), so there is no
server to install or start. Python ships with the `sqlite3` module.

Covers FR-01 to FR-04 (create with optional fields, edit, delete).
"""

import os
import sqlite3

import pandas as pd

# The database file sits in a "data" folder next to this file.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "symptotrack.db")

# Columns for every entry (typed in or imported)
COLUMNS = [
    "id", "date", "symptom", "severity", "duration_hours", "notes",
    "sleep_hours", "stress_level", "triggers", "source", "context_synthetic",
]


# Opens the SQLite file and creates the entries table if it does not exist.
def get_connection(db_path=DB_PATH):
    """Open the database file (creating the folder and table if needed)."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS entries (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            date              TEXT    NOT NULL,   -- stored as 'YYYY-MM-DD'
            symptom           TEXT    NOT NULL,
            severity          INTEGER NOT NULL,   -- 1 (mild) .. 10 (worst)
            duration_hours    REAL,               -- optional
            notes             TEXT,               -- optional
            sleep_hours       REAL,               -- optional context
            stress_level      INTEGER,            -- optional context, 1..10
            triggers          TEXT,               -- optional, comma separated tags
            source            TEXT DEFAULT 'manual',  -- 'manual' or 'import'
            context_synthetic INTEGER DEFAULT 0   -- 1 if sleep/stress were generated
        )
        """
    )
    return conn


# Saves one entry and returns its new id.
def add_entry(entry, db_path=DB_PATH):
    """Insert one entry (a dict) and return its new id."""
    fields = [c for c in COLUMNS if c != "id" and c in entry]
    placeholders = ", ".join("?" for _ in fields)
    sql = f"INSERT INTO entries ({', '.join(fields)}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        cur = conn.execute(sql, [entry[f] for f in fields])
        return cur.lastrowid


# Saves every row of a table (used by the CSV import).
def add_many(df, db_path=DB_PATH):
    """Insert every row of a DataFrame (used by CSV import). Returns row count."""
    for record in df.to_dict(orient="records"):
        # pandas uses NaN for "missing"; SQLite wants None.
        clean = {k: (None if pd.isna(v) else v) for k, v in record.items()}
        add_entry(clean, db_path)
    return len(df)


# Reads all entries into a pandas table, oldest first.
def get_all_entries(db_path=DB_PATH):
    """Return every entry as a pandas DataFrame, oldest first."""
    with get_connection(db_path) as conn:
        df = pd.read_sql_query("SELECT * FROM entries ORDER BY date, id", conn)
    df["date"] = pd.to_datetime(df["date"])
    return df


# Changes the given fields of one entry.
def update_entry(entry_id, changes, db_path=DB_PATH):
    """Change the given fields of one entry."""
    sets = ", ".join(f"{k} = ?" for k in changes)
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE entries SET {sets} WHERE id = ?", [*changes.values(), entry_id])


# Deletes one entry by id.
def delete_entry(entry_id, db_path=DB_PATH):
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))


# Deletes every entry (used by the reset buttons).
def clear_all(db_path=DB_PATH):
    """Remove every entry (used by the 'Reset data' button before a demo)."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM entries")

import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_DIR = PROJECT_ROOT / "database"
DATABASE_PATH = DATABASE_DIR / "lifeos.db"


def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    connection = get_connection()

    cursor = connection.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS household (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS person (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_id INTEGER NOT NULL,
            display_name TEXT NOT NULL,
            relationship TEXT,
            is_primary INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (household_id)
                REFERENCES household(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS account (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            account_type TEXT NOT NULL,
            institution TEXT,
            currency TEXT NOT NULL DEFAULT 'USD',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (household_id)
                REFERENCES household(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS account_owner (
            account_id INTEGER NOT NULL,
            person_id INTEGER NOT NULL,
            ownership_percentage REAL NOT NULL,

            PRIMARY KEY (account_id, person_id),

            FOREIGN KEY (account_id)
                REFERENCES account(id)
                ON DELETE CASCADE,

            FOREIGN KEY (person_id)
                REFERENCES person(id)
                ON DELETE CASCADE,

            CHECK (
                ownership_percentage > 0
                AND ownership_percentage <= 100
            )
        );

        CREATE TABLE IF NOT EXISTS account_balance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            balance_date TEXT NOT NULL,
            balance REAL NOT NULL,
            source TEXT,

            FOREIGN KEY (account_id)
                REFERENCES account(id)
                ON DELETE CASCADE,

            UNIQUE (account_id, balance_date)
        );
        """
    )

    connection.commit()
    connection.close()
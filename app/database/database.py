from pathlib import Path
import os
import sqlite3


# LifeOS/
# ├── app/
# │   └── database/
# │       └── database.py
# └── database/
#     └── lifeos.db

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# LIFEOS_DATABASE overrides the location (used by the tests).
DATABASE_PATH = Path(
    os.environ.get("LIFEOS_DATABASE")
    or PROJECT_ROOT / "database" / "lifeos.db"
)


def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    # SQLite foreign keys are disabled by default.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    connection = get_connection()

    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS household (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS person (
                id INTEGER PRIMARY KEY,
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
                id INTEGER PRIMARY KEY,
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

                ownership_percentage REAL NOT NULL DEFAULT 100,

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
                id INTEGER PRIMARY KEY,

                account_id INTEGER NOT NULL,
                balance_date TEXT NOT NULL,
                balance REAL NOT NULL,

                source TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (account_id)
                    REFERENCES account(id)
                    ON DELETE CASCADE,

                UNIQUE (account_id, balance_date)
            );

            CREATE TABLE IF NOT EXISTS transaction_category (
                id INTEGER PRIMARY KEY,

                name TEXT NOT NULL,
                parent_id INTEGER,

                is_active INTEGER NOT NULL DEFAULT 1,

                FOREIGN KEY (parent_id)
                    REFERENCES transaction_category(id)
                    ON DELETE SET NULL,

                UNIQUE (parent_id, name)
            );

            CREATE TABLE IF NOT EXISTS financial_transaction (
                id INTEGER PRIMARY KEY,

                account_id INTEGER NOT NULL,
                transaction_date TEXT NOT NULL,

                amount REAL NOT NULL,

                transaction_type TEXT NOT NULL,

                category_id INTEGER,
                description TEXT,

                is_transfer INTEGER NOT NULL DEFAULT 0,
                transfer_group_id TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (account_id)
                    REFERENCES account(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (category_id)
                    REFERENCES transaction_category(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS security (
                id INTEGER PRIMARY KEY,

                symbol TEXT,
                name TEXT NOT NULL,
                security_type TEXT,

                UNIQUE (symbol)
            );

            CREATE TABLE IF NOT EXISTS holding (
                id INTEGER PRIMARY KEY,

                account_id INTEGER NOT NULL,
                security_id INTEGER NOT NULL,

                quantity REAL NOT NULL,
                average_cost REAL,

                as_of_date TEXT NOT NULL,

                FOREIGN KEY (account_id)
                    REFERENCES account(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (security_id)
                    REFERENCES security(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS financial_goal (
                id INTEGER PRIMARY KEY,

                household_id INTEGER NOT NULL,

                owner_scope TEXT NOT NULL,
                owner_person_id INTEGER,

                name TEXT NOT NULL,
                goal_type TEXT,

                target_amount REAL NOT NULL,
                target_date TEXT,

                starting_amount REAL NOT NULL DEFAULT 0,

                priority INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (household_id)
                    REFERENCES household(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (owner_person_id)
                    REFERENCES person(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS goal_contribution (
                id INTEGER PRIMARY KEY,

                goal_id INTEGER NOT NULL,

                contribution_date TEXT NOT NULL,
                amount REAL NOT NULL,

                source_account_id INTEGER,

                notes TEXT,

                FOREIGN KEY (goal_id)
                    REFERENCES financial_goal(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (source_account_id)
                    REFERENCES account(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS forecast_scenario (
                id INTEGER PRIMARY KEY,

                household_id INTEGER NOT NULL,

                owner_scope TEXT NOT NULL,
                owner_person_id INTEGER,

                name TEXT NOT NULL,
                description TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (household_id)
                    REFERENCES household(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (owner_person_id)
                    REFERENCES person(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS forecast_assumption (
                id INTEGER PRIMARY KEY,

                scenario_id INTEGER NOT NULL,

                assumption_type TEXT NOT NULL,
                value REAL NOT NULL,
                unit TEXT,

                FOREIGN KEY (scenario_id)
                    REFERENCES forecast_scenario(id)
                    ON DELETE CASCADE
            );
            /* Finance import tracking */

            CREATE TABLE IF NOT EXISTS finance_import (
                id INTEGER PRIMARY KEY,

                institution TEXT NOT NULL,

                file_name TEXT NOT NULL,

                file_hash TEXT NOT NULL,

                import_type TEXT NOT NULL,

                status TEXT NOT NULL,

                records_read INTEGER NOT NULL DEFAULT 0,

                records_imported INTEGER NOT NULL DEFAULT 0,

                records_skipped INTEGER NOT NULL DEFAULT 0,

                records_failed INTEGER NOT NULL DEFAULT 0,

                error_message TEXT,

                imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (file_hash)
            );

            CREATE INDEX IF NOT EXISTS idx_finance_import_institution
                ON finance_import(institution);

            CREATE INDEX IF NOT EXISTS idx_finance_import_date
                ON finance_import(imported_at);

            /* Finance import schedules */

            CREATE TABLE IF NOT EXISTS finance_import_schedule (
                id INTEGER PRIMARY KEY,

                institution TEXT NOT NULL,

                import_type TEXT NOT NULL,

                frequency TEXT NOT NULL,

                expected_interval_days INTEGER NOT NULL,

                last_successful_import TEXT,

                next_due_date TEXT,

                grace_period_days INTEGER NOT NULL DEFAULT 2,

                is_active INTEGER NOT NULL DEFAULT 1,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (institution, import_type)
            );

            CREATE INDEX IF NOT EXISTS idx_finance_import_schedule_due
                ON finance_import_schedule(next_due_date);

            CREATE INDEX IF NOT EXISTS idx_finance_import_schedule_active
                ON finance_import_schedule(is_active);

            /* Indexes */

            CREATE INDEX IF NOT EXISTS idx_person_household
                ON person(household_id);

            CREATE INDEX IF NOT EXISTS idx_account_household
                ON account(household_id);

            CREATE INDEX IF NOT EXISTS idx_account_owner_person
                ON account_owner(person_id);

            CREATE INDEX IF NOT EXISTS idx_balance_account_date
                ON account_balance(account_id, balance_date);

            CREATE INDEX IF NOT EXISTS idx_transaction_account_date
                ON financial_transaction(account_id, transaction_date);

            CREATE INDEX IF NOT EXISTS idx_transaction_category
                ON financial_transaction(category_id);

            CREATE INDEX IF NOT EXISTS idx_holding_account
                ON holding(account_id);

            CREATE INDEX IF NOT EXISTS idx_holding_security
                ON holding(security_id);

            CREATE INDEX IF NOT EXISTS idx_goal_household
                ON financial_goal(household_id);

            CREATE INDEX IF NOT EXISTS idx_goal_contribution_goal
                ON goal_contribution(goal_id);

            CREATE INDEX IF NOT EXISTS idx_forecast_household
                ON forecast_scenario(household_id);

            CREATE INDEX IF NOT EXISTS idx_forecast_assumption
                ON forecast_assumption(scenario_id);
            """
        )

        _migrate(connection)
        _seed(connection)

        connection.commit()

    finally:
        connection.close()


# ============================================================
# MIGRATIONS
#
# CREATE TABLE IF NOT EXISTS does not change tables that already
# exist, so columns added after the first release are added here.
# ============================================================

_ADDED_COLUMNS = {
    "account": {
        "account_mask": "TEXT",
    },
    "financial_transaction": {
        "merchant": "TEXT",
        "original_category": "TEXT",
        "source_id": "TEXT",
        "import_id": "INTEGER",
        "category_locked": "INTEGER NOT NULL DEFAULT 0",
        # source_id of the bank-sync transaction this (CSV) row stands in for
        "matched_source_id": "TEXT",
    },
}


def _migrate(connection):
    for table, columns in _ADDED_COLUMNS.items():
        existing = {
            row["name"]
            for row in connection.execute(f"PRAGMA table_info({table})")
        }

        for column, definition in columns.items():
            if column not in existing:
                connection.execute(
                    f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                )

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS app_setting (
            key TEXT PRIMARY KEY,
            value TEXT
        );

        CREATE TABLE IF NOT EXISTS category_rule (
            id INTEGER PRIMARY KEY,

            pattern TEXT NOT NULL UNIQUE,
            category_id INTEGER NOT NULL,

            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (category_id)
                REFERENCES transaction_category(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS simplefin_account (
            sf_id TEXT PRIMARY KEY,

            org TEXT,
            name TEXT NOT NULL,

            -- pending: not imported until the user chooses
            -- linked:  imported into account_id
            -- ignored: never imported
            status TEXT NOT NULL DEFAULT 'pending',
            account_id INTEGER,

            balance REAL,
            last_seen TEXT,

            FOREIGN KEY (account_id)
                REFERENCES account(id)
                ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS budget (
            category_id INTEGER PRIMARY KEY,
            monthly_amount REAL NOT NULL,

            FOREIGN KEY (category_id)
                REFERENCES transaction_category(id)
                ON DELETE CASCADE
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_transaction_source
            ON financial_transaction(account_id, source_id);

        CREATE INDEX IF NOT EXISTS idx_transaction_date
            ON financial_transaction(transaction_date);

        CREATE INDEX IF NOT EXISTS idx_account_mask
            ON account(institution, account_mask);
        """
    )


# ============================================================
# DEFAULT DATA
# ============================================================

# Spending categories. Two are special and never count as spending:
#   "Income"              money coming in
#   "Savings & Investing" money moved to brokerage / retirement / savings
DEFAULT_CATEGORIES = [
    "Income",
    "Housing",
    "Utilities",
    "Groceries",
    "Restaurants",
    "Transportation",
    "Shopping",
    "Entertainment",
    "Subscriptions",
    "Health",
    "Travel",
    "Personal",
    "Fees & Interest",
    "Cash & ATM",
    "Savings & Investing",
    "Other",
]

# Starting monthly budgets; edit them on the Budget page.
DEFAULT_BUDGETS = {
    "Groceries": 400,
    "Restaurants": 150,
    "Transportation": 150,
    "Shopping": 100,
    "Entertainment": 100,
    "Subscriptions": 50,
    "Health": 100,
    "Travel": 100,
    "Personal": 100,
    "Other": 100,
}

# Merchant text -> category. Matched case-insensitively against
# the transaction description. Add your own from the Spending page.
DEFAULT_RULES = {
    "KROGER": "Groceries",
    "MEIJER": "Groceries",
    "ALDI": "Groceries",
    "WALMART": "Groceries",
    "TARGET": "Groceries",
    "MCDONALD": "Restaurants",
    "CHICK-FIL-A": "Restaurants",
    "TACO BELL": "Restaurants",
    "WENDY": "Restaurants",
    "SUBWAY": "Restaurants",
    "STARBUCKS": "Restaurants",
    "DOORDASH": "Restaurants",
    "UBER EATS": "Restaurants",
    "GRUBHUB": "Restaurants",
    "SHELL": "Transportation",
    "MARATHON": "Transportation",
    "SPEEDWAY": "Transportation",
    "EXXON": "Transportation",
    "CHEVRON": "Transportation",
    "UBER": "Transportation",
    "LYFT": "Transportation",
    "STEAM": "Entertainment",
    "PLAYSTATION": "Entertainment",
    "XBOX": "Entertainment",
    "NINTENDO": "Entertainment",
    "NETFLIX": "Subscriptions",
    "SPOTIFY": "Subscriptions",
    "HULU": "Subscriptions",
    "DISNEY": "Subscriptions",
    "YOUTUBE PREMIUM": "Subscriptions",
    "APPLE.COM/BILL": "Subscriptions",
    "AMAZON PRIME": "Subscriptions",
    "AMAZON": "Shopping",
    "AIRBNB": "Travel",
    "HOTEL": "Travel",
    "DELTA": "Travel",
    "UNITED AIRLINES": "Travel",
    "INTEREST CHARGE": "Fees & Interest",
    "LATE FEE": "Fees & Interest",
    "WEBULL": "Savings & Investing",
    "VANGUARD": "Savings & Investing",
    "COINBASE": "Savings & Investing",
    "TRANSAMERICA": "Savings & Investing",
    "FIDELITY": "Savings & Investing",
    "SCHWAB": "Savings & Investing",
    "ROBINHOOD": "Savings & Investing",
    "ATM WITHDRAWAL": "Cash & ATM",
    "PAYROLL": "Income",
    "DIRECT DEP": "Income",
}


def _seed(connection):
    for name in DEFAULT_CATEGORIES:
        connection.execute(
            """
            INSERT OR IGNORE INTO transaction_category (name, parent_id)
            SELECT ?, NULL
            WHERE NOT EXISTS (
                SELECT 1 FROM transaction_category
                WHERE name = ? AND parent_id IS NULL
            )
            """,
            (name, name),
        )

    ids = {
        row["name"]: row["id"]
        for row in connection.execute(
            "SELECT id, name FROM transaction_category"
        )
    }

    # Only seed rules and budgets the very first time, so that
    # rules or budgets the user deleted do not come back.
    seeded = connection.execute(
        "SELECT value FROM app_setting WHERE key = 'seeded_defaults'"
    ).fetchone()

    if not seeded:
        for pattern, category in DEFAULT_RULES.items():
            connection.execute(
                "INSERT OR IGNORE INTO category_rule (pattern, category_id) VALUES (?, ?)",
                (pattern, ids[category]),
            )

        for category, amount in DEFAULT_BUDGETS.items():
            connection.execute(
                "INSERT OR IGNORE INTO budget (category_id, monthly_amount) VALUES (?, ?)",
                (ids[category], amount),
            )

        connection.execute(
            "INSERT INTO app_setting (key, value) VALUES ('seeded_defaults', '1')"
        )

    if not connection.execute("SELECT 1 FROM household LIMIT 1").fetchone():
        connection.execute("INSERT INTO household (name) VALUES ('My Household')")


# ============================================================
# SETTINGS
# ============================================================

def get_setting(key, default=None):
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT value FROM app_setting WHERE key = ?", (key,)
        ).fetchone()

        return row["value"] if row else default

    finally:
        connection.close()


def set_setting(key, value):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO app_setting (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        connection.commit()

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print(f"LifeOS database initialized at:")
    print(DATABASE_PATH)
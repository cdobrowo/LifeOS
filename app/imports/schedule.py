from datetime import date, timedelta

from database.database import get_connection


DEFAULT_SCHEDULES = [
    {
        "institution": "capital_one",
        "import_type": "credit_card_transactions",
        "frequency": "weekly",
        "interval_days": 7,
    },
    {
        "institution": "webull",
        "import_type": "investment",
        "frequency": "weekly",
        "interval_days": 7,
    },
    {
        "institution": "coinbase",
        "import_type": "investment",
        "frequency": "weekly",
        "interval_days": 7,
    },
    {
        "institution": "advia",
        "import_type": "cash",
        "frequency": "monthly",
        "interval_days": 30,
    },
    {
        "institution": "vanguard",
        "import_type": "retirement",
        "frequency": "monthly",
        "interval_days": 30,
    },
    {
        "institution": "transamerica",
        "import_type": "retirement",
        "frequency": "monthly",
        "interval_days": 30,
    },
]


def initialize_default_schedules():
    """
    Create the default LifeOS financial import schedules.

    Existing schedules are not overwritten.
    """

    connection = get_connection()

    try:
        for schedule in DEFAULT_SCHEDULES:

            connection.execute(
                """
                INSERT OR IGNORE INTO finance_import_schedule (
                    institution,
                    import_type,
                    frequency,
                    expected_interval_days
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    schedule["institution"],
                    schedule["import_type"],
                    schedule["frequency"],
                    schedule["interval_days"],
                ),
            )

        connection.commit()

    finally:
        connection.close()


def get_import_schedule():

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                institution,
                import_type,
                frequency,
                expected_interval_days,
                last_successful_import,
                next_due_date,
                grace_period_days,
                is_active

            FROM finance_import_schedule

            WHERE is_active = 1

            ORDER BY
                frequency,
                institution
            """
        ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    finally:
        connection.close()


def get_import_status():

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                institution,
                import_type,
                frequency,
                expected_interval_days,
                last_successful_import,
                next_due_date,
                grace_period_days,
                is_active

            FROM finance_import_schedule

            WHERE is_active = 1

            ORDER BY institution
            """
        ).fetchall()

        today = date.today()

        results = []

        for row in rows:

            item = dict(row)

            last_import = item[
                "last_successful_import"
            ]

            next_due = item[
                "next_due_date"
            ]

            if not last_import:

                item["status"] = "never_imported"

            elif next_due:

                due_date = date.fromisoformat(
                    next_due
                )

                overdue_date = (
                    due_date
                    + timedelta(
                        days=item["grace_period_days"]
                    )
                )

                if today > overdue_date:

                    item["status"] = "overdue"

                elif today >= due_date:

                    item["status"] = "due"

                else:

                    item["status"] = "current"

            else:

                item["status"] = "current"

            results.append(item)

        return results

    finally:
        connection.close()


def get_import_attention_count():
    """
    How many statements are due. Only institutions that have a working
    importer count, so the sidebar does not nag about ones it can't read yet.
    """

    from imports.registry import SUPPORTED_INSTITUTIONS

    statuses = get_import_status()

    return sum(
        1
        for item in statuses
        if item["institution"] in SUPPORTED_INSTITUTIONS
        and item["status"] in (
            "due",
            "overdue",
            "never_imported",
        )
    )
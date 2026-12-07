from datetime import date, timedelta

from database.database import get_connection


# ============================================================
# FINANCIAL OVERVIEW
# ============================================================

def get_financial_overview():
    """
    Return the current financial position using the latest
    balance recorded for each account.
    """

    connection = get_connection()

    try:
        cash = connection.execute(
            """
            SELECT COALESCE(SUM(ab.balance), 0)
            FROM account_balance ab
            JOIN account a
                ON a.id = ab.account_id
            WHERE a.account_type IN (
                'Checking',
                'Savings',
                'Cash'
            )
            AND ab.balance_date = (
                SELECT MAX(ab2.balance_date)
                FROM account_balance ab2
                WHERE ab2.account_id = ab.account_id
            )
            """
        ).fetchone()[0]

        investments = connection.execute(
            """
            SELECT COALESCE(SUM(ab.balance), 0)
            FROM account_balance ab
            JOIN account a
                ON a.id = ab.account_id
            WHERE a.account_type IN (
                '401(k)',
                '403(b)',
                'Roth IRA',
                'Traditional IRA',
                'Other Retirement',
                'Brokerage',
                'Other Investment'
            )
            AND ab.balance_date = (
                SELECT MAX(ab2.balance_date)
                FROM account_balance ab2
                WHERE ab2.account_id = ab.account_id
            )
            """
        ).fetchone()[0]

        liabilities = connection.execute(
            """
            SELECT COALESCE(SUM(ABS(ab.balance)), 0)
            FROM account_balance ab
            JOIN account a
                ON a.id = ab.account_id
            WHERE a.account_type IN (
                'Credit Card',
                'Mortgage',
                'Student Loan',
                'Auto Loan',
                'Other Liability'
            )
            AND ab.balance_date = (
                SELECT MAX(ab2.balance_date)
                FROM account_balance ab2
                WHERE ab2.account_id = ab.account_id
            )
            """
        ).fetchone()[0]

        net_worth = cash + investments - liabilities

        return {
            "cash": cash,
            "investments": investments,
            "liabilities": liabilities,
            "net_worth": net_worth,
        }

    finally:
        connection.close()


# ============================================================
# ACCOUNT TYPES
# ============================================================

CASH_TYPES = ("Checking", "Savings", "Cash")

INVESTMENT_TYPES = (
    "401(k)",
    "403(b)",
    "Roth IRA",
    "Traditional IRA",
    "Other Retirement",
    "Brokerage",
    "Other Investment",
)

LIABILITY_TYPES = (
    "Credit Card",
    "Mortgage",
    "Student Loan",
    "Auto Loan",
    "Other Liability",
)

ACCOUNT_TYPES = CASH_TYPES + INVESTMENT_TYPES + LIABILITY_TYPES

# What counts as spending: anything that is not a transfer between
# your own accounts, not income and not money set aside for investing.
# Refunds reduce spending.
INCOME = "Income"
INVESTING = "Savings & Investing"
NOT_SPENDING = (INCOME, INVESTING)

_SPENDING = "t.is_transfer = 0 AND COALESCE(c.name, '') NOT IN ('Income', 'Savings & Investing')"
_INCOME = "t.is_transfer = 0 AND c.name = 'Income'"
_INVESTING = "t.is_transfer = 0 AND c.name = 'Savings & Investing'"


def _rows(sql, params=()):
    connection = get_connection()

    try:
        return [dict(row) for row in connection.execute(sql, params).fetchall()]

    finally:
        connection.close()


def _value(sql, params=()):
    connection = get_connection()

    try:
        row = connection.execute(sql, params).fetchone()
        return row[0] if row else None

    finally:
        connection.close()


# ============================================================
# MONTHS
# ============================================================

def month_bounds(month: str):
    """'2026-08' -> ('2026-08-01', '2026-09-01'); the end is exclusive."""

    year, mon = (int(part) for part in month.split("-"))
    start = date(year, mon, 1)
    end = date(year + (mon == 12), mon % 12 + 1, 1)
    return start.isoformat(), end.isoformat()


def shift_month(month: str, offset: int) -> str:
    year, mon = (int(part) for part in month.split("-"))
    index = year * 12 + (mon - 1) + offset
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def list_months():
    """Months that have transactions, newest first."""

    return [
        row["month"]
        for row in _rows(
            """
            SELECT DISTINCT strftime('%Y-%m', transaction_date) AS month
            FROM financial_transaction
            ORDER BY month DESC
            """
        )
    ]


def latest_month():
    months = list_months()
    return months[0] if months else date.today().strftime("%Y-%m")


def data_through():
    """
    The last date every regularly-used account has statements for.
    If the bank export ends on the 22nd and the card on the 24th, the
    numbers are only complete up to the 22nd.
    """

    value = _value(
        """
        SELECT MIN(last_date) FROM (
            SELECT MAX(transaction_date) AS last_date
            FROM financial_transaction
            GROUP BY account_id
            HAVING COUNT(*) >= 10
        )
        """
    )

    return date.fromisoformat(value) if value else None


def complete_months():
    """Months with full statement coverage, oldest first; used for 'usual' averages."""

    through = data_through()

    if through is None:
        return []

    complete = []

    for month in sorted(list_months()):
        last_day = date.fromisoformat(month_bounds(month)[1]) - timedelta(days=1)

        if last_day - timedelta(days=3) <= through:
            complete.append(month)

    return complete


# ============================================================
# NET WORTH HISTORY
# ============================================================

def get_net_worth_history(months: int = 24):
    """
    Month-end financial position. Each account contributes its most
    recent balance on or before the month end, so accounts updated on
    different days still add up correctly.
    """

    balances = _rows(
        """
        SELECT ab.account_id, ab.balance_date, ab.balance, a.account_type
        FROM account_balance ab
        JOIN account a ON a.id = ab.account_id
        ORDER BY ab.balance_date
        """
    )

    if not balances:
        return []

    first = balances[0]["balance_date"][:7]
    last = max(balances[-1]["balance_date"][:7], date.today().strftime("%Y-%m"))

    month_list = []
    month = first

    while month <= last:
        month_list.append(month)
        month = shift_month(month, 1)

    month_list = month_list[-months:]
    result = []

    for month in month_list:
        cutoff = month_bounds(month)[1]
        latest = {}

        for row in balances:
            if row["balance_date"] < cutoff:
                latest[row["account_id"]] = row

        cash = sum(r["balance"] for r in latest.values() if r["account_type"] in CASH_TYPES)
        investments = sum(r["balance"] for r in latest.values() if r["account_type"] in INVESTMENT_TYPES)
        liabilities = sum(abs(r["balance"]) for r in latest.values() if r["account_type"] in LIABILITY_TYPES)

        result.append(
            {
                "date": month,
                "cash": cash,
                "investments": investments,
                "liabilities": liabilities,
                "net_worth": cash + investments - liabilities,
            }
        )

    return result


# ============================================================
# MONTHLY CASH FLOW
# ============================================================

def get_monthly_cash_flow(months: int = None):
    """
    Monthly income, spending, money moved into investments and what was
    left over (income - spending), oldest first. Transfers between your
    own accounts are left out.
    """

    rows = _rows(
        f"""
        SELECT
            strftime('%Y-%m', t.transaction_date) AS month,
            COALESCE(SUM(CASE WHEN {_INCOME} THEN t.amount END), 0) AS income,
            COALESCE(SUM(CASE WHEN {_SPENDING} THEN -t.amount END), 0) AS expenses,
            COALESCE(SUM(CASE WHEN {_INVESTING} THEN -t.amount END), 0) AS invested
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        GROUP BY month
        ORDER BY month
        """
    )

    for row in rows:
        row["net_cash_flow"] = row["income"] - row["expenses"]

    return rows[-months:] if months else rows


# ============================================================
# SPENDING
# ============================================================

def get_spending_by_category(start: str = None, end: str = None):
    """Spending per category between start (inclusive) and end (exclusive)."""

    rows = _rows(
        f"""
        SELECT
            c.id AS category_id,
            COALESCE(c.name, 'Uncategorized') AS category,
            SUM(-t.amount) AS spending
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING}
          AND t.transaction_date >= COALESCE(?, '0000')
          AND t.transaction_date < COALESCE(?, '9999')
        GROUP BY c.id, c.name
        ORDER BY spending DESC
        """,
        (start, end),
    )

    return [row for row in rows if row["spending"] > 0.005]


def get_category_averages(before_month: str, months: int = 3):
    """Average monthly spending per category over the `months` full months before `before_month`."""

    start = month_bounds(shift_month(before_month, -months))[0]
    end = month_bounds(before_month)[0]

    active_months = _value(
        """
        SELECT COUNT(DISTINCT strftime('%Y-%m', transaction_date))
        FROM financial_transaction
        WHERE transaction_date >= ? AND transaction_date < ?
        """,
        (start, end),
    ) or 0

    if not active_months:
        return {}

    return {
        row["category"]: row["spending"] / active_months
        for row in get_spending_by_category(start, end)
    }


def get_top_merchants(start: str = None, end: str = None, limit: int = 8):
    return _rows(
        f"""
        SELECT
            COALESCE(t.merchant, t.description) AS merchant,
            COUNT(*) AS visits,
            SUM(-t.amount) AS spending
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING}
          AND t.transaction_date >= COALESCE(?, '0000')
          AND t.transaction_date < COALESCE(?, '9999')
        GROUP BY COALESCE(t.merchant, t.description)
        HAVING spending > 0
        ORDER BY spending DESC
        LIMIT ?
        """,
        (start, end, limit),
    )


def get_recurring_charges():
    """
    Charges from the same merchant for about the same amount in at least
    three different months of the last six: subscriptions, memberships,
    bills. These are the easiest savings to find.
    """

    newest = _value("SELECT MAX(transaction_date) FROM financial_transaction")

    if not newest:
        return []

    since = month_bounds(shift_month(newest[:7], -5))[0]

    rows = _rows(
        f"""
        SELECT COALESCE(t.merchant, t.description) AS merchant,
               c.name AS category,
               t.transaction_date, -t.amount AS amount
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING} AND t.amount < 0 AND t.transaction_date >= ?
        ORDER BY t.transaction_date
        """,
        (since,),
    )

    by_merchant = {}

    for row in rows:
        by_merchant.setdefault(row["merchant"], []).append(row)

    recurring = []

    for merchant, charges in by_merchant.items():
        months = {c["transaction_date"][:7] for c in charges}

        if len(months) < 3:
            continue

        amounts = sorted(c["amount"] for c in charges)
        typical = amounts[len(amounts) // 2]
        steady = [a for a in amounts if abs(a - typical) <= max(2.0, typical * 0.15)]

        # Mostly the same price, and roughly once a month.
        if len(steady) < 3 or len(steady) < len(charges) * 0.7 or len(charges) > len(months) * 2:
            continue

        recurring.append(
            {
                "merchant": merchant,
                "category": charges[-1]["category"] or "Uncategorized",
                "amount": typical,
                "months": len(months),
                "last_date": charges[-1]["transaction_date"],
                "yearly": typical * 12,
            }
        )

    return sorted(recurring, key=lambda r: -r["amount"])


# ============================================================
# TRANSACTIONS
# ============================================================

def get_transactions(start=None, end=None, search="", category_id=None, uncategorized=False, limit=1000):
    clauses = ["t.transaction_date >= COALESCE(?, '0000')", "t.transaction_date < COALESCE(?, '9999')"]
    params = [start, end]

    if search:
        clauses.append("(t.description LIKE ? OR t.merchant LIKE ?)")
        params += [f"%{search}%", f"%{search}%"]

    if category_id:
        clauses.append("t.category_id = ?")
        params.append(category_id)

    if uncategorized:
        clauses.append("t.category_id IS NULL AND t.is_transfer = 0")

    params.append(limit)

    return _rows(
        f"""
        SELECT
            t.id, t.transaction_date, t.amount, t.description, t.merchant,
            t.is_transfer, t.category_id, t.category_locked, t.necessity,
            c.name AS category,
            a.name AS account
        FROM financial_transaction t
        JOIN account a ON a.id = t.account_id
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {' AND '.join(clauses)}
        ORDER BY t.transaction_date DESC, t.id DESC
        LIMIT ?
        """,
        params,
    )


def get_uncategorized_count():
    return _value(
        "SELECT COUNT(*) FROM financial_transaction WHERE category_id IS NULL AND is_transfer = 0"
    ) or 0


def get_transaction_count():
    return _value("SELECT COUNT(*) FROM financial_transaction") or 0


def set_transaction_category(transaction_ids, category_id, is_transfer=False):
    """Set a category by hand. Hand-set categories are never overwritten by rules."""

    connection = get_connection()

    try:
        connection.executemany(
            """
            UPDATE financial_transaction
            SET category_id = ?, is_transfer = ?, category_locked = 1
            WHERE id = ?
            """,
            [(None if is_transfer else category_id, int(is_transfer), tid) for tid in transaction_ids],
        )
        connection.commit()

    finally:
        connection.close()


# ============================================================
# CATEGORIES & RULES
# ============================================================

def get_categories(include_income: bool = True):
    rows = _rows("SELECT id, name FROM transaction_category WHERE is_active = 1 ORDER BY name")

    if not include_income:
        rows = [r for r in rows if r["name"] != "Income"]

    return rows


def get_rules():
    return _rows(
        """
        SELECT r.id, r.pattern, c.name AS category
        FROM category_rule r
        JOIN transaction_category c ON c.id = r.category_id
        ORDER BY r.pattern
        """
    )


def add_rule(pattern: str, category_id: int) -> int:
    """Save a merchant rule and re-categorize existing transactions. Returns how many changed."""

    from imports.categorize import apply_rules

    pattern = pattern.strip().upper()

    if not pattern:
        return 0

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO category_rule (pattern, category_id) VALUES (?, ?)
            ON CONFLICT(pattern) DO UPDATE SET category_id = excluded.category_id
            """,
            (pattern, category_id),
        )
        changed = apply_rules(connection)
        connection.commit()
        return changed

    finally:
        connection.close()


def delete_rule(rule_id: int):
    connection = get_connection()

    try:
        connection.execute("DELETE FROM category_rule WHERE id = ?", (rule_id,))
        connection.commit()

    finally:
        connection.close()


def reapply_rules() -> int:
    from imports.categorize import apply_rules

    connection = get_connection()

    try:
        changed = apply_rules(connection)
        connection.commit()
        return changed

    finally:
        connection.close()


# ============================================================
# BUDGET
# ============================================================

def get_budget_status(month: str):
    """
    For every spending category: this month's budget, what has been spent
    so far, and the average of the previous three months for comparison.
    """

    start, end = month_bounds(month)
    actual = {row["category"]: row["spending"] for row in get_spending_by_category(start, end)}
    averages = get_category_averages(month, 3)

    rows = _rows(
        """
        SELECT c.id AS category_id, c.name AS category, b.monthly_amount AS budget
        FROM transaction_category c
        LEFT JOIN budget b ON b.category_id = c.id
        WHERE c.is_active = 1 AND c.name NOT IN ('Income', 'Savings & Investing')
        ORDER BY c.name
        """
    )

    for row in rows:
        row["budget"] = row["budget"] or 0
        row["spent"] = actual.get(row["category"], 0)
        row["average"] = averages.get(row["category"], 0)

    if actual.get("Uncategorized"):
        rows.append(
            {
                "category_id": None,
                "category": "Uncategorized",
                "budget": 0,
                "spent": actual["Uncategorized"],
                "average": averages.get("Uncategorized", 0),
            }
        )

    return rows


def set_budget(category_id: int, amount: float):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO budget (category_id, monthly_amount) VALUES (?, ?)
            ON CONFLICT(category_id) DO UPDATE SET monthly_amount = excluded.monthly_amount
            """,
            (category_id, amount),
        )
        connection.commit()

    finally:
        connection.close()


# ============================================================
# ACCOUNTS
# ============================================================

def get_accounts():
    return _rows(
        """
        SELECT
            a.id, a.name, a.account_type, a.institution,
            (SELECT balance FROM account_balance ab WHERE ab.account_id = a.id
             ORDER BY balance_date DESC LIMIT 1) AS balance,
            (SELECT MAX(balance_date) FROM account_balance ab WHERE ab.account_id = a.id) AS balance_date,
            (SELECT COUNT(*) FROM financial_transaction t WHERE t.account_id = a.id) AS transactions
        FROM account a
        WHERE a.is_active = 1
        ORDER BY a.account_type, a.name
        """
    )


def add_account(name: str, account_type: str, institution: str = "manual") -> int:
    connection = get_connection()

    try:
        household_id = connection.execute("SELECT id FROM household ORDER BY id LIMIT 1").fetchone()["id"]
        account_id = connection.execute(
            """
            INSERT INTO account (household_id, name, account_type, institution, account_mask)
            VALUES (?, ?, ?, ?, ?)
            """,
            (household_id, name, account_type, institution, name),
        ).lastrowid
        connection.commit()
        return account_id

    finally:
        connection.close()


def update_account(account_id: int, name: str = None, account_type: str = None):
    connection = get_connection()

    try:
        if name:
            connection.execute("UPDATE account SET name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (name, account_id))

        if account_type:
            connection.execute("UPDATE account SET account_type = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (account_type, account_id))

        connection.commit()

    finally:
        connection.close()


def record_balance(account_id: int, balance: float, balance_date: str = None):
    """Record a balance by hand. For cards and loans, enter what you owe as a positive number."""

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO account_balance (account_id, balance_date, balance, source)
            VALUES (?, ?, ?, 'manual')
            ON CONFLICT(account_id, balance_date) DO UPDATE SET
                balance = excluded.balance, source = excluded.source
            """,
            (account_id, balance_date or date.today().isoformat(), balance),
        )
        connection.commit()

    finally:
        connection.close()


# ============================================================
# INSIGHTS
# ============================================================

def get_insights(month: str = None):
    """
    Plain-language notes about spending, most useful first. Each is a
    dict with "text" and "tone" ("good", "warn" or "info").
    """

    month = month or latest_month()
    notes = []

    start, end = month_bounds(month)
    budgets = get_budget_status(month)
    today = date.today()

    # Pace for the month in progress.
    if month == today.strftime("%Y-%m"):
        spent = sum(row["spent"] for row in budgets)
        days_in_month = (date.fromisoformat(end) - date.fromisoformat(start)).days
        elapsed = max(1, today.day)
        projected = spent / elapsed * days_in_month
        planned = sum(row["budget"] for row in budgets)

        if planned and projected > planned * 1.05:
            notes.append({
                "tone": "warn",
                "text": f"At this pace you'll spend about {_money(projected)} this month, "
                        f"{_money(projected - planned)} over your {_money(planned)} budget.",
            })
        elif planned and spent:
            notes.append({
                "tone": "good",
                "text": f"On pace for about {_money(projected)} this month, inside your {_money(planned)} budget.",
            })

    over = sorted(
        (row for row in budgets if row["budget"] and row["spent"] > row["budget"]),
        key=lambda row: row["budget"] - row["spent"],
    )

    for row in over[:2]:
        notes.append({
            "tone": "warn",
            "text": f"{row['category']} is {_money(row['spent'] - row['budget'])} over budget "
                    f"({_money(row['spent'])} of {_money(row['budget'])}).",
        })

    jumps = sorted(
        (
            row for row in budgets
            if row["average"] >= 25 and row["spent"] > row["average"] * 1.2 and row["spent"] - row["average"] >= 25
        ),
        key=lambda row: row["average"] - row["spent"],
    )

    for row in jumps[:2]:
        if row in over[:2]:
            continue

        percent = (row["spent"] / row["average"] - 1) * 100
        notes.append({
            "tone": "warn",
            "text": f"{row['category']} is running {percent:.0f}% above your usual "
                    f"({_money(row['spent'])} vs about {_money(row['average'])} a month).",
        })

    recurring = get_recurring_charges()

    if recurring:
        monthly = sum(r["amount"] for r in recurring)
        notes.append({
            "tone": "info",
            "text": f"{len(recurring)} recurring charges add up to {_money(monthly)} a month "
                    f"({_money(monthly * 12)} a year). Cancel the ones you don't use.",
        })

    fees = _value(
        """
        SELECT SUM(-t.amount)
        FROM financial_transaction t
        JOIN transaction_category c ON c.id = t.category_id
        WHERE c.name = 'Fees & Interest' AND t.transaction_date >= ?
        """,
        ((today - timedelta(days=90)).isoformat(),),
    ) or 0

    if fees > 1:
        notes.append({
            "tone": "warn",
            "text": f"You paid {_money(fees)} in interest and fees in the last 90 days. "
                    f"Paying the card in full each month stops this.",
        })

    complete = set(complete_months())
    flow = [row for row in get_monthly_cash_flow() if row["month"] in complete]

    if flow and flow[-1]["income"] > 0:
        last = flow[-1]
        rate = last["net_cash_flow"] / last["income"]
        tone = "good" if rate >= 0.15 else "warn" if rate < 0 else "info"
        notes.append({
            "tone": tone,
            "text": f"In {_month_name(last['month'])} you kept {rate:.0%} of what you earned "
                    f"({_money(last['net_cash_flow'])}). 15-20% or more is a healthy target.",
        })

    uncategorized = get_uncategorized_count()

    if uncategorized:
        notes.append({
            "tone": "info",
            "text": f"{uncategorized} transaction{'s have' if uncategorized != 1 else ' has'} no category yet. "
                    f"Sorting them makes these notes sharper.",
        })

    return notes


def _money(value):
    return f"${value:,.0f}"


def _month_name(month):
    year, mon = (int(part) for part in month.split("-"))
    return date(year, mon, 1).strftime("%B")


# ============================================================
# FINANCIAL GOALS
# ============================================================

def get_financial_goals():
    """Active goals with how much has been saved towards each."""

    return _rows(
        """
        SELECT
            g.id, g.name, g.goal_type, g.target_amount, g.target_date,
            g.starting_amount, g.priority,
            g.starting_amount + COALESCE(
                (SELECT SUM(amount) FROM goal_contribution gc WHERE gc.goal_id = g.id), 0
            ) AS saved
        FROM financial_goal g
        WHERE g.is_active = 1
        ORDER BY g.priority DESC, g.target_date
        """
    )


def add_goal(name: str, target_amount: float, target_date: str = None, saved: float = 0, goal_type: str = "savings"):
    connection = get_connection()

    try:
        household_id = connection.execute("SELECT id FROM household ORDER BY id LIMIT 1").fetchone()["id"]
        connection.execute(
            """
            INSERT INTO financial_goal (
                household_id, owner_scope, name, goal_type, target_amount, target_date, starting_amount
            )
            VALUES (?, 'household', ?, ?, ?, ?, ?)
            """,
            (household_id, name, goal_type, target_amount, target_date, saved),
        )
        connection.commit()

    finally:
        connection.close()


def add_goal_contribution(goal_id: int, amount: float, notes: str = None):
    connection = get_connection()

    try:
        connection.execute(
            "INSERT INTO goal_contribution (goal_id, contribution_date, amount, notes) VALUES (?, ?, ?, ?)",
            (goal_id, date.today().isoformat(), amount, notes),
        )
        connection.commit()

    finally:
        connection.close()


def delete_goal(goal_id: int):
    connection = get_connection()

    try:
        connection.execute("UPDATE financial_goal SET is_active = 0 WHERE id = ?", (goal_id,))
        connection.commit()

    finally:
        connection.close()


# ============================================================
# CURRENT ACCOUNT BALANCES
# ============================================================

def get_current_account_balances():
    """
    Return the latest balance for every account.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                a.id,
                a.name,
                a.account_type,
                a.institution,
                a.currency,
                ab.balance,
                ab.balance_date

            FROM account a

            JOIN account_balance ab
                ON ab.account_id = a.id

            WHERE ab.balance_date = (
                SELECT MAX(ab2.balance_date)
                FROM account_balance ab2
                WHERE ab2.account_id = a.id
            )

            ORDER BY a.name
            """
        ).fetchall()

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "account_type": row["account_type"],
                "institution": row["institution"],
                "currency": row["currency"],
                "balance": row["balance"],
                "balance_date": row["balance_date"],
            }
            for row in rows
        ]

    finally:
        connection.close()


# ============================================================
# INVESTMENT HOLDINGS
# ============================================================

def get_investment_holdings():
    """
    Return investment holdings and their current stored
    position information.

    Market value is intentionally not calculated here because
    the current schema does not yet contain security prices.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                h.id,
                h.account_id,
                a.name AS account_name,
                a.institution,

                h.security_id,
                s.symbol,
                s.name AS security_name,
                s.security_type,

                h.quantity,
                h.average_cost,
                h.as_of_date

            FROM holding h

            JOIN account a
                ON a.id = h.account_id

            JOIN security s
                ON s.id = h.security_id

            ORDER BY
                a.name,
                s.name
            """
        ).fetchall()

        return [
            {
                "id": row["id"],
                "account_id": row["account_id"],
                "account_name": row["account_name"],
                "institution": row["institution"],
                "security_id": row["security_id"],
                "symbol": row["symbol"],
                "security_name": row["security_name"],
                "security_type": row["security_type"],
                "quantity": row["quantity"],
                "average_cost": row["average_cost"],
                "as_of_date": row["as_of_date"],
            }
            for row in rows
        ]

    finally:
        connection.close()


# ============================================================
# INVESTMENT COST BASIS
# ============================================================

def get_investment_cost_basis():
    """
    Return aggregated investment cost basis.

    This is based on quantity * average_cost.

    It is NOT market value.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                s.id AS security_id,
                s.symbol,
                s.name AS security_name,

                SUM(
                    h.quantity
                ) AS quantity,

                SUM(
                    h.quantity * COALESCE(
                        h.average_cost,
                        0
                    )
                ) AS cost_basis

            FROM holding h

            JOIN security s
                ON s.id = h.security_id

            GROUP BY
                s.id,
                s.symbol,
                s.name

            ORDER BY cost_basis DESC
            """
        ).fetchall()

        return [
            {
                "security_id": row["security_id"],
                "symbol": row["symbol"],
                "security_name": row["security_name"],
                "quantity": row["quantity"],
                "cost_basis": row["cost_basis"],
            }
            for row in rows
        ]

    finally:
        connection.close()


# ============================================================
# NEEDS VS WANTS (Flashcards)
# ============================================================

NECESSITY_LABELS = {"need": "Necessary", "want": "Unnecessary"}


def get_unsorted_spending(exclude_ids=(), limit=1):
    """
    Purchases not yet marked necessary / unnecessary, newest first, with
    how many other unsorted purchases share the same merchant.
    """

    exclude_ids = list(exclude_ids)
    # "NOT IN (NULL)" would match nothing, so leave the clause out when empty.
    skip = f"AND t.id NOT IN ({','.join('?' * len(exclude_ids))})" if exclude_ids else ""

    return _rows(
        f"""
        SELECT
            t.id, t.transaction_date, t.amount, t.description,
            COALESCE(t.merchant, t.description) AS merchant,
            COALESCE(c.name, 'Uncategorized') AS category,
            a.name AS account,
            (
                SELECT COUNT(*) FROM financial_transaction o
                LEFT JOIN transaction_category oc ON oc.id = o.category_id
                WHERE COALESCE(o.merchant, o.description) = COALESCE(t.merchant, t.description)
                  AND o.necessity IS NULL AND o.id <> t.id
                  AND o.is_transfer = 0
                  AND COALESCE(oc.name, '') NOT IN ('Income', 'Savings & Investing')
            ) AS same_merchant
        FROM financial_transaction t
        JOIN account a ON a.id = t.account_id
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING} AND t.amount < 0 AND t.necessity IS NULL
          {skip}
        ORDER BY t.transaction_date DESC, t.id DESC
        LIMIT ?
        """,
        exclude_ids + [limit],
    )


def count_unsorted_spending():
    return _value(
        f"""
        SELECT COUNT(*) FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING} AND t.amount < 0 AND t.necessity IS NULL
        """
    ) or 0


def count_sorted_spending():
    return _value(
        f"""
        SELECT COUNT(*) FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING} AND t.amount < 0 AND t.necessity IS NOT NULL
        """
    ) or 0


def set_necessity(transaction_ids, necessity, whole_merchant=None):
    """
    Mark transactions as 'need' or 'want' (None clears it).

    whole_merchant: also mark every other unsorted purchase from that
    merchant, and remember the choice for future imports.

    Returns an undo record for undo_necessity().
    """

    connection = get_connection()

    try:
        ids = list(transaction_ids)

        if whole_merchant:
            ids += [
                row["id"]
                for row in connection.execute(
                    f"""
                    SELECT t.id FROM financial_transaction t
                    LEFT JOIN transaction_category c ON c.id = t.category_id
                    WHERE COALESCE(t.merchant, t.description) = ?
                      AND t.necessity IS NULL AND {_SPENDING}
                    """,
                    (whole_merchant,),
                )
                if row["id"] not in ids
            ]

        previous = [
            (row["id"], row["necessity"])
            for row in connection.execute(
                f"SELECT id, necessity FROM financial_transaction WHERE id IN ({','.join('?' * len(ids)) or 'NULL'})",
                ids,
            )
        ]

        connection.executemany(
            "UPDATE financial_transaction SET necessity = ? WHERE id = ?",
            [(necessity, tid) for tid in ids],
        )

        rule_before = None

        if whole_merchant:
            row = connection.execute(
                "SELECT necessity FROM necessity_rule WHERE merchant = ?", (whole_merchant,)
            ).fetchone()
            rule_before = row["necessity"] if row else None

            connection.execute(
                """
                INSERT INTO necessity_rule (merchant, necessity) VALUES (?, ?)
                ON CONFLICT(merchant) DO UPDATE SET necessity = excluded.necessity
                """,
                (whole_merchant, necessity),
            )

        connection.commit()

        return {
            "previous": previous,
            "merchant": whole_merchant,
            "rule_before": rule_before,
            "necessity": necessity,
            "count": len(ids),
        }

    finally:
        connection.close()


def undo_necessity(record):
    """Put transactions (and the merchant rule) back exactly as they were."""

    connection = get_connection()

    try:
        connection.executemany(
            "UPDATE financial_transaction SET necessity = ? WHERE id = ?",
            [(value, tid) for tid, value in record["previous"]],
        )

        if record.get("merchant"):
            if record.get("rule_before"):
                connection.execute(
                    "UPDATE necessity_rule SET necessity = ? WHERE merchant = ?",
                    (record["rule_before"], record["merchant"]),
                )
            else:
                connection.execute("DELETE FROM necessity_rule WHERE merchant = ?", (record["merchant"],))

        connection.commit()

    finally:
        connection.close()


def get_necessity_summary(start=None, end=None):
    """Spending split into need / want / not sorted for a period."""

    rows = _rows(
        f"""
        SELECT COALESCE(t.necessity, 'unsorted') AS kind, SUM(-t.amount) AS spending
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING}
          AND t.transaction_date >= COALESCE(?, '0000')
          AND t.transaction_date < COALESCE(?, '9999')
        GROUP BY kind
        """,
        (start, end),
    )

    summary = {"need": 0.0, "want": 0.0, "unsorted": 0.0}

    for row in rows:
        summary[row["kind"]] = row["spending"] or 0.0

    return summary


def get_top_wants(start=None, end=None, limit=6):
    return _rows(
        f"""
        SELECT COALESCE(t.merchant, t.description) AS merchant,
               COUNT(*) AS visits, SUM(-t.amount) AS spending
        FROM financial_transaction t
        LEFT JOIN transaction_category c ON c.id = t.category_id
        WHERE {_SPENDING} AND t.necessity = 'want'
          AND t.transaction_date >= COALESCE(?, '0000')
          AND t.transaction_date < COALESCE(?, '9999')
        GROUP BY COALESCE(t.merchant, t.description)
        HAVING spending > 0
        ORDER BY spending DESC
        LIMIT ?
        """,
        (start, end, limit),
    )

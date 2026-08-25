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
            SELECT COALESCE(SUM(ab.balance), 0)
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
# NET WORTH HISTORY
# ============================================================

def get_net_worth_history():
    """
    Return historical financial position by balance date.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                ab.balance_date,

                SUM(
                    CASE
                        WHEN a.account_type IN (
                            'Checking',
                            'Savings',
                            'Cash'
                        )
                        THEN ab.balance
                        ELSE 0
                    END
                ) AS cash,

                SUM(
                    CASE
                        WHEN a.account_type IN (
                            '401(k)',
                            '403(b)',
                            'Roth IRA',
                            'Traditional IRA',
                            'Other Retirement',
                            'Brokerage',
                            'Other Investment'
                        )
                        THEN ab.balance
                        ELSE 0
                    END
                ) AS investments,

                SUM(
                    CASE
                        WHEN a.account_type IN (
                            'Credit Card',
                            'Mortgage',
                            'Student Loan',
                            'Auto Loan',
                            'Other Liability'
                        )
                        THEN ab.balance
                        ELSE 0
                    END
                ) AS liabilities

            FROM account_balance ab

            JOIN account a
                ON a.id = ab.account_id

            GROUP BY ab.balance_date

            ORDER BY ab.balance_date
            """
        ).fetchall()

        result = []

        for row in rows:
            cash = row["cash"] or 0
            investments = row["investments"] or 0
            liabilities = row["liabilities"] or 0

            result.append(
                {
                    "date": row["balance_date"],
                    "cash": cash,
                    "investments": investments,
                    "liabilities": liabilities,
                    "net_worth": (
                        cash
                        + investments
                        - liabilities
                    ),
                }
            )

        return result

    finally:
        connection.close()


# ============================================================
# MONTHLY CASH FLOW
# ============================================================

def get_monthly_cash_flow():
    """
    Return monthly income, expenses, and net cash flow.

    Amount convention:
        Positive = inflow
        Negative = outflow
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                strftime(
                    '%Y-%m',
                    transaction_date
                ) AS month,

                COALESCE(
                    SUM(
                        CASE
                            WHEN amount > 0
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS income,

                COALESCE(
                    SUM(
                        CASE
                            WHEN amount < 0
                            THEN ABS(amount)
                            ELSE 0
                        END
                    ),
                    0
                ) AS expenses,

                COALESCE(
                    SUM(amount),
                    0
                ) AS net_cash_flow

            FROM financial_transaction

            WHERE is_transfer = 0

            GROUP BY month

            ORDER BY month
            """
        ).fetchall()

        return [
            {
                "month": row["month"],
                "income": row["income"],
                "expenses": row["expenses"],
                "net_cash_flow": row["net_cash_flow"],
            }
            for row in rows
        ]

    finally:
        connection.close()


# ============================================================
# SPENDING BY CATEGORY
# ============================================================

def get_spending_by_category():
    """
    Return spending grouped by transaction category.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                COALESCE(
                    tc.name,
                    'Uncategorized'
                ) AS category,

                COALESCE(
                    SUM(ABS(ft.amount)),
                    0
                ) AS spending

            FROM financial_transaction ft

            LEFT JOIN transaction_category tc
                ON tc.id = ft.category_id

            WHERE ft.amount < 0
              AND ft.is_transfer = 0

            GROUP BY
                ft.category_id,
                tc.name

            ORDER BY spending DESC
            """
        ).fetchall()

        return [
            {
                "category": row["category"],
                "spending": row["spending"],
            }
            for row in rows
        ]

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
# FINANCIAL GOALS
# ============================================================

def get_financial_goals():
    """
    Return active financial goals.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                name,
                goal_type,
                target_amount,
                target_date,
                starting_amount,
                priority

            FROM financial_goal

            WHERE is_active = 1

            ORDER BY
                priority DESC,
                target_date
            """
        ).fetchall()

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "goal_type": row["goal_type"],
                "target_amount": row["target_amount"],
                "target_date": row["target_date"],
                "starting_amount": row["starting_amount"],
                "priority": row["priority"],
            }
            for row in rows
        ]

    finally:
        connection.close()
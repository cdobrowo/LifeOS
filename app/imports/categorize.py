"""
Turning raw bank and card descriptions into merchants, categories and
transfer flags.

Priority when choosing a category:
    1. A category the user set by hand (never overwritten)
    2. The user's merchant rules
    3. The category the bank or card issuer supplied
    4. "Income" for money in, otherwise left uncategorized
"""

import re


# Moving money between your own accounts is neither income nor spending.
# Kept specific on purpose: a generic word like "AUTOPAY" would also hide
# real bills such as "ELECTRIC CO AUTOPAY".
TRANSFER_PATTERNS = (
    r"\bTRANSFER\b",
    r"\bXFER\b",
    r"CREDIT CARD PAYMENT",
    r"CAPITAL ONE.*\b(PYMT|PMT|PAYMENT|CRCARDPMT)\b",
    r"PAYMENT THANK YOU",
    r"\bCRCARDPMT\b",
    r"CARDMEMBER SERV",
)

TRANSFER_SOURCE_CATEGORIES = {
    "TRANSFER",
    "PAYMENT/CREDIT",
    "PAYMENT",
    "CREDIT CARD PAYMENT",
}

# Categories supplied by banks / Capital One -> LifeOS categories.
SOURCE_CATEGORY_MAP = {
    "DINING": "Restaurants",
    "RESTAURANT": "Restaurants",
    "RESTAURANTS": "Restaurants",
    "GROCERY": "Groceries",
    "GROCERIES": "Groceries",
    "SUPERMARKETS": "Groceries",
    "GAS/AUTOMOTIVE": "Transportation",
    "GAS": "Transportation",
    "CAR RENTAL": "Travel",
    "AIRFARE": "Travel",
    "LODGING": "Travel",
    "OTHER TRAVEL": "Travel",
    "MERCHANDISE": "Shopping",
    "SHOPPING": "Shopping",
    "ENTERTAINMENT": "Entertainment",
    "HEALTH CARE": "Health",
    "HEALTHCARE": "Health",
    "PHONE/CABLE": "Utilities",
    "INTERNET": "Utilities",
    "UTILITIES": "Utilities",
    "INSURANCE": "Housing",
    "CASH": "Cash & ATM",
    "BUY": "Savings & Investing",
    "FEE/INTEREST CHARGE": "Fees & Interest",
    "ATM FEE": "Fees & Interest",
    "FEES": "Fees & Interest",
    "PROFESSIONAL SERVICES": "Personal",
    "OTHER SERVICES": "Personal",
    "DIVIDEND & CAP GAINS": "Income",
    "PAYCHECK": "Income",
    "INCOME": "Income",
}

_NOISE_PREFIXES = (
    "POS PURCHASE",
    "POS DEBIT",
    "POS",
    "DEBIT CARD PURCHASE",
    "DEBIT PURCHASE",
    "PURCHASE AUTHORIZED ON",
    "RECURRING PAYMENT",
    "ACH DEBIT",
    "ACH CREDIT",
    "CHECKCARD",
    "SQ *",
    "TST*",
    "TST *",
    "PAYPAL *",
    "PP*",
)


def is_transfer(description: str, original_category: str = "") -> bool:
    text = (description or "").upper()
    source = (original_category or "").strip().upper()

    if source in TRANSFER_SOURCE_CATEGORIES:
        return True

    return any(re.search(pattern, text) for pattern in TRANSFER_PATTERNS)


def normalize_merchant(description: str) -> str:
    """'SQ *BLUE BOTTLE #123 OAKLAND CA' -> 'Blue Bottle Oakland'."""

    text = (description or "").upper().strip()

    changed = True

    while changed:
        changed = False

        for prefix in _NOISE_PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix):].strip(" *-#:")
                changed = True

    # Drop dates, reference numbers, store numbers and card fragments.
    text = re.sub(r"\S*\d\S*", " ", text)
    text = re.sub(r"[#*]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    words = [w for w in text.split(" ") if len(w) > 1 or w.isalpha()]

    # A trailing two-letter US state code adds nothing.
    if len(words) > 2 and len(words[-1]) == 2:
        words = words[:-1]

    merchant = " ".join(word.capitalize() for word in words[:3])
    return merchant or (description or "").strip()[:40]


def categorize(description: str, original_category: str, amount: float, rules, is_credit_card: bool) -> str | None:
    """
    rules: iterable of (pattern, category_name), longest patterns first so
    that "AMAZON PRIME" beats "AMAZON".
    """

    # Rules may be written against the raw text or the cleaned-up merchant
    # name (rules saved from the Spending page use the merchant name).
    text = f"{(description or '').upper()} | {normalize_merchant(description).upper()}"

    for pattern, category in rules:
        if pattern.upper() in text:
            return category

    mapped = SOURCE_CATEGORY_MAP.get((original_category or "").strip().upper())

    if mapped:
        return mapped

    if amount > 0 and not is_credit_card:
        return "Income"

    return None


def load_rules(connection):
    rows = connection.execute(
        """
        SELECT r.pattern, c.name
        FROM category_rule r
        JOIN transaction_category c ON c.id = r.category_id
        """
    ).fetchall()

    return sorted(((row[0], row[1]) for row in rows), key=lambda item: -len(item[0]))


def apply_rules(connection) -> int:
    """
    Re-categorize every transaction the user has not set by hand.
    Returns how many transactions changed category.
    """

    rules = load_rules(connection)
    categories = {
        row["name"]: row["id"]
        for row in connection.execute("SELECT id, name FROM transaction_category")
    }

    rows = connection.execute(
        """
        SELECT t.id, t.description, t.original_category, t.amount, t.category_id, a.account_type
        FROM financial_transaction t
        JOIN account a ON a.id = t.account_id
        WHERE t.category_locked = 0 AND t.is_transfer = 0
        """
    ).fetchall()

    changed = 0

    for row in rows:
        name = categorize(
            row["description"],
            row["original_category"],
            row["amount"],
            rules,
            row["account_type"] == "Credit Card",
        )
        category_id = categories.get(name)

        if category_id != row["category_id"]:
            connection.execute(
                "UPDATE financial_transaction SET category_id = ? WHERE id = ?",
                (category_id, row["id"]),
            )
            changed += 1

    return changed

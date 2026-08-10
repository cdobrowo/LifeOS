# LifeOS Financial Database Schema

## Purpose

The LifeOS financial database stores the information necessary to represent personal and household finances, track historical financial position, evaluate goals, and perform financial forecasts.

The schema must support:

* Individual finances
* Household finances
* Individual and joint accounts
* Cash
* Investments
* Liabilities
* Transactions
* Historical balances
* Financial goals
* Forecast scenarios
* Portfolio holdings
* Household aggregation
* Individual aggregation

The database is local to the LifeOS installation.

---

# Design Principles

## 1. Identity is separate from financial ownership

People have stable internal identifiers.

Financial accounts reference ownership through relationships rather than hardcoding a person's identity into the account.

---

## 2. Current balances and historical balances are separate concepts

An account has a current balance.

Historical balance snapshots allow LifeOS to reconstruct financial position over time.

This allows the application to calculate:

* Net worth over time
* Investment growth
* Savings growth
* Historical cash flow
* Portfolio performance

---

## 3. Transactions are separate from balances

A transaction represents money moving into, out of, or between accounts.

A balance represents the account's value at a specific point in time.

LifeOS should not assume that every balance can be reconstructed perfectly from transactions.

---

## 4. Ownership must support joint accounts

An account may have one or multiple owners.

Ownership is represented separately from the account.

This prevents joint accounts from being double-counted in household calculations.

---

# Core Entities

The initial financial schema consists of:

```text
household
person

account
account_owner
account_balance

transaction

security
holding

financial_goal
goal_contribution

forecast_scenario
forecast_assumption
```

---

# Household

Represents the LifeOS household.

```text
household
----------------
id
name
created_at
updated_at
```

A LifeOS installation will normally contain one primary household.

The architecture should not prevent future support for multiple households.

---

# Person

Represents a person within the household.

```text
person
----------------
id
household_id
display_name
relationship
is_primary
created_at
updated_at
```

Example UI values:

```text
You
Partner
```

These are display labels only.

The database must use stable IDs.

---

# Account

Represents a financial account or financial asset/liability container.

```text
account
----------------
id
household_id
name
account_type
institution
currency
is_active
created_at
updated_at
```

## Account Types

Initial account types should include:

### Cash

* Checking
* Savings
* Cash

### Retirement

* 401(k)
* 403(b)
* Roth IRA
* Traditional IRA
* Other Retirement

### Investment

* Brokerage
* Other Investment

### Debt

* Credit Card
* Mortgage
* Student Loan
* Auto Loan
* Other Liability

### Other

* Other Asset
* Other Liability

The account type should be extensible rather than implemented as rigid application logic.

---

# Account Ownership

Represents the relationship between a person and an account.

```text
account_owner
----------------
account_id
person_id
ownership_percentage
```

Examples:

```text
Individual Checking

You
100%
```

or:

```text
Joint Checking

You
50%

Partner
50%
```

Ownership percentages should total 100% for accounts with explicitly allocated ownership.

---

# Account Balance

Stores historical account values.

```text
account_balance
----------------
id
account_id
balance_date
balance
source
created_at
```

Example:

```text
Checking
2026-08-01
$4,250
```

A later record might contain:

```text
Checking
2026-09-01
$5,100
```

This allows LifeOS to create historical balance charts.

---

# Transactions

Represents movement of money.

```text
transaction
----------------
id
account_id
transaction_date
amount
transaction_type
category_id
description
is_transfer
transfer_group_id
created_at
```

Positive amounts represent money entering an account.

Negative amounts represent money leaving an account.

---

# Transfers

Transfers between accounts should not be treated as income or expenses.

Example:

```text
Checking
-$1,000

Savings
+$1,000
```

The two transactions should share a:

```text
transfer_group_id
```

This allows LifeOS to recognize that the household did not gain $1,000 of income.

---

# Transaction Categories

Transaction categories should eventually be represented by their own table.

Examples:

```text
Income
    Salary
    Bonus
    Interest
    Other Income

Housing
    Rent
    Mortgage
    Utilities
    Maintenance

Transportation
    Fuel
    Insurance
    Maintenance
    Car Payment

Food
    Groceries
    Restaurants

Entertainment

Healthcare

Shopping

Travel

Investing

Debt

Other
```

Categories should be user-editable.

---

# Securities

Represents an investment that can be held in an investment account.

```text
security
----------------
id
symbol
name
security_type
```

Examples:

```text
AAPL
VOO
VTI
MSFT
```

Security information should not be considered personal data.

---

# Holdings

Represents ownership of a security within an account.

```text
holding
----------------
id
account_id
security_id
quantity
average_cost
as_of_date
```

Example:

```text
Brokerage
AAPL
25 shares
Average Cost: $182.40
```

Holdings should support historical snapshots in the future.

---

# Investment Value

LifeOS should distinguish between:

### Account value

The total value of the investment account.

### Holdings

The securities contained within the account.

### Market value

The current market value of those holdings.

This allows LifeOS to show:

```text
Brokerage
$24,800

AAPL
$8,200

VOO
$10,500

VTI
$6,100
```

---

# Financial Goals

Represents a financial objective.

```text
financial_goal
----------------
id
household_id
owner_scope
owner_person_id
name
goal_type
target_amount
target_date
starting_amount
priority
is_active
created_at
updated_at
```

Goals may be:

```text
Individual
Household
```

Examples:

```text
House
Car
Ring
Emergency Fund
Vacation
Retirement
```

---

# Goal Contributions

Tracks progress toward a goal.

```text
goal_contribution
----------------
id
goal_id
contribution_date
amount
source_account_id
notes
```

This allows LifeOS to distinguish:

```text
Target: $50,000

Current Progress: $18,000
```

from simply storing a manually entered percentage.

---

# Forecast Scenarios

A forecast is a hypothetical model of future financial conditions.

```text
forecast_scenario
----------------
id
household_id
owner_scope
owner_person_id
name
description
created_at
updated_at
```

Examples:

```text
Current Plan
Invest $500 More Per Month
Buy House in 2029
Retire at 58
Retire at 62
```

---

# Forecast Assumptions

Stores the variables used by a forecast.

```text
forecast_assumption
----------------
id
scenario_id
assumption_type
value
unit
```

Potential assumptions include:

```text
Annual Income
Annual Income Growth
Monthly Savings
Monthly Investment Contribution
Investment Return
Inflation
Retirement Age
Current Age
Target House Price
Down Payment Percentage
Mortgage Rate
Monthly Expenses
Expense Growth
```

Forecast assumptions must be explicit so that users can see exactly what produced a forecast.

---

# Net Worth

Net worth is calculated rather than stored as a primary financial fact.

Conceptually:

```text
Net Worth =
Assets - Liabilities
```

Assets include:

* Checking
* Savings
* Cash
* Retirement accounts
* Brokerage accounts
* Other assets

Liabilities include:

* Credit cards
* Mortgages
* Student loans
* Auto loans
* Other liabilities

Joint accounts must be handled according to ownership percentages for individual net worth calculations.

Household net worth includes the complete household position without double-counting joint accounts.

---

# Investment Balance

LifeOS should provide separate investment categories.

```text
Retirement Balance
    403(b)
    401(k)
    Roth IRA
    Traditional IRA
    Other Retirement

Brokerage Balance
    Individual Brokerage
    Other Investment Accounts
```

The application can then calculate:

```text
Total Investment Balance =
Retirement Balance + Brokerage Balance
```

This is a calculated metric rather than a manually entered value.

---

# Cash Balance

Cash should be calculated from accounts categorized as cash.

```text
Cash Balance =
Checking + Savings + Other Cash
```

The Finance Overview should show checking and savings separately while also exposing total liquid cash.

---

# Cash Flow

Cash flow should distinguish between:

```text
Income
Expenses
Transfers
Investments
Debt Payments
```

Transfers between household accounts should not artificially increase or decrease household cash flow.

---

# Household Aggregation

The household view should aggregate financial information across all applicable people and jointly owned accounts.

Example:

```text
You
----------------
Cash             $10,000
Investments     $100,000
Debt             $20,000

Partner
----------------
Cash              $8,000
Investments      $75,000
Debt             $10,000

Joint
----------------
Cash             $15,000
Mortgage        $250,000
```

The household view should calculate the complete household position without double-counting joint assets or liabilities.

---

# Individual Aggregation

When viewing an individual, joint assets and liabilities should be attributed according to their ownership percentages.

Example:

```text
Joint Savings
$20,000

You: 50%
Partner: 50%
```

Individual net worth calculations:

```text
You:       $10,000
Partner:   $10,000
Household: $20,000
```

---

# Historical Data

Historical data is essential for LifeOS analytics.

The database should preserve historical:

* Account balances
* Holdings
* Transactions
* Goal progress

This allows the application to calculate:

* Net worth growth
* Investment growth
* Savings rate
* Cash flow trends
* Portfolio performance
* Goal progress
* Historical comparisons

---

# External Data

LifeOS should not require financial institution integrations for its core functionality.

Users should be able to manually enter or import:

* Account balances
* Transactions
* Holdings

Future integrations may support:

* Brokerage APIs
* Banking APIs
* Market data APIs
* CSV imports

External integrations should be optional.

---

# Privacy Boundary

The SQLite database will contain sensitive personal financial information.

The database must therefore:

* Remain local by default
* Never be committed to Git
* Never be included in public GitHub releases
* Never be used as sample data
* Never contain credentials required for external APIs

The repository should contain:

```text
Database schema
Application code
Migration scripts
Synthetic seed data
```

but not:

```text
User database
Real financial transactions
Real account balances
Credentials
API keys
```

---

# Future Extensions

The initial schema should leave room for:

* Multiple households
* More than two household members
* Dependents
* Children
* Shared expenses
* Recurring transactions
* Debt amortization
* Mortgage modeling
* Tax planning
* Retirement modeling
* Financial institution integrations
* Automatic market pricing
* Encrypted backups
* Device synchronization

# LifeOS Household Model

## Purpose

LifeOS should support both individuals and households.

A LifeOS installation may contain multiple people who maintain separate finances while also sharing selected accounts, expenses, goals, and financial plans.

The system must allow users to view information from three perspectives:

1. Individual
2. Another household member
3. Combined household

The household model must be part of the core architecture rather than an extension added later.

---

# Core Concept

A LifeOS installation represents a household.

A household contains one or more people.

Each person may have individual financial accounts, while accounts may also be jointly owned.

```text
Household
│
├── Person
│
├── Person
│
├── Accounts
│
├── Transactions
│
├── Investments
│
├── Goals
│
└── Forecasts
```

---

# People

Each person is represented independently from their financial accounts.

A person should have a unique internal identifier.

Example:

```text
Person
----------------
ID
Name
```

The database must not use a person's name as an identifier.

This allows names to change without affecting relationships between records.

---

# Accounts

An account represents a financial account or asset container.

Examples:

* Checking
* Savings
* 403(b)
* 401(k)
* Roth IRA
* Traditional IRA
* Brokerage
* Credit Card
* Mortgage
* Other Asset
* Other Liability

Accounts may be:

* Individual
* Joint

---

# Account Ownership

Ownership must be represented separately from the account itself.

This allows:

```text
Individual Account

Cass
100%
```

or:

```text
Joint Account

Cass
50%

Partner
50%
```

Ownership should be represented using person IDs rather than names.

An ownership record should support an ownership percentage.

---

# Financial Perspectives

LifeOS should support three primary viewing perspectives.

## Individual

The user can view only financial information associated with one person.

Example:

```text
Viewing: Cass
```

This should include accounts owned by Cass and the appropriate transactions, investments, goals, and financial projections associated with Cass.

---

## Household Member

Another household member can independently view their own financial information.

Example:

```text
Viewing: Partner
```

The system should not assume that all information belonging to one household member is automatically individual information for another member.

---

## Combined Household

The user can view aggregated household information.

Example:

```text
Viewing: Household
```

The household view combines applicable individual and jointly owned financial information.

The aggregation rules must prevent double-counting jointly owned accounts.

---

# Joint Accounts

Joint accounts belong to the household and may have multiple owners.

Example:

```text
Joint Checking
Cass       50%
Partner    50%
```

The household view should include the entire account balance.

Individual views should apply the defined ownership percentage when calculating individual net worth.

For example:

```text
Joint Checking = $10,000

Cass ownership = 50%
Partner ownership = 50%
```

Individual net worth calculations:

```text
Cass       $5,000
Partner    $5,000
Household  $10,000
```

The system must not count the full $10,000 for both individuals.

---

# Goals

Financial goals may belong to:

* An individual
* The household

Examples:

```text
Individual
---------
New Car
Retirement
Personal Investment Goal


Household
---------
House
Wedding
Emergency Fund
Vacation
Joint Retirement Goal
```

Goals should therefore have an owner or scope.

---

# Investments

Investments follow the same ownership model as financial accounts.

Examples:

```text
Cass
├── 403(b)
├── Roth IRA
└── Brokerage

Partner
├── 401(k)
└── Roth IRA

Household
└── Joint Brokerage
```

Individual holdings should remain attributable to the appropriate owner.

---

# Forecasting

Forecasts must support both individual and household scenarios.

Examples:

### Individual

"What happens if Cass invests an additional $300/month?"

### Partner

"What happens if the partner increases retirement contributions by 2%?"

### Household

"What happens if the household saves $2,000/month toward a house?"

Forecast results should identify the scope of the scenario.

---

# Financial Aggregation

LifeOS should calculate major financial metrics at multiple scopes.

Examples:

```text
Net Worth
Cash Flow
Investment Balance
Debt
Savings Rate
Goal Progress
Retirement Readiness
```

Each metric should be capable of being evaluated for:

```text
Individual
Household
```

The system must have explicit aggregation rules to prevent double-counting.

---

# Privacy

LifeOS is intended to be local-first.

Financial data should remain on the user's local device unless the user explicitly implements an external synchronization or sharing mechanism.

The open-source repository must never contain:

* Account numbers
* Passwords
* Transaction data
* Personal financial balances
* Brokerage credentials
* API credentials
* Personally identifiable financial information

The repository should contain application code and database structure, not the user's actual financial database.

---

# Future Multi-User Support

The initial implementation does not require a cloud authentication system.

A local LifeOS installation may contain multiple household members.

Future versions may support:

* Separate user profiles
* Authentication
* Device synchronization
* Encrypted backups
* Household sharing
* Mobile synchronization

These capabilities should not require redesigning the underlying household data model.

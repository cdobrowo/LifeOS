# LifeOS Architecture

## Philosophy

LifeOS is a minimal, local-first personal and household operating system.

It is designed to give users a clear view of their current position and help them understand the consequences of measurable changes.

LifeOS should remain:

* Minimal
* Clean
* Private
* Local-first
* Quantitative
* Extensible
* Universal
* Open source

LifeOS should not become a game, social network, or notification-heavy productivity application.

The primary purpose is to provide a clear representation of where a person or household currently stands and what may happen under different decisions.

---

# Universal Design

LifeOS must not depend on a specific user's identity.

The source code, sample data, database schema, and default interface must not contain personal information belonging to the developers or contributors.

The application must not hardcode:

* Names
* Addresses
* Account numbers
* Financial balances
* Employers
* Investment accounts
* Personal goals
* Personal credentials
* Other personally identifiable information

All personal information must be supplied by the user at runtime.

---

# Household Model

LifeOS supports both individuals and households.

A LifeOS installation represents a household containing one or more people.

The household may contain:

* Individual people
* Individual accounts
* Joint accounts
* Individual goals
* Household goals
* Individual investments
* Household investments
* Individual financial plans
* Household financial plans

The system must support viewing information from multiple perspectives.

### You

The current user's individual information.

### Partner

Another household member designated as a partner.

### Household

Combined household information.

These labels are UI concepts and should not be used as database identifiers.

---

# Identity

People must have internal unique identifiers.

Example:

```text
Person
----------------
id
display_name
relationship
```

The application may initially use generic labels such as:

```text
You
Partner
```

Users should be able to change these labels.

The underlying database should continue to use stable identifiers.

This separates identity from presentation.

---

# Financial Ownership

Financial accounts must support individual and joint ownership.

An account should not directly encode the identity of its owner.

Ownership should be represented through a relationship between an account and one or more people.

Example:

```text
Joint Savings

Person A     50%
Person B     50%
```

This allows LifeOS to calculate:

* Individual net worth
* Household net worth
* Individual investment balances
* Household investment balances

without double-counting jointly owned assets.

---

# Financial Perspectives

Financial pages should support a global viewing context.

Example:

```text
Viewing: You
Viewing: Partner
Viewing: Household
```

The selected perspective determines which data is displayed and how financial metrics are aggregated.

The viewing context should eventually be available across LifeOS rather than being implemented exclusively inside Finance.

---

# Local-First Architecture

LifeOS should operate without requiring an internet connection for its core functionality.

User data should remain stored locally by default.

The local database should contain the user's actual:

* Financial accounts
* Transactions
* Investments
* Goals
* Forecasts
* Household information

The Git repository must contain application code and database structure, not user data.

---

# Privacy

LifeOS must be designed so that sensitive personal information does not accidentally enter source control.

The repository must exclude:

* SQLite databases containing personal information
* CSV files containing financial data
* Account credentials
* API keys
* Authentication tokens
* Personal configuration files
* Personal backups

Development and demonstration data should be synthetic.

---

# Open Source

LifeOS is intended to be open source.

The application should be usable by someone who has never interacted with the original developer.

A new user should be able to clone the repository, install the dependencies, launch LifeOS, and configure their own household without modifying source code.

---

# Separation of Concerns

LifeOS should separate:

```text
User Interface
       ↓
Application Logic
       ↓
Data Models
       ↓
Database
```

The UI should not directly contain financial calculations or database logic.

Financial calculations should operate on structured data and be independently testable.

This will allow LifeOS to evolve without requiring major changes to the interface.

---

# Forecasting

Forecasting is a core LifeOS capability.

Users should be able to modify measurable assumptions and observe the projected consequences.

Examples include:

* Monthly savings
* Investment contributions
* Investment return assumptions
* Retirement contribution rate
* Retirement age
* Income
* Expenses
* Housing costs
* Debt payments
* Inflation assumptions

Forecasting should produce quantitative outputs rather than gamified scores.

---

# Design Philosophy

The interface should resemble a clean paper notebook.

The visual language should emphasize:

* Warm paper tones
* Simple typography
* Generous whitespace
* Minimal visual noise
* Clear hierarchy
* Subtle interaction
* Data visualization where useful

The interface should feel like a personal notebook rather than a financial institution's website.

The visual simplicity of LifeOS should contrast with the sophistication of its underlying calculations.

---

# Core Principle

LifeOS exists to answer two questions:

> Where am I?

and:

> What happens if I change something?

Everything added to LifeOS should support one of those questions.

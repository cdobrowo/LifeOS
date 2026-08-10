# Navigation Wireframe

## Overview

LifeOS uses a modular sidebar navigation system.

The Dashboard is the primary entry point and provides a high-level summary of the user's current state.

Other modules provide detailed analysis and management tools.

---

# Application Layout

```
┌──────────────────────────────────────────────────────┐
│                    LifeOS Header                    │
├──────────────────┬───────────────────────────────────┤
│                  │                                   │
│   Navigation     │          Main Content             │
│                  │                                   │
│   Dashboard      │                                   │
│   Finance        │                                   │
│   Career         │                                   │
│   Tasks          │                                   │
│   Settings       │                                   │
│                  │                                   │
└──────────────────┴───────────────────────────────────┘
```

---

# Navigation Structure

## Dashboard

Purpose:

Provide the user with an immediate understanding of their current situation.

Displays:

* Today's priorities
* Important notifications
* Financial snapshot
* Goal progress
* Upcoming events
* Key life metrics

---

# Finance

The primary analytical module of LifeOS.

Finance contains:

```
Finance

├── Overview
├── Budget
├── Investments
├── Forecasting
└── Financial Goals
```

---

## Finance Overview

Purpose:

Answer:

> "Where am I financially right now?"

Displays:

* Net worth
* Assets
* Liabilities
* Cash flow
* Savings rate
* Recent financial activity

---

## Budget

Purpose:

Answer:

> "Where is my money going?"

Displays:

* Income
* Expenses
* Spending categories
* Monthly trends
* Budget vs actual spending

---

## Investments

Purpose:

Answer:

> "How is my money growing?"

Displays:

* Portfolio value
* Asset allocation
* Investment contributions
* Performance
* Holdings

---

## Forecasting

Purpose:

Answer:

> "Where will I be in the future?"

Allows users to modify assumptions:

* Monthly contributions
* Investment returns
* Income growth
* Spending changes

Displays:

* Net worth projections
* Retirement scenarios
* House purchase scenarios
* Alternative outcomes

---

## Financial Goals

Purpose:

Answer:

> "When can I accomplish major financial milestones?"

Examples:

* Purchase a house
* Retire
* Reach financial independence
* Build emergency fund

Displays:

* Target date
* Required savings
* Progress
* Probability of success

---

# Career

Purpose:

Help users manage career progression.

Displays:

* Job applications
* Interviews
* Salary history
* Skills
* Career goals

---

# Tasks

Purpose:

Convert goals into daily actions.

Displays:

* Daily tasks
* Recurring tasks
* Priority items
* Completion history

---

# Settings

Purpose:

Manage application configuration.

Includes:

* User profile
* Security
* Database management
* Import/export
* Preferences

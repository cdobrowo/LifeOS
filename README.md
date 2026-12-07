# LifeOS

> **An open-source personal operating system for organizing, analyzing, and improving everyday life. It starts with money.**

LifeOS is a desktop app that looks and feels like a scrap-paper notebook: torn papyrus pages, hand-drawn charts, sticky notes and highlighter. It reads your bank and credit card statements and shows where your money goes. It also helps you plan to spend less and build wealth.

Everything runs on your own computer. Statements are read locally and stored in a single SQLite file. Nothing is uploaded anywhere.

---

## What it does today

The first focus is an all-in-one **budget tracker and financial planner**.

| Page | What it answers |
| --- | --- |
| **Today** | How is this month going? Spending vs. budget, income, what's left over, what was invested, plus "notes to self" that point out what's off and a short to-do list. |
| **Overview** | Where do I stand? Net worth, cash, investments and debt, money in vs. out for the last 12 months, net worth over time, and every account with its balance. |
| **Spending** | Where did it go? Spending by category against your budget, top merchants, recurring charges (subscriptions, memberships), and a searchable transaction list where you fix categories. |
| **Budget** | What's my plan? A monthly budget per category, compared with what you actually spent and with your usual spending, plus a one-click "usual minus 10%" suggestion. |
| **Plan & Goals** | What if I spent less? Cut flexible categories by a percentage, invest the difference, and see what it grows into over the years. Savings goals show their progress and how much to put aside each month. |
| **Imports** | Bring in statements: pick CSV files or drop them in an inbox folder. Also shows an import schedule and history. |
| **Settings** | Your name, your category rules and where your data lives. |

### How the money is counted

* **Amounts:** positive means money in, negative means money out.
* **Transfers are ignored:** moving money between your own accounts is neither income nor spending. That includes card payments, transfers between checking and savings, and "PAYMENT THANK YOU" lines.
* **Savings & Investing is not spending:** money sent to a brokerage or retirement account (Webull, Vanguard, Coinbase…) is shown as *invested*.
* **Refunds** reduce spending in their category.
* **Categories** are chosen in this order:
  1. A category you set by hand. Rules never overwrite these.
  2. Your merchant rules. Re-categorizing on the Spending page creates a rule for that merchant automatically.
  3. The category supplied by the bank or card.
  4. "Income" for money coming into a bank account.
* **"Usual" spending** is the average of the last three *complete* months. A month only counts as complete once every account's statements cover it, so a half-downloaded month doesn't skew the averages.

---

## Getting started

Requires Python 3.11 or newer.

```bash
git clone https://github.com/cdobrowo/LifeOS.git
cd LifeOS

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python app/main.py
```

### Getting statements in automatically

Banks don't offer a free way for personal software to fetch transactions directly, so LifeOS makes the weekly download as painless as possible, for free and entirely on your computer.

**Assisted download (Download statements button).** LifeOS opens your banks one after another in its own Google Chrome window (Edge if Chrome isn't installed), with a yellow LifeOS bar on each page that says what to download and from which date.

* You log in yourself, including any two-factor code. Your password goes into the bank's own page and LifeOS never sees or stores it.
* Every CSV you download in that window is saved under its real name in `imports/incoming/`, so Chrome's "Show in folder" works. It is imported when you close the browser and then filed in `imports/processed/`.
* The browser keeps its own profile, so logins and "remember this device" persist between weeks. The profile lives in `%LOCALAPPDATA%\LifeOS\bank-browser-chrome`, outside the project and away from git, and is separate from your everyday browser.
* Start it from **Imports**, from **Today**, or by clicking the weekly reminder.
* Banks change their websites and sometimes resist automated browsers. If a bank misbehaves in that window, download in your normal browser instead: the Downloads folder watch below picks the file up.
* First-time setup: `python -m playwright install chromium` is only needed if neither Edge nor Chrome is installed.

**Downloads folder watch (on by default).** When you download a statement CSV from your bank or card, LifeOS imports it within a few seconds while it's open, or the next time it starts.

* Only Capital One and Advia statement formats are picked up. Other CSVs in the folder are never touched.
* Imported statements are moved out of Downloads into LifeOS's private `imports/processed/` folder, which git ignores.
* The folder, the on/off switch and the moving can be changed in **Settings → Automatic import**.

**Weekly reminder (Windows).** Turn it on in **Settings → Weekly reminder** and pick a day and time.

* A Windows scheduled task (`LifeOS statement reminder`) runs a small check, even when LifeOS is closed.
* Only if a statement is due does it show a notification: "Your Capital One statement is due…".
* Clicking the notification opens LifeOS and the bank browser.
* If the computer is off at that time, it runs as soon as the computer is back on.
* "Turn off" removes the task completely.

### Importing statements by hand

1. In online banking, open the account's transactions, choose **Download / Export**, pick **CSV**, and take the widest date range offered.
2. In LifeOS, go to **Imports → Choose CSV files…**. Or drop the files into `imports/incoming/` and press **Import inbox folder**.
3. Sort anything uncategorized on the **Spending** page, then set your **Budget**.

Re-importing is safe. A file that was already imported is skipped, and overlapping statements only add the transactions that are new.

| Format | Recognised by its columns |
| --- | --- |
| Capital One credit card | `Transaction Date, Posted Date, Card No., Description, Category, Debit, Credit` |
| Advia checking / savings | `Account Number, Post Date, Check, Description, Debit, Credit, Status, Balance, Classification` |
| Any other bank (generic) | a date column, a description column, and `Amount` or `Debit`/`Credit` columns. The account is named after the file, e.g. `chase-checking.csv`. |

Accounts without an importer yet (401(k), brokerage, loans) can be added by hand on the **Overview** page with their current balance. They then count towards net worth and the planner.

---

## Core principles

**Privacy first.** Your data belongs to you. It is stored locally in `database/lifeos.db`. Only the last four digits of account numbers are kept. Statements, exports and the database are excluded from git by `.gitignore`.

**Data first.** Every piece of information has one source of truth. Information is stored once and used everywhere it's needed.

**Automation first.** Routine work is automated: importing, de-duplicating, categorizing, spotting recurring charges and writing the monthly notes.

**Awareness, not gamification.** No points, streaks or badges. Every number should answer a question, e.g. "Restaurants is running 35% above your usual", not just "Spending chart".

**Modular.** Each area (finance, career, tasks…) is an independent module under `app/modules/`.

---

## Project layout

```
app/
  main.py                  start the app
  database/
    database.py            schema, migrations, default categories, rules and budgets
    finance.py             all money queries: cash flow, spending, budgets, insights, goals
  imports/
    engine.py              hash → detect format → parse → store → track
    folder_watch.py        automatic import from the Downloads folder
    assisted.py            banks, start dates and instructions for the assisted download
    categorize.py          merchant clean-up, transfer detection, category rules
    importers/             one parser per statement format (+ a generic fallback)
    schedule.py            how often each account should be imported
  fetch_statements.py      the assisted-download browser (Playwright)
  reminders.py             weekly reminder: what's due, Windows scheduled task
  remind.py                run by the scheduled task; shows the notification
  planning/calc.py         compound growth, months-to-goal, required monthly saving
  modules/                 one folder per page
  ui/
    theme.py               inks, papers, handwriting fonts, money formatting
    sketch.py              hand-drawn lines, boxes, hatching, highlighter
    paper.py               painted papyrus page, desk and kraft-paper cover
    charts.py              hand-drawn bar, column and line charts
    widgets.py             cards, sticky notes, sketched buttons, progress
    auto_import.py         Downloads folder watcher and start-up check
    style.qss              fonts and ink colours
docs/                      vision, architecture, database and design notes
tests/                     pytest suite (uses made-up statements only)
```

Run the tests with:

```bash
python -m pytest
```

---

## Technology stack

| Component | Technology |
| --- | --- |
| Language | Python |
| Desktop framework | PySide6 (Qt) |
| Database | SQLite |
| Charts and paper textures | Hand-drawn with QPainter |
| Browser automation | Playwright, driving the installed Chrome (or Edge) |
| Testing | Pytest |

The handwriting font is chosen from what is installed: **Ink Free** or **Segoe Print** on Windows, and **Bradley Hand** or **Comic Neue** elsewhere.

---

## Roadmap

### Done (v0.3: money basics)

* Notebook-style desktop shell and hand-drawn UI
* Local SQLite database with automatic migrations
* Capital One, Advia and generic CSV importers with de-duplication
* Auto-categorization with learnable merchant rules
* Spending, budget, cash flow, net worth and recurring-charge views
* What-if planner and savings goals
* Automatic import from the Downloads folder
* Weekly Windows reminder when a statement is due
* Assisted statement download in a LifeOS browser window
* Flashcards: sort every purchase into necessary or unnecessary, with undo
* Clickable charts: a month on Overview opens its spending; a category bar lists its transactions

### Next

* Importers for Webull, Vanguard, Transamerica and Coinbase (holdings and balances)
* Investments page: allocation, performance, dividends
* Bills calendar and upcoming-payment reminders
* Debt payoff planner (avalanche / snowball)
* Optional encrypted database

### Later

* Career: job applications, salary history, skills
* Tasks, habits and goals beyond money
* Health tracking
* **v1.0:** a stable app with all core modules working together

---

## Contributing

Contributions are welcome: desktop development, UI design, database design, data visualization, importers for more banks, tests and documentation. Never include real financial data in issues, commits or test fixtures; use made-up statements as `tests/conftest.py` does.

## License

This project will be released under the MIT License.

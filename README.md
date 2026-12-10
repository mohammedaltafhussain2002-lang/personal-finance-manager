# FinTrack: Personal Finance Manager

A full-stack web application for tracking income, expenses, budgets, savings goals, and account balances. Built with Python, Flask, and SQLite.

## Features
- **Authentication:** register, log in, and log out with hashed passwords and session-based access control
- **Dashboard:** monthly income, expenses, net savings, recent transactions, and spending breakdown by category
- **Transactions:** add and delete income and expense entries linked to accounts, with 15 default categories
- **Budgets:** set monthly category limits and track usage as a percentage of actual spending
- **Savings goals:** create goals with target amounts and dates, and add contributions to track progress
- **Accounts:** manage cash, bank, and other accounts with opening balances
- **Reports:** view monthly income and expense summaries by category and export transactions to CSV

## Tech Stack
Python, Flask, SQLite, Jinja2, HTML, CSS

## Security
- Passwords hashed with Werkzeug
- Private routes protected with a login-required decorator
- All queries scoped to the logged-in user and parameterized
- No-store cache headers so private pages are not shown after logout

## Getting Started
```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install flask
python app.py
```
Open http://127.0.0.1:5000 in your browser. The SQLite database (`finance.db`) is created automatically on first run.

For any deployment, set a secret key first: `export SECRET_KEY="your-secret-key"`

## Screenshots
Add the images from your uploads here, for example `![Dashboard](screenshots/Dashboard.png)`.

## Author
Mohammed Altaf Hussain

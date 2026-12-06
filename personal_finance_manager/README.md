# Personal Finance Manager

A local, multi-user personal finance web application built with Python, Flask and SQLite.

## Features
- User registration, login and logout (passwords are securely hashed)
- Personal dashboard with current-month income/expenses and overall balance
- Income and expense transactions with categories and accounts
- Multiple cash/bank accounts with calculated balances
- Monthly category budgets with spending progress
- Savings goals and contributions
- Monthly reports and category breakdown
- CSV export of transactions
- User-specific database queries and foreign-key constraints
- Responsive interface

## Requirements
- Python 3.10 or newer
- Visual Studio Code (recommended)
- Internet connection only for the first install of Flask

## Windows setup (VS Code)
1. Extract `Personal_Finance_Manager.zip`.
2. Open VS Code and select **File > Open Folder**. Choose the extracted `personal_finance_manager` folder.
3. Open **Terminal > New Terminal**.
4. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

5. Activate it:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this once in that terminal, then activate again:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .venv\Scripts\Activate.ps1
   ```

   Or use Command Prompt:
   ```bat
   .venv\Scripts\activate.bat
   ```

6. Install dependencies:

   ```powershell
   py -m pip install --upgrade pip
   py -m pip install -r requirements.txt
   ```

7. Start the application:

   ```powershell
   py app.py
   ```

8. Open this address in your browser: **http://127.0.0.1:5000**
9. Select **Create account**, register, then sign in.

## macOS / Linux setup
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 app.py
```
Then visit http://127.0.0.1:5000.

## Database
The SQLite database `finance.db` is created automatically the first time the app starts. Keep a backup of this file to preserve your data. To reset the local demo database, stop the server and delete `finance.db`; it will be recreated on the next start.

## Important security notes
- The default Flask secret key is for local development only. Before deployment, set a long random `SECRET_KEY` environment variable.
- Do not deploy the Flask development server publicly. Use a production WSGI server and HTTPS.
- This is a personal budgeting tool, not a bank connection or accounting/tax system. Do not enter bank passwords, card PINs, OTPs or other payment credentials.
- Use your own account and test data. CSV exports may contain personal financial information; store them securely.

## Troubleshooting
- **`py` is not recognized:** Install Python 3.10+ from python.org and enable “Add Python to PATH”, then restart VS Code.
- **`No module named flask`:** Activate `.venv` and run `py -m pip install -r requirements.txt` again.
- **PowerShell script execution is disabled:** Use the process-scoped command shown in Windows step 5, or use Command Prompt activation.
- **Port 5000 is busy:** Close the other application using it, or change `app.run(debug=True)` to `app.run(port=5001, debug=True)` and open `http://127.0.0.1:5001`.
- **Database schema errors after changing code:** Stop the server and back up `finance.db`. For a fresh practice database only, delete it and restart. This deletes existing demo data.
- **Changes are not visible:** Save files and refresh the browser. Flask debug mode reloads Python changes automatically.

## Project structure
```text
personal_finance_manager/
├── app.py
├── requirements.txt
├── README.md
├── finance.db          # created automatically at first run
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── transactions.html
│   ├── budgets.html
│   ├── goals.html
│   ├── accounts.html
│   └── reports.html
└── static/
    ├── style.css
    └── app.js
```
## Resume Description

**Personal Finance Manager | Python, Flask, SQLite, HTML, CSS, JavaScript

Developed a web-based Personal Finance Manager application to help users efficiently track and manage their personal finances. Implemented secure user registration and authentication, income and expense tracking, multiple account management, monthly budget planning, and savings goal monitoring. Integrated SQLite for database management and CSV export functionality for transaction records. Designed a responsive dashboard with monthly financial reports and category-wise spending analysis to help users monitor their financial activities and make informed financial decisions.

import os
import sqlite3
from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(APP_DIR, "finance.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["DATABASE"] = DATABASE

DEFAULT_CATEGORIES = {
    "income": ["Salary", "Freelance", "Business", "Investment", "Gift", "Other income"],
    "expense": ["Food", "Transport", "Shopping", "Bills", "Rent", "Health", "Education", "Entertainment", "Other expense"]
}

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
        UNIQUE(user_id, name, kind),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        opening_balance REAL NOT NULL DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        account_id INTEGER,
        category_id INTEGER,
        kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
        amount REAL NOT NULL CHECK(amount > 0),
        transaction_date TEXT NOT NULL,
        note TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE SET NULL,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category_id INTEGER,
        month TEXT NOT NULL,
        amount REAL NOT NULL CHECK(amount > 0),
        UNIQUE(user_id, category_id, month),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS savings_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        target_amount REAL NOT NULL CHECK(target_amount > 0),
        saved_amount REAL NOT NULL DEFAULT 0 CHECK(saved_amount >= 0),
        target_date TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        amount REAL NOT NULL CHECK(amount > 0),
        due_date TEXT NOT NULL,
        paid INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)
    db.commit()
    db.close()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def seed_user_data(user_id):
    db = get_db()
    for kind, names in DEFAULT_CATEGORIES.items():
        for name in names:
            db.execute("INSERT OR IGNORE INTO categories(user_id,name,kind) VALUES(?,?,?)", (user_id, name, kind))
    db.execute("INSERT INTO accounts(user_id,name,opening_balance) VALUES(?,?,?)", (user_id, "Cash", 0))
    db.execute("INSERT INTO accounts(user_id,name,opening_balance) VALUES(?,?,?)", (user_id, "Bank account", 0))
    db.commit()

@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email, and a password with at least 8 characters.", "error")
            return render_template("register.html")
        db = get_db()
        try:
            cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                             (name, email, generate_password_hash(password)))
            db.commit()
            seed_user_data(cur.lastrowid)
            flash("Account created. Please sign in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email address is already registered.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    # Clear all session data so the user is fully signed out.
    session.clear()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("login"))

@app.after_request
def prevent_private_page_caching(response):
    # Prevent browser back/forward navigation from showing cached
    # authenticated pages after the user logs out.
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/dashboard")
@login_required
def dashboard():
    db, uid = get_db(), session["user_id"]
    month = date.today().strftime("%Y-%m")
    totals = db.execute("""
        SELECT
          COALESCE(SUM(CASE WHEN kind='income' THEN amount ELSE 0 END),0) income,
          COALESCE(SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END),0) expense
        FROM transactions WHERE user_id=? AND substr(transaction_date,1,7)=?
    """, (uid, month)).fetchone()
    all_totals = db.execute("""
        SELECT
          COALESCE(SUM(CASE WHEN t.kind='income' THEN t.amount ELSE -t.amount END),0) net
        FROM transactions t WHERE t.user_id=?
    """, (uid,)).fetchone()
    opening = db.execute("SELECT COALESCE(SUM(opening_balance),0) v FROM accounts WHERE user_id=?", (uid,)).fetchone()["v"]
    recent = db.execute("""
        SELECT t.*, c.name category, a.name account FROM transactions t
        LEFT JOIN categories c ON c.id=t.category_id
        LEFT JOIN accounts a ON a.id=t.account_id
        WHERE t.user_id=? ORDER BY t.transaction_date DESC,t.id DESC LIMIT 8
    """, (uid,)).fetchall()
    category_rows = db.execute("""
        SELECT COALESCE(c.name,'Uncategorized') name, SUM(t.amount) total
        FROM transactions t LEFT JOIN categories c ON c.id=t.category_id
        WHERE t.user_id=? AND t.kind='expense' AND substr(t.transaction_date,1,7)=?
        GROUP BY c.name ORDER BY total DESC LIMIT 6
    """, (uid, month)).fetchall()
    return render_template("dashboard.html", totals=totals, balance=opening+all_totals["net"],
                           recent=recent, category_rows=category_rows, month=month)

@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():
    db, uid = get_db(), session["user_id"]
    if request.method == "POST":
        kind = request.form.get("kind")
        amount_raw = request.form.get("amount", "")
        trans_date = request.form.get("transaction_date")
        category_id = request.form.get("category_id") or None
        account_id = request.form.get("account_id") or None
        note = request.form.get("note", "").strip()
        try:
            amount = float(amount_raw)
            if kind not in ("income", "expense") or amount <= 0 or not trans_date:
                raise ValueError
            if category_id and not db.execute("SELECT 1 FROM categories WHERE id=? AND user_id=?", (category_id, uid)).fetchone():
                raise ValueError
            if account_id and not db.execute("SELECT 1 FROM accounts WHERE id=? AND user_id=?", (account_id, uid)).fetchone():
                raise ValueError
            db.execute("""INSERT INTO transactions(user_id,account_id,category_id,kind,amount,transaction_date,note)
                          VALUES(?,?,?,?,?,?,?)""", (uid, account_id, category_id, kind, amount, trans_date, note))
            db.commit()
            flash("Transaction saved.", "success")
            return redirect(url_for("transactions"))
        except (ValueError, TypeError):
            flash("Enter a valid transaction type, date and positive amount.", "error")
    rows = db.execute("""SELECT t.*, c.name category, a.name account FROM transactions t
                         LEFT JOIN categories c ON c.id=t.category_id
                         LEFT JOIN accounts a ON a.id=t.account_id
                         WHERE t.user_id=? ORDER BY t.transaction_date DESC,t.id DESC""", (uid,)).fetchall()
    categories = db.execute("SELECT * FROM categories WHERE user_id=? ORDER BY kind,name", (uid,)).fetchall()
    accounts = db.execute("SELECT * FROM accounts WHERE user_id=? ORDER BY name", (uid,)).fetchall()
    return render_template("transactions.html", transactions=rows, categories=categories, accounts=accounts, today=date.today().isoformat())

@app.post("/transactions/<int:transaction_id>/delete")
@login_required
def delete_transaction(transaction_id):
    db = get_db()
    db.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (transaction_id, session["user_id"]))
    db.commit()
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions"))

@app.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    db, uid = get_db(), session["user_id"]
    if request.method == "POST":
        category_id = request.form.get("category_id")
        month = request.form.get("month")
        try:
            amount = float(request.form.get("amount", ""))
            valid_cat = db.execute("SELECT 1 FROM categories WHERE id=? AND user_id=? AND kind='expense'", (category_id, uid)).fetchone()
            if not valid_cat or amount <= 0 or not month or len(month) != 7:
                raise ValueError
            db.execute("""INSERT INTO budgets(user_id,category_id,month,amount) VALUES(?,?,?,?)
                          ON CONFLICT(user_id,category_id,month) DO UPDATE SET amount=excluded.amount""",
                       (uid, category_id, month, amount))
            db.commit()
            flash("Budget saved.", "success")
            return redirect(url_for("budgets"))
        except (ValueError, TypeError):
            flash("Choose an expense category, month and positive budget amount.", "error")
    rows = db.execute("""
      SELECT b.*, c.name category,
        COALESCE((SELECT SUM(t.amount) FROM transactions t
                  WHERE t.user_id=b.user_id AND t.category_id=b.category_id
                  AND t.kind='expense' AND substr(t.transaction_date,1,7)=b.month),0) spent
      FROM budgets b LEFT JOIN categories c ON c.id=b.category_id
      WHERE b.user_id=? ORDER BY b.month DESC,c.name
    """, (uid,)).fetchall()
    categories = db.execute("SELECT * FROM categories WHERE user_id=? AND kind='expense' ORDER BY name", (uid,)).fetchall()
    return render_template("budgets.html", budgets=rows, categories=categories, current_month=date.today().strftime("%Y-%m"))

@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    db, uid = get_db(), session["user_id"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        target_date = request.form.get("target_date") or None
        try:
            target = float(request.form.get("target_amount", ""))
            saved = float(request.form.get("saved_amount", "0") or 0)
            if not name or target <= 0 or saved < 0:
                raise ValueError
            db.execute("INSERT INTO savings_goals(user_id,name,target_amount,saved_amount,target_date) VALUES(?,?,?,?,?)",
                       (uid, name, target, saved, target_date))
            db.commit()
            flash("Savings goal created.", "success")
            return redirect(url_for("goals"))
        except (ValueError, TypeError):
            flash("Enter a name, positive target and valid saved amount.", "error")
    rows = db.execute("SELECT * FROM savings_goals WHERE user_id=? ORDER BY id DESC", (uid,)).fetchall()
    return render_template("goals.html", goals=rows)

@app.post("/goals/<int:goal_id>/add")
@login_required
def add_to_goal(goal_id):
    try:
        amount = float(request.form.get("amount", ""))
        if amount <= 0:
            raise ValueError
        db = get_db()
        db.execute("UPDATE savings_goals SET saved_amount=saved_amount+? WHERE id=? AND user_id=?",
                   (amount, goal_id, session["user_id"]))
        db.commit()
        flash("Savings contribution added.", "success")
    except (ValueError, TypeError):
        flash("Enter a positive contribution amount.", "error")
    return redirect(url_for("goals"))

@app.route("/accounts", methods=["GET", "POST"])
@login_required
def accounts():
    db, uid = get_db(), session["user_id"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        try:
            opening = float(request.form.get("opening_balance", "0") or 0)
            if not name:
                raise ValueError
            db.execute("INSERT INTO accounts(user_id,name,opening_balance) VALUES(?,?,?)", (uid, name, opening))
            db.commit()
            flash("Account added.", "success")
            return redirect(url_for("accounts"))
        except (ValueError, TypeError):
            flash("Enter a name and valid opening balance.", "error")
    rows = db.execute("""
      SELECT a.*,
      a.opening_balance + COALESCE((SELECT SUM(CASE WHEN t.kind='income' THEN t.amount ELSE -t.amount END)
      FROM transactions t WHERE t.account_id=a.id AND t.user_id=a.user_id),0) balance
      FROM accounts a WHERE a.user_id=? ORDER BY a.id
    """, (uid,)).fetchall()
    return render_template("accounts.html", accounts=rows)

@app.route("/reports")
@login_required
def reports():
    db, uid = get_db(), session["user_id"]
    month = request.args.get("month", date.today().strftime("%Y-%m"))
    summary = db.execute("""
      SELECT COALESCE(SUM(CASE WHEN kind='income' THEN amount ELSE 0 END),0) income,
             COALESCE(SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END),0) expense
      FROM transactions WHERE user_id=? AND substr(transaction_date,1,7)=?
    """, (uid, month)).fetchone()
    categories = db.execute("""
      SELECT COALESCE(c.name,'Uncategorized') category, SUM(t.amount) total
      FROM transactions t LEFT JOIN categories c ON c.id=t.category_id
      WHERE t.user_id=? AND t.kind='expense' AND substr(t.transaction_date,1,7)=?
      GROUP BY c.name ORDER BY total DESC
    """, (uid, month)).fetchall()
    return render_template("reports.html", month=month, summary=summary, categories=categories)

@app.route("/export.csv")
@login_required
def export_csv():
    import csv, io
    from flask import Response
    db = get_db()
    rows = db.execute("""SELECT t.transaction_date,t.kind,t.amount,COALESCE(c.name,''),COALESCE(a.name,''),t.note
                         FROM transactions t LEFT JOIN categories c ON c.id=t.category_id
                         LEFT JOIN accounts a ON a.id=t.account_id
                         WHERE t.user_id=? ORDER BY t.transaction_date DESC""", (session["user_id"],)).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Type", "Amount", "Category", "Account", "Note"])
    writer.writerows([tuple(row) for row in rows])
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=finance_transactions.csv"})

if __name__ == "__main__":
    init_db()
    # Keep this terminal process running while using the application.
    # use_reloader=False avoids Flask starting a second development process.
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)

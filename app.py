
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import re
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "lifelink-development-key"

DATABASE = "database.db"

GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            city TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS blood_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            location TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def login_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return route(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

        if not re.fullmatch(email_pattern, email):
            flash("Please enter a valid email address, such as example@gmail.com.")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return render_template("register.html")

        conn = get_db()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            conn.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    user = {"name": session["user_name"]}
    return render_template("dashboard.html", user=user)


@app.route("/become-donor", methods=["GET", "POST"])
@login_required
def become_donor():
    if request.method == "POST":
        name = session["user_name"]
        blood_group = request.form.get("blood_group", "")
        city = request.form.get("city", "").strip()
        phone = request.form.get("phone", "").strip()

        if blood_group not in GROUPS:
            flash("Please select a valid blood group.")
            return redirect(url_for("become_donor"))

        if not city or not phone:
            flash("Please enter your city and phone number.")
            return redirect(url_for("become_donor"))

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO donors (name, blood_group, city, phone)
                VALUES (?, ?, ?, ?)
            """, (name, blood_group, city, phone))

            conn.commit()
            flash("You are successfully registered as a donor!")
            return redirect(url_for("donors"))

        finally:
            conn.close()

    return render_template("become_donor.html", groups=GROUPS)


@app.route("/donors")
def donors():
    blood_group = request.args.get("blood_group", "")
    city = request.args.get("city", "").strip()

    query = "SELECT * FROM donors WHERE 1=1"
    values = []

    if blood_group in GROUPS:
        query += " AND blood_group = ?"
        values.append(blood_group)

    if city:
        query += " AND city LIKE ?"
        values.append(f"%{city}%")

    conn = get_db()
    donor_list = conn.execute(query, values).fetchall()
    conn.close()

    return render_template(
        "donors.html",
        donors=donor_list,
        groups=GROUPS
    )


@app.route("/requests", methods=["GET", "POST"])
def blood_requests():
    conn = get_db()

    if request.method == "POST":
        patient_name = request.form.get("patient_name", "").strip()
        blood_group = request.form.get("blood_group", "")
        location = request.form.get("location", "").strip()
        phone = request.form.get("phone", "").strip()

        if not patient_name or blood_group not in GROUPS or not location or not phone:
            conn.close()
            flash("Please complete all fields correctly.")
            return redirect(url_for("blood_requests"))

        conn.execute("""
            INSERT INTO blood_requests
            (patient_name, blood_group, location, phone)
            VALUES (?, ?, ?, ?)
        """, (patient_name, blood_group, location, phone))

        conn.commit()
        flash("Blood request posted successfully!")

    request_list = conn.execute(
        "SELECT * FROM blood_requests ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "requests.html",
        requests=request_list,
        groups=GROUPS
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

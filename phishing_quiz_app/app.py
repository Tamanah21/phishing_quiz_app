from flask import Flask, render_template, request, redirect, session, Response
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

DB_NAME = "database.db"

# ---------------- DATABASE SETUP ----------------

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,

            pre_q1 TEXT, pre_q2 TEXT, pre_q3 TEXT, pre_q4 TEXT, pre_q5 TEXT,
            pre_q6 TEXT, pre_q7 TEXT, pre_q8 TEXT, pre_q9 TEXT, pre_q10 TEXT,
            pre_q11 TEXT, pre_q12 TEXT, pre_q13 TEXT, pre_q14 TEXT, pre_q15 TEXT,
            pre_q16 TEXT, pre_q17 TEXT, pre_q18 TEXT, pre_q19 TEXT, pre_q20 TEXT,

            post_q1 TEXT, post_q2 TEXT, post_q3 TEXT, post_q4 TEXT, post_q5 TEXT,
            post_q6 TEXT, post_q7 TEXT, post_q8 TEXT, post_q9 TEXT, post_q10 TEXT,
            post_q11 TEXT, post_q12 TEXT, post_q13 TEXT, post_q14 TEXT, post_q15 TEXT,
            post_q16 TEXT, post_q17 TEXT, post_q18 TEXT, post_q19 TEXT, post_q20 TEXT,

            created_at TEXT
        )
        """)

    conn.commit()
    conn.close()

init_db()

# ---------------- USER ROUTES ----------------

@app.route("/debug-data")
def debug_data():
    conn = get_db()
    rows = conn.execute("SELECT * FROM participants").fetchall()
    conn.close()
    return str([dict(r) for r in rows])


@app.route("/")
def consent():
    return render_template("consent.html")

@app.route("/pre-test")
def pre_test():
    return render_template("pre_test.html")

@app.route("/save-pre", methods=["POST"])
def save_pre():
    email = request.form.get("email")

    if not email:
        return redirect("/pre-test")

    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM participants WHERE email = ?", (email,)
    ).fetchone()

    if existing:
        conn.close()
        return "This email has already been used.", 400

    answers = [request.form.get(f"q{i}") for i in range(1, 21)]

    conn.execute("""
        INSERT INTO participants
        (email, pre_q1, pre_q2, pre_q3, pre_q4, pre_q5, pre_q6, pre_q7, pre_q8, pre_q9, pre_q10, pre_q11, pre_q12, pre_q13, pre_q14, pre_q15, pre_q16, pre_q17, pre_q18, pre_q19, pre_q20, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (email, *answers, datetime.now().isoformat()))

    conn.commit()
    conn.close()

    session["email"] = email
    return redirect("/awareness")

@app.route("/awareness")
def awareness():
    return render_template("awareness.html")

@app.route("/post-test")
def post_test():
    return render_template("post_test.html")

@app.route("/save-post", methods=["POST"])
def save_post():
    email = session.get("email")

    if not email:
        return redirect("/pre-test")

    answers = [request.form.get(f"q{i}") for i in range(1, 21)]

    conn = get_db()
    conn.execute("""
        UPDATE participants SET
        post_q1=?, post_q2=?, post_q3=?, post_q4=?, post_q5=?,
        post_q6=?, post_q7=?, post_q8=?, post_q9=?, post_q10=?,
        post_q11=?, post_q12=?, post_q13=?, post_q14=?, post_q15=?,
        post_q16=?, post_q17=?, post_q18=?, post_q19=?, post_q20=?
        WHERE email=?
    """, (*answers, email))

    conn.commit()
    conn.close()

    return redirect("/thank-you")

@app.route("/thank-you")
def thank_you():
    session.pop("email", None)
    return render_template("thank_you.html")

# ---------------- ADMIN AUTH ----------------

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "password":
            session["admin"] = True
            return redirect("/admin/dashboard")
        return render_template("admin_login.html", error="Invalid credentials")
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    rows = conn.execute("SELECT * FROM participants").fetchall()
    conn.close()

    results = []
    full_data = []

    # Correct answers
    correct_answers = {
    1: "B", 2: "C", 3: "A", 4: "D", 5: "B",
    6: "A", 7: "C", 8: "B", 9: "D", 10: "A",
    11: "C", 12: "B", 13: "A", 14: "D", 15: "C",
    16: "B", 17: "A", 18: "D", 19: "C", 20: "B"
}

    for r in rows:
    
        # Skip participants who did not complete post-test
        if r["post_q20"] is None:
            continue

        pre_score = 0
        post_score = 0

        for i in range(1, 21):
            if r[f"pre_q{i}"] == correct_answers[i]:
                pre_score += 1
            if r[f"post_q{i}"] == correct_answers[i]:
                post_score += 1

        results.append({
            "id": r["id"],
            "email": r["email"],
            "pre": pre_score,
            "post": post_score,
            "improvement": post_score - pre_score
        })

        full_data.append(dict(r))

    return render_template(
        "admin_dashboard.html",
        results=results,
        full_data=full_data
    )

@app.route("/admin/export")
def export_csv():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    rows = conn.execute("SELECT * FROM participants").fetchall()
    conn.close()

    def generate():
        # Header row
        headers = rows[0].keys()
        yield ",".join(headers) + "\n"

        # Data rows
        for index, r in enumerate(rows, start=1):
            row_data = []

            for key in headers:
                if key == "email":
                    row_data.append(f"Participant_{index}")  # anonymised
                else:
                    value = r[key]
                    row_data.append(str(value) if value is not None else "")

            yield ",".join(row_data) + "\n"

    return Response(
        generate(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=phishing_results.csv"
        }
    )


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin")

# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)

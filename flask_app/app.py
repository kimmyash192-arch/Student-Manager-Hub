import os
import re
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, g

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-change-me")

DATABASE = os.path.join(os.path.dirname(__file__), "students.db")
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    """Create the students table if it does not exist."""
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT    NOT NULL,
            email  TEXT    NOT NULL UNIQUE,
            course TEXT    NOT NULL,
            marks  REAL    NOT NULL CHECK (marks >= 0 AND marks <= 100)
        )
        """
    )
    conn.commit()
    conn.close()


def validate_student(name, email, course, marks_raw):
    """Return (cleaned_dict, errors_list)."""
    errors = []
    name = (name or "").strip()
    email = (email or "").strip().lower()
    course = (course or "").strip()
    marks_str = (marks_raw or "").strip()

    if not name or len(name) < 2:
        errors.append("Name must be at least 2 characters.")
    if not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address.")
    if not course:
        errors.append("Course is required.")

    marks = None
    try:
        marks = float(marks_str)
        if marks < 0 or marks > 100:
            errors.append("Marks must be between 0 and 100.")
    except ValueError:
        errors.append("Marks must be a number.")

    return (
        {"name": name, "email": email, "course": course, "marks": marks},
        errors,
    )


def classify_marks(marks):
    """Return (label, css_class) for a marks value."""
    if marks is None:
        return ("—", "grade-none")
    if marks < 40:
        return ("Fail", "grade-fail")
    if marks < 60:
        return ("Pass", "grade-pass")
    if marks < 80:
        return ("Good", "grade-good")
    return ("Excellent", "grade-excellent")


@app.route("/")
def index():
    query = (request.args.get("q") or "").strip()
    comparator = (request.args.get("comparator") or "").strip().lower()
    threshold_raw = (request.args.get("threshold") or "").strip()

    threshold = None
    threshold_error = None
    if threshold_raw:
        try:
            threshold = float(threshold_raw)
            if threshold < 0 or threshold > 100:
                threshold_error = "Score must be between 0 and 100."
                threshold = None
        except ValueError:
            threshold_error = "Score must be a number."

    if comparator not in ("below", "above"):
        comparator = ""

    db = get_db()

    where_clauses = []
    params = []

    if query:
        where_clauses.append("(name LIKE ? OR course LIKE ?)")
        like = f"%{query}%"
        params.extend([like, like])

    if comparator and threshold is not None:
        op = "<" if comparator == "below" else ">"
        where_clauses.append(f"marks {op} ?")
        params.append(threshold)

    sql = "SELECT * FROM students"
    if where_clauses:
        sql += " WHERE " + " AND ".join(where_clauses)
    sql += " ORDER BY marks DESC, id DESC"

    students = db.execute(sql, params).fetchall()

    # Stats: average marks and top scorer (computed across all students, not filtered)
    stats_row = db.execute(
        "SELECT AVG(marks) AS avg_marks, COUNT(*) AS total FROM students"
    ).fetchone()
    avg_marks = round(stats_row["avg_marks"], 2) if stats_row["avg_marks"] is not None else None
    total = stats_row["total"] or 0

    top_scorer = db.execute(
        "SELECT * FROM students ORDER BY marks DESC, id ASC LIMIT 1"
    ).fetchone()

    # Classification breakdown across the *filtered* result set
    breakdown = {"Excellent": 0, "Good": 0, "Pass": 0, "Fail": 0}
    classified = []
    for s in students:
        label, css = classify_marks(s["marks"])
        if label in breakdown:
            breakdown[label] += 1
        classified.append({
            "id": s["id"],
            "name": s["name"],
            "email": s["email"],
            "course": s["course"],
            "marks": s["marks"],
            "grade_label": label,
            "grade_class": css,
        })

    filter_active = bool(query) or (comparator and threshold is not None)

    return render_template(
        "index.html",
        students=classified,
        query=query,
        comparator=comparator,
        threshold=threshold_raw,
        threshold_error=threshold_error,
        avg_marks=avg_marks,
        total=total,
        top_scorer=top_scorer,
        breakdown=breakdown,
        filter_active=filter_active,
    )


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        cleaned, errors = validate_student(
            request.form.get("name"),
            request.form.get("email"),
            request.form.get("course"),
            request.form.get("marks"),
        )

        if not errors:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO students (name, email, course, marks) VALUES (?, ?, ?, ?)",
                    (cleaned["name"], cleaned["email"], cleaned["course"], cleaned["marks"]),
                )
                db.commit()
                flash(f"Student '{cleaned['name']}' added successfully.", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                errors.append("A student with that email already exists.")

        for err in errors:
            flash(err, "error")
        return render_template("add.html", student=cleaned)

    return render_template("add.html", student=None)


@app.route("/edit/<int:student_id>", methods=["GET", "POST"])
def edit(student_id):
    db = get_db()
    student = db.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()

    if student is None:
        flash("Student not found.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        cleaned, errors = validate_student(
            request.form.get("name"),
            request.form.get("email"),
            request.form.get("course"),
            request.form.get("marks"),
        )

        if not errors:
            try:
                db.execute(
                    "UPDATE students SET name = ?, email = ?, course = ?, marks = ? WHERE id = ?",
                    (cleaned["name"], cleaned["email"], cleaned["course"], cleaned["marks"], student_id),
                )
                db.commit()
                flash(f"Student '{cleaned['name']}' updated.", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                errors.append("A student with that email already exists.")

        for err in errors:
            flash(err, "error")
        cleaned["id"] = student_id
        return render_template("edit.html", student=cleaned)

    return render_template("edit.html", student=student)


@app.route("/delete/<int:student_id>", methods=["POST"])
def delete(student_id):
    db = get_db()
    student = db.execute(
        "SELECT name FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if student is None:
        flash("Student not found.", "error")
    else:
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))
        db.commit()
        flash(f"Student '{student['name']}' deleted.", "success")
    return redirect(url_for("index"))


with app.app_context():
    init_db()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

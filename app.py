import os
import sqlite3
from functools import wraps
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "noticeboard.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

DEPARTMENTS = ["Computer Science", "Mechanical", "Electrical", "Civil", "Management", "Other"]
CATEGORIES = ["Academic", "Examination", "Events", "Placement", "General"]

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','student')),
            department TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            department TEXT NOT NULL,
            category TEXT NOT NULL,
            deadline TEXT,
            is_important INTEGER NOT NULL DEFAULT 0,
            attachment TEXT,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(created_by) REFERENCES users(id)
        );
        """)
        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0:
            demo_users = [
                ("Demo Admin", "admin@campusconnect.test", generate_password_hash("Admin@123"), "admin", "Computer Science", datetime.now().isoformat(timespec="minutes")),
                ("Demo Student", "student@campusconnect.test", generate_password_hash("Student@123"), "student", "Computer Science", datetime.now().isoformat(timespec="minutes")),
            ]
            db.executemany("INSERT INTO users(name,email,password_hash,role,department,created_at) VALUES(?,?,?,?,?,?)", demo_users)
        sample_count = db.execute("SELECT COUNT(*) FROM notices").fetchone()[0]
        if sample_count == 0:
            admin_id = db.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()["id"]
            samples = [
                ("Mid-Semester Examination Schedule", "The examination timetable will be shared by the department. Check this board regularly for official updates.", "Computer Science", "Examination", "2026-12-10", 1, None, admin_id, datetime.now().isoformat(timespec="minutes")),
                ("Guest Lecture on Emerging Technologies", "A guest lecture covering current technology trends is planned. Venue and timing will be announced soon.", "Computer Science", "Events", "", 0, None, admin_id, datetime.now().isoformat(timespec="minutes")),
                ("Placement Readiness Workshop", "Students interested in placement preparation can register with their department coordinator.", "Management", "Placement", "2026-12-15", 1, None, admin_id, datetime.now().isoformat(timespec="minutes")),
            ]
            db.executemany("""INSERT INTO notices(title,description,department,category,deadline,is_important,attachment,created_by,created_at)
                              VALUES(?,?,?,?,?,?,?,?,?)""", samples)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.context_processor
def inject_globals():
    return {"current_year": date.today().year, "departments": DEPARTMENTS, "categories": CATEGORIES}

@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"], department=user["department"])
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        department = request.form.get("department", "")
        if len(name) < 2 or "@" not in email or len(password) < 8 or department not in DEPARTMENTS:
            flash("Enter valid details. Password must contain at least 8 characters.", "danger")
            return render_template("register.html")
        try:
            with get_db() as db:
                db.execute("INSERT INTO users(name,email,password_hash,role,department,created_at) VALUES(?,?,?,?,?,?)",
                           (name, email, generate_password_hash(password), "student", department, datetime.now().isoformat(timespec="minutes")))
            flash("Account created. You can now sign in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("An account with this email already exists.", "danger")
    return render_template("register.html")

@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "All")
    category = request.args.get("category", "All")
    tab = request.args.get("tab", "All")
    clauses, params = [], []
    if q:
        clauses.append("(title LIKE ? OR description LIKE ? OR department LIKE ?)")
        params += [f"%{q}%"] * 3
    if department != "All" and department in DEPARTMENTS:
        clauses.append("department=?"); params.append(department)
    if category != "All" and category in CATEGORIES:
        clauses.append("category=?"); params.append(category)
    if tab == "Important":
        clauses.append("is_important=1")
    if session.get("role") == "student":
        clauses.append("(department=? OR department='Other')")
        params.append(session.get("department"))
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    with get_db() as db:
        notices = db.execute("SELECT notices.*, users.name AS author FROM notices JOIN users ON users.id=notices.created_by" + where + " ORDER BY is_important DESC, created_at DESC", params).fetchall()
        stats = {
            "total": db.execute("SELECT COUNT(*) FROM notices").fetchone()[0],
            "important": db.execute("SELECT COUNT(*) FROM notices WHERE is_important=1").fetchone()[0],
            "departments": db.execute("SELECT COUNT(DISTINCT department) FROM notices").fetchone()[0],
        }
    return render_template("dashboard.html", notices=notices, stats=stats, q=q, selected_department=department, selected_category=category, tab=tab)

@app.route("/admin/notices/new", methods=["GET", "POST"])
@admin_required
def create_notice():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        department = request.form.get("department", "")
        category = request.form.get("category", "")
        deadline = request.form.get("deadline", "")
        important = 1 if request.form.get("important") == "on" else 0
        attachment = request.files.get("attachment")
        if not title or not description or department not in DEPARTMENTS or category not in CATEGORIES:
            flash("Please complete all required fields.", "danger")
            return render_template("notice_form.html", notice=None)
        filename = None
        if attachment and attachment.filename:
            if not allowed_file(attachment.filename):
                flash("Only PDF attachments are allowed.", "danger")
                return render_template("notice_form.html", notice=None)
            filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{attachment.filename}")
            attachment.save(os.path.join(UPLOAD_FOLDER, filename))
        with get_db() as db:
            db.execute("""INSERT INTO notices(title,description,department,category,deadline,is_important,attachment,created_by,created_at)
                          VALUES(?,?,?,?,?,?,?,?,?)""",
                       (title, description, department, category, deadline, important, filename, session["user_id"], datetime.now().isoformat(timespec="minutes")))
        flash("Notice published successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template("notice_form.html", notice=None)

@app.route("/admin/notices/<int:notice_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_notice(notice_id):
    with get_db() as db:
        notice = db.execute("SELECT * FROM notices WHERE id=?", (notice_id,)).fetchone()
        if not notice: abort(404)
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            department = request.form.get("department", "")
            category = request.form.get("category", "")
            deadline = request.form.get("deadline", "")
            important = 1 if request.form.get("important") == "on" else 0
            if not title or not description or department not in DEPARTMENTS or category not in CATEGORIES:
                flash("Please complete all required fields.", "danger")
                return render_template("notice_form.html", notice=notice)
            filename = notice["attachment"]
            attachment = request.files.get("attachment")
            if attachment and attachment.filename:
                if not allowed_file(attachment.filename):
                    flash("Only PDF attachments are allowed.", "danger")
                    return render_template("notice_form.html", notice=notice)
                filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{attachment.filename}")
                attachment.save(os.path.join(UPLOAD_FOLDER, filename))
            db.execute("""UPDATE notices SET title=?,description=?,department=?,category=?,deadline=?,is_important=?,attachment=? WHERE id=?""",
                       (title, description, department, category, deadline, important, filename, notice_id))
            flash("Notice updated successfully.", "success")
            return redirect(url_for("dashboard"))
    return render_template("notice_form.html", notice=notice)

@app.route("/admin/notices/<int:notice_id>/delete", methods=["POST"])
@admin_required
def delete_notice(notice_id):
    with get_db() as db:
        notice = db.execute("SELECT attachment FROM notices WHERE id=?", (notice_id,)).fetchone()
        if not notice: abort(404)
        db.execute("DELETE FROM notices WHERE id=?", (notice_id,))
    if notice["attachment"]:
        try: os.remove(os.path.join(UPLOAD_FOLDER, notice["attachment"]))
        except OSError: pass
    flash("Notice deleted.", "success")
    return redirect(url_for("dashboard"))

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="The page or notice could not be found."), 404

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

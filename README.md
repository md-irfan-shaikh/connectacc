# CampusConnect — Virtual Department Notice Board

A full-stack academic team project built with **Python Flask, SQLite, HTML, CSS and JavaScript**.

## Features

- Student registration and login
- Administrator login with role-based access
- Admin can create, edit and delete notices
- Students see notices for their own department plus general notices
- Search by title, description or department
- Filter by department and category
- Important notice highlighting
- Deadline display
- PDF attachment upload (maximum 8 MB)
- Dashboard statistics
- SQLite database storage
- Responsive desktop and mobile UI
- Passwords stored as secure hashes, not plain text

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@campusconnect.test` | `Admin@123` |
| Student | `student@campusconnect.test` | `Student@123` |

These are demonstration credentials for local evaluation only. Change them before any real deployment.

## Run on Windows

1. Install Python 3.10 or newer.
2. Extract the ZIP file.
3. Open the project folder in VS Code.
4. Open the terminal in that folder.
5. Run:

   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```

6. Open `http://127.0.0.1:5000` in your browser.

You can also double-click `run_windows.bat`.

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`.

## Project structure

```text
virtual_department_notice_board/
│
├── app.py                 # Flask backend, routes, authentication, database
├── requirements.txt       # Python dependency
├── noticeboard.db         # Created automatically on first run
├── uploads/               # Uploaded PDF files
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── notice_form.html
│   └── error.html
└── static/
    ├── style.css
    └── app.js
```

## Three-member team division

**Member 1 — Frontend and UI**
- `templates/` pages and `static/style.css`
- Responsive layout, forms, dashboard cards
- Explain HTML structure, CSS selectors, responsive design

**Member 2 — Backend and routing**
- `app.py` Flask routes and request handling
- Login, registration, sessions and role checks
- Explain Flask, routes, GET/POST, sessions and validation

**Member 3 — Database and quality/testing**
- SQLite schema and SQL queries in `app.py`
- Notice CRUD testing, search/filter testing, PDF upload tests
- Explain tables, primary keys, foreign keys, SQL and test cases

All members should understand the complete workflow and be able to explain the main files.

## Database tables

### users
- `id` — primary key
- `name`, `email`
- `password_hash`
- `role` — admin or student
- `department`
- `created_at`

### notices
- `id` — primary key
- `title`, `description`
- `department`, `category`
- `deadline`, `is_important`, `attachment`
- `created_by` — foreign key to users
- `created_at`

## Important academic / security notes

- This is a local academic demonstration, not a production-ready campus service.
- The development server is for local testing only. Do not expose it publicly as-is.
- Before deployment, set a strong random `SECRET_KEY`, use HTTPS, add CSRF protection, configure a production WSGI server, restrict upload access, and review authentication and authorization.
- The included demo admin password is public by design; change it before any real use.
- This version uses SQLite, suitable for a small demonstration. A larger deployment could use PostgreSQL.

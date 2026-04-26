# Student Management System

A full‑stack web app built with **Python Flask + SQLite + Jinja2** that lets you
add, edit, search, and delete students, with dashboard stats (total, average
marks, top scorer).

> Created using **SQL and Flask**.
> This project was done by **Ashlin John J**.

---

## Project structure

```
flask_app/
├── app.py                  # Flask app + routes + DB init + validation
├── students.db             # Auto-created on first run
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add.html
│   └── edit.html
└── static/
    └── style.css
requirements.txt            # Python dependencies
```

## Run locally

```bash
# 1. Create a virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the app
python flask_app/app.py
```

Open http://localhost:5000 in your browser. The SQLite database
(`flask_app/students.db`) is created automatically on first run.

---

## Hosting on Netlify — important note first

**Netlify is designed for static websites and JavaScript serverless functions.
It cannot run a normal Python Flask web server, and SQLite will not work on
Netlify because the filesystem is read‑only and reset on every request.**

You have two realistic paths. Pick the one that matches what you want:

### Option A (recommended) — Use a Flask‑friendly host

These hosts run Python long‑running servers exactly like Flask expects, and
support a writable database file. The setup is much simpler than Netlify.

Best free options:

- **Render** — https://render.com (recommended)
- **Railway** — https://railway.app
- **PythonAnywhere** — https://pythonanywhere.com

Steps (Render example):

1. Push this project to a GitHub repository.
2. Sign in to https://render.com → **New** → **Web Service**.
3. Connect your GitHub repo.
4. Fill in the form:
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn --chdir flask_app app:app`
5. Click **Create Web Service**. Wait 1–2 minutes for the first deploy.
6. Open the URL Render gives you. Done.

> For Render, also add `gunicorn` to `requirements.txt`:
> ```
> flask
> gunicorn
> ```

### Option B — Deploy to Netlify (with limits)

You can deploy this on Netlify using **Netlify Functions** as the backend, but
two things change:

1. The Flask app must run inside a serverless function.
2. **SQLite must be replaced** with an external database (e.g. Neon Postgres,
   Supabase, Turso). Files written to disk will be lost between requests.

Step‑by‑step:

#### 1. Push your project to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

#### 2. Create a Netlify account and a new site

1. Go to https://app.netlify.com → **Sign up / Log in** (use GitHub for the
   easiest setup).
2. Click **Add new site** → **Import an existing project**.
3. Choose **Deploy with GitHub** → authorize Netlify → pick your repo.

#### 3. Add a `netlify.toml` at the project root

Create a file called `netlify.toml` with this content:

```toml
[build]
  command   = "pip install -r requirements.txt"
  functions = "netlify/functions"
  publish   = "flask_app/static"

[[redirects]]
  from   = "/*"
  to     = "/.netlify/functions/app/:splat"
  status = 200
```

#### 4. Wrap Flask as a Netlify Function

Create `netlify/functions/app.py`:

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import serverless_wsgi
from flask_app.app import app

def handler(event, context):
    return serverless_wsgi.handle_request(app, event, context)
```

And add `serverless-wsgi` to `requirements.txt`:

```
flask
serverless-wsgi
```

#### 5. Replace SQLite with a hosted database

Sign up for a free Postgres database (e.g. https://neon.tech) and copy its
connection string. In Netlify:

1. Open your site → **Site settings → Environment variables**.
2. Add `DATABASE_URL` with the Postgres connection string.
3. Update `flask_app/app.py` to use Postgres instead of SQLite (e.g. via
   `psycopg2` + raw SQL, or SQLAlchemy). This is required — SQLite will not
   work on Netlify.

#### 6. Set the session secret

In **Site settings → Environment variables**, add:

```
SESSION_SECRET = <a long random string>
```

#### 7. Deploy

Push to GitHub. Netlify will build and deploy automatically. Open the site URL
shown in the Netlify dashboard.

---

## Why Render/Railway is easier

| Feature                | Render / Railway        | Netlify                              |
| ---------------------- | ----------------------- | ------------------------------------ |
| Runs Flask as‑is       | Yes                     | No — must wrap as a function         |
| SQLite works           | Yes (small projects)    | No — needs external Postgres         |
| Setup time             | ~5 minutes              | ~30+ minutes (function + DB rewrite) |
| Free tier              | Yes                     | Yes (with cold starts)               |

If you don't have a strict reason to use Netlify, **Option A is the best path
for this project**.

---

## Routes

| Method | URL                | Purpose                                 |
| ------ | ------------------ | --------------------------------------- |
| GET    | `/`                | List students, search, view stats       |
| GET    | `/add`             | Show "Add student" form                 |
| POST   | `/add`             | Create a new student                    |
| GET    | `/edit/<id>`       | Show "Edit student" form                |
| POST   | `/edit/<id>`       | Update an existing student              |
| POST   | `/delete/<id>`     | Delete a student                        |

## Database schema (`students` table)

| Column | Type    | Notes                              |
| ------ | ------- | ---------------------------------- |
| id     | INTEGER | Primary key, autoincrement         |
| name   | TEXT    | Required                           |
| email  | TEXT    | Required, unique                   |
| course | TEXT    | Required                           |
| marks  | REAL    | Required, between 0 and 100        |

The table is created automatically on first run.

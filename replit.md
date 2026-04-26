# Workspace

## Overview

This workspace currently hosts a **Python Flask Student Management System** (CRUD app) at the root, alongside the original pnpm/TypeScript monorepo scaffolding.

## Active Application

- **Stack**: Python 3.11 + Flask 3 + SQLite + Jinja2
- **Entry point**: `flask_app/app.py`
- **Templates**: `flask_app/templates/` (`base.html`, `index.html`, `add.html`, `edit.html`)
- **Styles**: `flask_app/static/style.css`
- **Database**: `flask_app/students.db` (auto-created on first run)
- **Run**: workflow `Start application` → `python flask_app/app.py` (port 5000)

### Routes

- `GET  /`                       — list/search students, show stats and top scorer
- `GET  /add`, `POST /add`       — create a new student
- `GET  /edit/<id>`, `POST /edit/<id>` — update an existing student
- `POST /delete/<id>`            — delete a student

### Schema (`students` table)

| column | type    | notes                          |
| ------ | ------- | ------------------------------ |
| id     | INTEGER | primary key, autoincrement     |
| name   | TEXT    | not null                       |
| email  | TEXT    | not null, unique               |
| course | TEXT    | not null                       |
| marks  | REAL    | not null, 0 ≤ marks ≤ 100      |

### Features

- Full CRUD with server-side validation (name length, email format, marks range, unique email)
- Search bar filters by name OR course
- Dashboard stats: total students, average marks, highlighted top scorer
- Flash messages for success/error feedback
- Responsive table + form UI with custom CSS

## Original Monorepo (unused by the Flask app)

The pnpm/TypeScript monorepo (`artifacts/`, `lib/`, `scripts/`) remains in place but is not used by the Flask application. See `pnpm-workspace.yaml` for its structure.

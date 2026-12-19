# QuickDesk — Helpdesk & Ticketing Web App

A Flask-based helpdesk and support ticketing web application with user authentication, role-based access control (`End User` / `Agent`), ticket search and filtering, threaded responses, and optional email notifications.

## Overview

QuickDesk allows users to register, create support tickets, search and filter existing tickets by status, post replies, manage their profile/password, and (for Agents) update ticket statuses and manage user roles via an admin panel.

## Key Features

- **Authentication & Security:** Password hashing with Werkzeug (`generate_password_hash` / `check_password_hash`), session-based login, and password change flow.
- **Role-Based Access Control:** The first registered user is assigned the `Agent` role; subsequent users default to `End User`. Agents can change ticket statuses and manage user roles (with protection against removing the last Agent).
- **Ticket Management:** Create tickets, search titles/descriptions, filter by status, and view ticket response threads.
- **Dashboard Metrics:** Displays total tickets, total responses, and status counts.
- **Email Notifications:** Optional SMTP notification via Flask-Mail when another user posts a response on a ticket.
- **Database Flexibility:** Uses SQLite locally by default (`sqlite:///quickdesk.db`) and supports PostgreSQL via `DATABASE_URL` (automatically converts `postgres://` URLs to `postgresql://`).

## Technology Stack

- **Backend:** Python, Flask 2.0, Flask-SQLAlchemy 2.5, SQLAlchemy 1.4, Flask-Mail, Werkzeug
- **Database:** SQLite (default local) / PostgreSQL (`psycopg2-binary`)
- **Templates:** Jinja2 HTML templates (`templates/`)
- **Deployment:** Gunicorn (`Procfile` configured for platforms like Railway)

## Project Structure

```text
QuickDesk/
├── app.py             # Flask application, models, and route handlers
├── create_db.py       # Initializes database tables via db.create_all()
├── Procfile           # Gunicorn production entrypoint
├── requirements.txt   # Pinned Python dependencies
├── .env.example       # Sample environment variable template
└── templates/
    ├── admin.html
    ├── create_ticket.html
    ├── dashboard.html
    ├── login.html
    ├── profile.html
    ├── register.html
    └── ticket_detail.html
```

## Database Models

- **`User`:** `id`, `username` (unique), `email` (unique), `password` (hashed), `role` (`End User` / `Agent`)
- **`Ticket`:** `id`, `title`, `description`, `status` (default `Open`), `created_at`, `user_id`
- **`Response`:** `id`, `content`, `created_at`, `user_id`, `ticket_id`

## Routes

| Method | Route | Description |
| --- | --- | --- |
| `GET`, `POST` | `/` | Login page |
| `GET`, `POST` | `/register` | User registration |
| `GET` | `/dashboard` | Ticket list, search, status filter, and counts |
| `GET`, `POST` | `/create-ticket` | Create a new support ticket |
| `GET`, `POST` | `/ticket/<ticket_id>` | View ticket details and post responses |
| `POST` | `/ticket/<ticket_id>/update_status` | Update ticket status (`Agent` only) |
| `GET` | `/profile` | View logged-in user profile |
| `POST` | `/profile/change_password` | Change account password |
| `GET` | `/admin` | Admin user list (`Agent` only) |
| `POST` | `/admin/change_role/<user_id>` | Update a user's role (`Agent` only) |
| `GET` | `/logout` | Clear session and log out |

## Getting Started

### Prerequisites

- Python 3.9+ (Flask 2.0 / SQLAlchemy 1.4 compatibility)
- `pip`

### Installation

```bash
git clone https://github.com/janithe36/QuickDesk.git
cd QuickDesk
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` and set your values:

| Variable | Default | Description |
| --- | --- | --- |
| `SECRET_KEY` | `your-secret-key` (change in production!) | Flask session signing key |
| `DATABASE_URL` | `sqlite:///quickdesk.db` | SQLAlchemy database URI |
| `MAIL_SERVER` | `smtp.gmail.com` | SMTP server host |
| `MAIL_PORT` | `587` | SMTP server port |
| `MAIL_USE_TLS` | `True` | Enable TLS for SMTP |
| `MAIL_USERNAME` | *(none)* | SMTP username / sender email |
| `MAIL_PASSWORD` | *(none)* | SMTP password or app password |
| `PORT` | `5000` | Port when running `app.py` directly |

> **Note:** `python-dotenv` is listed in `requirements.txt`, though `app.py` currently reads `os.getenv(...)` directly from the shell environment. Export variables in your shell/host or call `load_dotenv()` if loading from a `.env` file locally.

### Initialize Database & Run

```bash
python create_db.py
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

For production via Gunicorn (as configured in `Procfile`):

```bash
gunicorn app:app
```

## Security & Maintenance Notes

- Previously tracked bytecode (`__pycache__/app.cpython-310.pyc`) and local SQLite database (`instance/quickdesk.db`) have been removed from Git tracking and added to `.gitignore`.
- Always set a strong random `SECRET_KEY` in production rather than relying on the fallback default.
- Consider upgrading pinned dependencies (`Flask`, `SQLAlchemy`, `Werkzeug`) when actively maintaining the app.

## Author

- **Mahinder (Jani)** — [@janithe36](https://github.com/janithe36)

## License

No license file has been added yet. Confirm the intended license before redistributing.

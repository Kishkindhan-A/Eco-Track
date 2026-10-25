<p align="center">
  <img src="static/images/logo.png" alt="EcoTrack logo" width="88">
</p>
<h1 align="center">EcoTrack</h1>
<p align="center"><strong>Small steps. Lasting impact.</strong><br>Track your carbon footprint, build better habits, and see your progress.</p>
<p align="center">
  <a href="https://github.com/Kishkindhan-A/Eco-Track/actions/workflows/ci.yml"><img src="https://github.com/Kishkindhan-A/Eco-Track/actions/workflows/ci.yml/badge.svg" alt="Tests and dependency security"></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/Flask-3.1-3B7A57?logo=flask&logoColor=white" alt="Flask 3.1">
  <img src="https://img.shields.io/badge/UI-Playwright%20tested-2EAD33?logo=playwright&logoColor=white" alt="Playwright tested">
</p>

EcoTrack is a Flask web application for understanding the estimated carbon impact of transport, electricity, food, waste, and shopping. It combines activity tracking, charts, practical recommendations, personal goals, and community challenges in a responsive green interface.

[Features](#features) · [Preview](#preview) · [Quick start](#quick-start) · [Configuration](#configuration) · [Testing](#testing) · [Deployment](#deployment)

## Features

| Area | What you can do |
| --- | --- |
| Public calculator | Estimate a trip's emissions without an account and compare transport options. |
| Activity tracking | Calculate and save activities across five categories, add notes, and delete entries. |
| Dashboard | See daily, weekly, and monthly totals, an eco score, charts, badges, and quick actions. New accounts get prompts to start tracking. |
| Progress and tips | Explore emission trends and rule-based recommendations informed by your logged habits. |
| Goals and challenges | Set reduction targets, join challenges, and earn points and badges. |
| Personal data | Update your profile, view the leaderboard, and download your own activity history as CSV. |
| Account access | Register, verify email, sign in, toggle password visibility, and log out. |
| Admin portal | Manage users, emission factors, recommendations, challenges, announcements, analytics, and audit logs. |
| Responsive UI | Use navigation and forms on desktop or mobile, with keyboard focus styles and reduced-motion support. |

Emission calculations are estimates based on the app's configured factors. Actual emissions vary by activity and region. Recommendations use weighted rules; no external AI service or API key is required.

## Preview

Screenshots below were captured with Playwright using an isolated test database. Sample account content is test data.

### Landing page

![EcoTrack landing page with public commute calculator](docs/screenshots/landing-desktop.png)

### Dashboard

![EcoTrack dashboard with quick actions and first-use prompts](docs/screenshots/dashboard-desktop.png)

<details>
<summary>Mobile dashboard</summary>

<img src="docs/screenshots/dashboard-mobile.png" alt="Responsive EcoTrack dashboard" width="320">

</details>

## Quick start

### 1. Clone and install

Use Python 3.12+ and Git. CI currently runs on Python 3.12.

```bash
git clone https://github.com/Kishkindhan-A/Eco-Track.git
cd Eco-Track
python -m venv venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source venv/bin/activate
```

```bash
python -m pip install -r requirements.txt
```

### 2. Configure the environment

Copy `.env.example` to `.env`:

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Generate a signing secret and put the output in `SECRET_KEY` inside `.env`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `MAIL_USERNAME` and `MAIL_PASSWORD` to enable verification emails. For Gmail, use an [App Password](https://myaccount.google.com/apppasswords) rather than your regular account password.

For local development without email delivery, set `ALLOW_LOCAL_VERIFICATION=true` in `.env`. This exposes verification links on the local pending page; use only in a private development environment. Production ignores this setting.

### 3. Create an administrator

```bash
python manage.py create-admin --email you@example.com --username admin
```

The command prompts privately for a password and confirmation. Use 15 to 128 characters. **There is no default administrator or shared password.** Administrator accounts created through this command are verified and ready to sign in.

### 4. Run

```bash
python -m flask --app app run --port 5000
```

Open [EcoTrack locally](http://127.0.0.1:5000). The app creates its SQLite database and seeds initial emission factors, recommendations, and challenges on startup.

## Configuration

Values are loaded from the environment and `.env`; existing environment variables take precedence.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `development` locally; `production` enables secure cookies and HSTS. |
| `SECRET_KEY` | Session and verification-link signing key. Required in production; local development generates `.local-secret` if omitted. |
| `DATABASE_URL` | PostgreSQL connection string in production. Defaults to the local `carbon_tracker.db` SQLite database. |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | SMTP credentials for verification email. |
| `MAIL_SERVER`, `MAIL_PORT` | Default to `smtp.gmail.com` and `587`. |
| `MAIL_USE_TLS`, `MAIL_USE_SSL` | Default to `true` and `false`, respectively. |
| `MAIL_DEFAULT_SENDER` | Optional sender address; otherwise uses the mail username or app fallback. |
| `ADMIN_EMAIL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Optional one-time admin provisioning for a new email. Username defaults to `admin`; provisioning requires a password of at least 15 characters. Remove the password after provisioning. |
| `ALLOW_LOCAL_VERIFICATION` | Defaults to `false`. Enables local verification links outside production only. |

To recover an existing account's password from the server:

```bash
python manage.py reset-password --email you@example.com
```

This is an operator command; the app does not provide a self-service password-reset email flow.

## Admin portal

Sign in as a verified, active administrator and use the **Admin** button or visit `/admin/`. An existing administrator can grant or revoke roles. Public registration never grants admin access based on an email address.

| Page | Path |
| --- | --- |
| Dashboard | `/admin/` |
| Users | `/admin/users` |
| Emission factors | `/admin/emission-factors` |
| Recommendations | `/admin/recommendations` |
| Challenges | `/admin/challenges` |
| Announcements | `/admin/notifications` |
| Analytics and exports | `/admin/analytics` |

## Security

- Passwords are stored as Werkzeug hashes. Public registration accepts passwords of 15 to 128 characters.
- Cookie-authenticated writes require CSRF protection, including JSON APIs and logout.
- Email-verification links are signed, single-use, and expire after one hour.
- Authentication endpoints have database-backed limits of 20 requests per IP or identifier per 15 minutes.
- Suspended or unverified accounts cannot retain authenticated access.
- Login redirects are restricted to local paths.
- Response headers include a Content Security Policy, frame protection, MIME protection, and a referrer policy. Production adds HSTS and secure cookies.
- User CSV export is scoped to the signed-in account and escapes spreadsheet formula prefixes.
- Activity notes are escaped when displayed in the calculator.
- `.env`, databases, `.local-secret`, `.local-credentials*`, and browser artifacts are excluded from Git.

The current CSP permits inline scripts and styles for the existing templates. Nonce-based CSP, MFA, and a dedicated distributed rate limiter remain further hardening options. Configure trusted proxies deliberately; the limiter does not trust forwarded IP headers. Back up the database before upgrades; automatic table creation does not replace schema migrations.

Implementation references: [Flask security guidance](https://flask.palletsprojects.com/en/stable/web-security/) and [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).

## Testing

### Backend and security tests

```bash
python -m unittest discover -s tests -v
```

The current suite contains **40 tests**, covering calculations, recommendations, registration, verification, access control, CSRF, redirects, throttling, page rendering, and CSV isolation.

### Playwright browser tests

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

On Linux CI, install Chromium system dependencies with `python -m playwright install --with-deps chromium`.

The browser test starts a separate server on port **5001** with a temporary SQLite database and generated test credentials. It checks the public estimator, login, password toggle, activity creation and deletion, note escaping, CSV download, goal creation, main pages, mobile navigation, and JavaScript errors. Screenshots are written to `artifacts/`; your local account and activity history are unchanged.

### Dependency audit and CI

```bash
python -m pip install pip-audit
python -m pip_audit -r requirements.txt
```

[GitHub Actions](https://github.com/Kishkindhan-A/Eco-Track/actions/workflows/ci.yml) runs backend tests, the dependency audit, and Playwright on pushes and pull requests, then uploads browser screenshots. Check the linked run for the latest result.

## Deployment

The repository includes a [Render Blueprint](render.yaml) with a Python web service, Gunicorn startup command, and PostgreSQL database configuration.

1. Connect this repository to a Render Blueprint and review the resource settings for your account.
2. Set working SMTP credentials and the optional initial administrator variables. The Blueprint generates `SECRET_KEY` and connects `DATABASE_URL`.
3. Keep `APP_ENV=production` and serve the application through HTTPS; production cookies require it.
4. After provisioning, remove `ADMIN_PASSWORD`. Validate sign-in, verification email delivery, activity logging, exports, and admin access on the deployed URL.

The configured Linux startup command is:

```bash
gunicorn app:app --bind 0.0.0.0:$PORT
```

The included database configuration requests the `free` plan; adjust it if unavailable for your account. A production deployment and working SMTP service must be configured separately. Charts, fonts, and icons load from external CDNs and require network access.

## Project structure

```text
Eco-Track/
|-- app.py                       # Application factory, routes, initial seed data
|-- admin.py                     # Admin blueprint and management routes
|-- models.py                    # SQLAlchemy data models
|-- config.py                    # Environment, database, mail, session configuration
|-- security.py                  # Authentication throttling and response headers
|-- manage.py                    # Private admin provisioning and password recovery
|-- carbon_engine.py             # Emission factors and calculations
|-- recommendation_engine.py     # Rule-based recommendations
|-- requirements.txt             # Pinned runtime dependencies
|-- render.yaml / build.sh       # Deployment configuration
|-- .env.example                 # Environment template
|-- .github/workflows/ci.yml     # Tests, audit, browser validation
|-- static/
|   |-- css/style.css            # Base styles
|   |-- css/refresh.css          # Refreshed responsive theme
|   |-- js/app.js                # Shared navigation and interactions
|   `-- images/logo.png
|-- templates/                   # Public and authenticated Jinja pages
|   `-- admin/                   # Admin portal pages
|-- tests/
|   |-- test_carbon_engine.py
|   |-- test_routes.py
|   |-- test_security.py
|   `-- browser_smoke.py
`-- docs/
    |-- SRS.md                   # Requirements document
    |-- diagrams.md              # Design diagrams
    `-- screenshots/             # README preview images
```

## API reference

All endpoints below require login. Write requests also require a valid CSRF token; JavaScript clients send it in the `X-CSRFToken` header. Administrator exports additionally require admin access.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/calculate` | Calculate and save an activity. |
| `GET` | `/api/activities/recent` | Return the current user's ten most recent activities. |
| `DELETE` | `/api/activities/<id>` | Delete an activity owned by the current user. |
| `GET` | `/api/activities/export` | Download the current user's activity history as CSV. |
| `POST` | `/api/goals/<id>/complete` | Mark a goal complete. |
| `GET` | `/admin/analytics/export-users` | Export users for administrators. |
| `GET` | `/admin/analytics/export-activities` | Export activities for administrators. |

## Contributing

Keep changes focused, add appropriate regression coverage, and run backend tests and the browser smoke test before opening a pull request. Never include passwords, mail credentials, local databases, or real user exports in commits.

## Author

Developed by **K. Kishkindhan**. [Repository](https://github.com/Kishkindhan-A/Eco-Track)

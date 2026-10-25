<p align="center">
  <img src="static/images/logo.png" alt="EcoTrack Logo" width="100" height="100" style="border-radius: 20px;">
</p>

<h1 align="center">🌍 EcoTrack — Carbon Footprint Tracker</h1>

<p align="center">
  <strong>Track, understand, and reduce your carbon footprint through simple actions and personalized insights.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3.1-green?logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
  <img src="https://img.shields.io/badge/Deploy-Render-46E3B7?logo=render&logoColor=white" alt="Render">
</p>

---

## 📋 Table of Contents

- [Problem Statement](#-problem-statement)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation & Setup](#-installation--setup)
- [Deployment](#-deployment)
- [Admin Portal](#-admin-portal)
- [Screenshots](#-screenshots)
- [API Endpoints](#-api-endpoints)
- [Database Schema](#-database-schema)
- [Testing](#-testing)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 Problem Statement

Climate change is one of the most pressing challenges of our time. Many individuals are unaware of their daily carbon footprint and lack actionable insights to reduce it. **EcoTrack** bridges this gap by providing a comprehensive platform that helps users:

- **Track** daily carbon emissions from transport, electricity, food, waste, and shopping
- **Analyze** habits through interactive charts and progress reports
- **Reduce** their footprint with AI-powered, personalized eco-friendly recommendations
- **Stay motivated** through gamification — eco points, badges, goals, and leaderboards

---

## ✨ Features

### 👤 User Portal

| Feature | Description |
|---------|-------------|
| **Registration & Login** | Secure authentication with email verification via Gmail SMTP |
| **Carbon Calculator** | Log activities across 5 categories with real-time emission estimation |
| **Dashboard** | Personalized overview with daily/weekly/monthly stats, eco score, charts |
| **Progress Reports** | Interactive line, bar, and area charts showing emission trends over time |
| **Recommendations** | AI-powered personalized tips based on user habits + category-wise suggestions |
| **Goal Setting** | Create carbon reduction goals with progress tracking |
| **Gamification** | Earn eco points and badges for tracking activities and hitting milestones |
| **Leaderboard** | Compete with other users on eco points |
| **Profile Management** | Update personal info, view badges and account summary |

### 🛡️ Admin Portal

| Feature | Description |
|---------|-------------|
| **Admin Dashboard** | Platform-wide stats — total users, CO₂ tracked, avg footprint, growth charts |
| **User Management** | Search, view, suspend/activate, grant/revoke admin, delete users |
| **Emission Factors** | CRUD management of carbon calculation factors (no code changes needed) |
| **Recommendation Management** | Create, update, categorize eco-friendly tips |
| **Challenges & Rewards** | Create weekly/monthly eco challenges with reward points |
| **Notifications** | Send global announcements, tips, reminders to all users |
| **Analytics & Reports** | User growth trends, top users, category breakdown, CSV export |
| **Audit Logging** | Track all admin actions for accountability |

---

## 🏗️ System Architecture

```
                    ┌──────────────────┐
                    │   User Portal    │
                    │  (Flask + Jinja) │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  Flask Backend   │
                    │   (app.py)       │
                    └────────┬─────────┘
                             │
      ┌──────────────────────┼────────────────────┐
      │                      │                    │
      ▼                      ▼                    ▼
┌─────────────┐    ┌────────────────┐    ┌───────────────┐
│ Carbon Calc │    │ Recommendation │    │  Flask-Mail   │
│   Engine    │    │    Engine      │    │ (Gmail SMTP)  │
└─────────────┘    └────────────────┘    └───────────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │    Database      │
                    │ SQLite / PostgreSQL │
                    └────────┬─────────┘
                             ▲
                             │
                    ┌────────┴─────────┐
                    │   Admin Portal   │
                    │  (admin.py BP)   │
                    └──────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, Flask 3.1 |
| **Database** | SQLite (dev) / PostgreSQL (production) |
| **ORM** | Flask-SQLAlchemy |
| **Auth** | Flask-Login + Flask-WTF (CSRF) |
| **Email** | Flask-Mail (Gmail SMTP) |
| **Frontend** | Jinja2 Templates, Vanilla CSS, JavaScript |
| **Icons** | Remix Icon (CDN) |
| **Charts** | Chart.js 4.4 |
| **Fonts** | Google Fonts (Inter, Outfit) |
| **Deployment** | Render (Gunicorn + PostgreSQL) |
| **ML** | scikit-learn (recommendation engine) |

---

## 📁 Project Structure

```
ecotrack/
├── app.py                    # Main Flask app (routes, factory)
├── admin.py                  # Admin Blueprint (all admin routes)
├── models.py                 # Database models (User, Activity, etc.)
├── config.py                 # App configuration
├── carbon_engine.py          # Emission calculation engine
├── recommendation_engine.py  # AI recommendation engine
├── requirements.txt          # Python dependencies
├── render.yaml               # Render deployment config
├── build.sh                  # Render build script
├── .env.example              # Environment variable template
├── .gitignore
│
├── static/
│   ├── css/style.css         # Full design system (2000+ lines)
│   ├── js/app.js             # Frontend JavaScript
│   └── images/logo.png       # EcoTrack logo
│
├── templates/
│   ├── base.html             # User layout (navbar, footer)
│   ├── index.html            # Landing page
│   ├── login.html            # Login form
│   ├── register.html         # Registration form
│   ├── verification_pending.html
│   ├── email_verify.html     # Verification email template
│   ├── dashboard.html        # User dashboard
│   ├── calculator.html       # Carbon calculator
│   ├── recommendations.html  # Eco tips
│   ├── progress.html         # Progress reports
│   ├── goals.html            # Goal management
│   ├── leaderboard.html      # Eco leaderboard
│   ├── profile.html          # User profile
│   │
│   └── admin/                # Admin Portal templates
│       ├── admin_base.html   # Admin layout (sidebar)
│       ├── dashboard.html    # Admin dashboard
│       ├── users.html        # User management
│       ├── user_detail.html  # User detail view
│       ├── emission_factors.html
│       ├── recommendations.html
│       ├── challenges.html
│       ├── notifications.html
│       └── analytics.html
│
├── tests/
│   └── test_carbon_engine.py # Unit tests
│
└── docs/
    ├── SRS.md                # Software Requirements Specification
    └── diagrams.md           # UML Diagrams
```

---

## 🚀 Installation & Setup

### Prerequisites

- Python 3.10+
- Git
- Gmail account with [App Password](https://myaccount.google.com/apppasswords) (for email verification)

### Local Development

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/ecotrack.git
cd ecotrack

# 2. Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set environment variables
# Windows PowerShell:
$env:MAIL_USERNAME="your-email@gmail.com"
$env:MAIL_PASSWORD="your-gmail-app-password"

# macOS/Linux:
export MAIL_USERNAME="your-email@gmail.com"
export MAIL_PASSWORD="your-gmail-app-password"

# 5. Run the application
python app.py
```

The app will be running at **http://127.0.0.1:5000**

### Default Admin Account

| Field | Value |
|-------|-------|
| Username | `admin` |
| Password | Set privately using `python manage.py create-admin --email you@example.com` |

> ⚠️ **Change the admin password after first login in production.**

---

## ☁️ Deployment

### Deploy to Render (Recommended)

1. **Push to GitHub**
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/ecotrack.git
   git branch -M main
   git push -u origin main
   ```

2. **Deploy on Render**
   - Go to [render.com](https://render.com) → Sign up with GitHub
   - Click **New +** → **Blueprint**
   - Connect your `ecotrack` repository
   - Render auto-detects `render.yaml` and creates:
     - ✅ Web Service (Python + Gunicorn)
     - ✅ PostgreSQL Database (free tier)
   - Set environment variables:
     - `MAIL_USERNAME` = your Gmail address
     - `MAIL_PASSWORD` = your Gmail App Password
   - Click **Apply** → Wait ~3-5 minutes

3. Your app will be live at `https://ecotrack-xxxx.onrender.com` 🎉

---

## 🛡️ Admin Portal

Access the admin portal by:

1. Log in with admin credentials
2. Click the purple **🛡️ Admin** badge in the navbar
3. Or navigate directly to `/admin/`

### Admin Pages

| Page | URL | Description |
|------|-----|-------------|
| Dashboard | `/admin/` | Platform overview with stats and charts |
| Users | `/admin/users` | Search, manage, suspend/delete users |
| Emission Factors | `/admin/emission-factors` | CRUD carbon calculation factors |
| Recommendations | `/admin/recommendations` | Manage eco tips |
| Challenges | `/admin/challenges` | Create eco challenges & rewards |
| Notifications | `/admin/notifications` | Send announcements to users |
| Analytics | `/admin/analytics` | Charts, reports, CSV export |

---

## 📸 Screenshots

### Landing Page
> Premium dark theme with glassmorphism, gradient animations, and feature cards.

### User Dashboard
> Personalized stats, weekly trend chart, category breakdown, eco score, tips, and badges.

### Carbon Calculator
> 5-category tabs (Transport, Electricity, Food, Waste, Shopping) with live emission preview.

### Admin Dashboard
> Platform-wide stats with user growth chart, emission sources, and audit log.

### Admin User Management
> Searchable user table with status badges and action buttons.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/calculate` | Calculate and log carbon emission |
| `GET` | `/api/activities/recent` | Get recent user activities |
| `DELETE` | `/api/activities/<id>` | Delete an activity |
| `POST` | `/api/goals/<id>/complete` | Mark a goal as complete |
| `GET` | `/admin/analytics/export-users` | Export users as CSV |
| `GET` | `/admin/analytics/export-activities` | Export activities as CSV |

---

## 🗄️ Database Schema

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│    Users     │────→│  Activities  │     │    Goals     │
│──────────────│     │──────────────│     │──────────────│
│ id           │     │ id           │     │ id           │
│ username     │     │ user_id (FK) │     │ user_id (FK) │
│ email        │     │ category     │     │ title        │
│ password     │     │ activity_type│     │ target_kg    │
│ is_admin     │     │ carbon_kg    │     │ status       │
│ is_verified  │     │ date         │     │ start/end    │
│ is_suspended │     └──────────────┘     └──────────────┘
│ eco_points   │
└──────┬───────┘     ┌──────────────┐     ┌──────────────┐
       │             │CarbonRecords │     │    Badges    │
       └────────────→│──────────────│     │──────────────│
                     │ daily totals │     │ user_id (FK) │
                     │ per category │     │ name, icon   │
                     └──────────────┘     └──────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│EmissionFactor│     │  Challenges  │     │Notifications │
│──────────────│     │──────────────│     │──────────────│
│ category     │     │ title        │     │ title        │
│ activity_type│     │ category     │     │ message      │
│ factor       │     │ reward_pts   │     │ type         │
│ unit, label  │     │ status       │     │ created_by   │
└──────────────┘     └──────────────┘     └──────────────┘

┌──────────────┐     ┌──────────────┐
│Recommendation│     │  AuditLog    │
│──────────────│     │──────────────│
│ category     │     │ admin_id     │
│ title        │     │ action       │
│ savings_kg   │     │ target_type  │
│ difficulty   │     │ details      │
└──────────────┘     └──────────────┘
```

---

## 🧪 Testing

```bash
# Run unit tests
python -m unittest tests.test_carbon_engine -v

# Expected output: 21 tests passed
```

---

## 🌱 Carbon Emission Categories

| Category | Example Activities | Unit |
|----------|-------------------|------|
| 🚗 Transport | Car (Petrol/Diesel/Electric), Bus, Train, Flight, Bicycle | km |
| ⚡ Electricity | Grid electricity, Solar, AC, Heating | kWh / hours |
| 🍽️ Food | Beef, Chicken, Fish, Vegetables, Dairy, Rice | kg |
| 🗑️ Waste | Landfill, Recycling, Composting, E-waste | kg |
| 🛍️ Shopping | Clothing, Electronics, Furniture, Books | items |

---

## 🏆 Gamification System

| Feature | How It Works |
|---------|-------------|
| **Eco Points** | Earn points by logging activities and completing goals |
| **Badges** | Unlock achievements like "Green Starter", "Carbon Tracker" |
| **Leaderboard** | Compete with other users globally |
| **Challenges** | Admin-created eco challenges with reward points |
| **Goals** | Personal carbon reduction targets with progress tracking |

---

## 👥 Team

- **Developer** — K. Kishkindhan

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

<p align="center">
  <strong>🌿 EcoTrack — Making the planet greener, one step at a time.</strong>
</p>


## Secure setup

Use Python 3.12+ and a virtual environment, then `pip install -r requirements.txt`.
Copy `.env.example` to `.env`, generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`, and configure SMTP before accepting registrations.
Start locally with `python -m flask --app app run --port 5000`.
Create your administrator with `python manage.py create-admin --email you@example.com`.
Recover a password locally with `python manage.py reset-password --email you@example.com`.
Both commands prompt privately for the new password. No default administrator is created.
An existing administrator must grant admin roles; registration never grants privileges by email address.

For production, set `APP_ENV=production`, a random `SECRET_KEY`, `DATABASE_URL`, and working `MAIL_USERNAME` / `MAIL_PASSWORD`.
Serve over HTTPS with Gunicorn on Linux. Secure cookies require HTTPS.
Optional `ADMIN_EMAIL`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` bootstrap a new administrator once; remove the password from the environment after provisioning.
Never commit `.env`, databases, `.local-secret`, or `.local-credentials*`.
Local verification links are disabled by default; `ALLOW_LOCAL_VERIFICATION=true` enables them only outside production.
Verification links expire after one hour and can be used only once.

Run all checks with `python -m unittest discover -s tests -v` and `pip-audit -r requirements.txt`.
CI runs both on pushes and pull requests. Back up the database before upgrades.
Rate limiting uses the shared SQL database and allows 20 authentication requests per IP or identifier per 15 minutes.
At larger scale use a dedicated distributed limiter and configure trusted reverse proxies carefully.
The CSP retains inline script/style support for the existing templates; nonce-based CSP and MFA are future hardening work.
SMTP delivery and production hosting must be validated using the deployment provider's credentials.

Security resources:
- Flask: https://flask.palletsprojects.com/en/stable/web-security/
- OWASP Authentication: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html


## Browser validation

The refreshed UI includes a public commute estimator, responsive navigation, dashboard shortcuts, first-use chart prompts, password visibility controls, and a personal CSV export.
Run `pip install playwright`, `python -m playwright install chromium`, and `python tests/browser_smoke.py`.
The browser test launches a separate server on port 5001 with a temporary database; it never changes your local accounts or activity history. Screenshots are saved in the ignored `artifacts/` folder.

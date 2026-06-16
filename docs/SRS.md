# Software Requirements Specification (SRS)
## EcoTrack — Carbon Footprint Tracker

### Document Version: 1.0
### Date: June 2026

---

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for **EcoTrack**, a web-based Carbon Footprint Tracker application. It is intended for developers, testers, and project stakeholders.

### 1.2 Scope
EcoTrack enables individuals to calculate, track, and reduce their carbon footprint through an intuitive web interface. The system provides personalized eco-friendly recommendations based on user activity patterns.

### 1.3 Definitions
| Term | Definition |
|------|-----------|
| Carbon Footprint | Total greenhouse gases (measured in CO₂ equivalents) produced by human activities |
| Emission Factor | A coefficient relating the amount of CO₂ emitted per unit of activity |
| Eco Score | A 0-100 rating of a user's environmental impact relative to global averages |

---

## 2. Overall Description

### 2.1 Product Perspective
EcoTrack is a standalone web application built using Flask (Python) for the backend and vanilla HTML/CSS/JS for the frontend, with SQLite as the database.

### 2.2 Product Functions
1. User Registration and Authentication
2. Carbon Footprint Calculation
3. Activity Tracking (Transport, Electricity, Food, Waste, Shopping)
4. Personalized Eco Recommendations
5. Interactive Dashboard & Reports
6. Goal Setting and Tracking
7. Gamification (Eco Points, Badges, Leaderboard)

### 2.3 User Characteristics
- **Primary Users**: College students, young professionals, and environmentally conscious individuals
- **Technical Level**: Basic internet and computer literacy

### 2.4 Constraints
- The application uses SQLite (single-file database), limiting concurrent write operations
- Emission factors are based on published averages and may not reflect individual circumstances precisely

---

## 3. Functional Requirements

### 3.1 User Authentication (FR-001)
| ID | Requirement |
|----|-------------|
| FR-001.1 | The system shall allow users to register with username, email, and password |
| FR-001.2 | The system shall validate that usernames and emails are unique |
| FR-001.3 | The system shall hash passwords before storing them |
| FR-001.4 | The system shall allow users to log in with username and password |
| FR-001.5 | The system shall support session-based authentication |

### 3.2 Carbon Calculator (FR-002)
| ID | Requirement |
|----|-------------|
| FR-002.1 | The system shall allow users to select an activity category |
| FR-002.2 | The system shall calculate CO₂ emissions using standardized emission factors |
| FR-002.3 | The system shall display a live preview of estimated emissions |
| FR-002.4 | The system shall store logged activities in the database |
| FR-002.5 | The system shall update daily aggregated records automatically |

### 3.3 Dashboard (FR-003)
| ID | Requirement |
|----|-------------|
| FR-003.1 | The system shall display today's, weekly, and monthly carbon totals |
| FR-003.2 | The system shall render a weekly bar chart of emissions |
| FR-003.3 | The system shall render a doughnut chart of category breakdown |
| FR-003.4 | The system shall display an Eco Score (0-100) |
| FR-003.5 | The system shall show weekly eco tips |

### 3.4 Recommendations (FR-004)
| ID | Requirement |
|----|-------------|
| FR-004.1 | The system shall generate personalized recommendations based on user activity |
| FR-004.2 | The system shall rank recommendations by relevance score |
| FR-004.3 | The system shall display all available recommendations grouped by category |
| FR-004.4 | Each recommendation shall show estimated CO₂ savings and difficulty level |

### 3.5 Goal Setting (FR-005)
| ID | Requirement |
|----|-------------|
| FR-005.1 | The system shall allow users to create carbon reduction goals |
| FR-005.2 | The system shall track goal progress with a visual progress bar |
| FR-005.3 | The system shall allow users to mark goals as completed |
| FR-005.4 | The system shall provide suggested goals |

### 3.6 Gamification (FR-006)
| ID | Requirement |
|----|-------------|
| FR-006.1 | The system shall award Eco Points for logging activities |
| FR-006.2 | The system shall award badges based on milestones |
| FR-006.3 | The system shall display a leaderboard of users ranked by points |

---

## 4. Non-Functional Requirements

| ID | Requirement | Category |
|----|-------------|----------|
| NFR-001 | Page load time shall be under 2 seconds | Performance |
| NFR-002 | The UI shall be responsive and work on mobile devices | Usability |
| NFR-003 | Passwords shall be hashed using Werkzeug's PBKDF2 | Security |
| NFR-004 | CSRF protection shall be enabled on all forms | Security |
| NFR-005 | The application shall work offline with SQLite | Reliability |
| NFR-006 | The design shall use modern aesthetics (dark mode, gradients) | Usability |

---

## 5. System Interfaces

### 5.1 User Interface
- Responsive web pages served via Flask/Jinja2 templates
- Chart.js for interactive data visualization
- CSS-based animations and glassmorphism effects

### 5.2 Software Interfaces
- **Flask**: Web framework
- **SQLAlchemy**: ORM for database operations
- **Flask-Login**: Session management
- **Chart.js**: Client-side charting library

### 5.3 Database Interface
- SQLite 3 via SQLAlchemy ORM
- Tables: users, activities, carbon_records, recommendations, goals, badges

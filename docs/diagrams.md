# UML & System Architecture Diagrams
## EcoTrack — Carbon Footprint Tracker

All diagrams use Mermaid.js syntax for easy rendering in Markdown viewers.

---

## 1. System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        A[Web Browser] --> B[HTML/CSS/JS Frontend]
        B --> C[Chart.js Visualizations]
    end

    subgraph "Application Layer"
        D[Flask Web Server]
        D --> E[Authentication Module]
        D --> F[Carbon Calculation Engine]
        D --> G[Recommendation Engine]
        D --> H[Report Generation Module]
    end

    subgraph "Data Layer"
        I[(SQLite Database)]
        J[SQLAlchemy ORM]
        J --> I
    end

    B <-->|HTTP/JSON| D
    E --> J
    F --> J
    G --> J
    H --> J

    style A fill:#1a2332,stroke:#10b981,color:#f1f5f9
    style D fill:#064e3b,stroke:#34d399,color:#f1f5f9
    style I fill:#1a2332,stroke:#f59e0b,color:#f1f5f9
```

---

## 2. Use Case Diagram

```mermaid
graph LR
    User((User))

    User --> UC1[Register Account]
    User --> UC2[Login/Logout]
    User --> UC3[Calculate Carbon Footprint]
    User --> UC4[Log Activity]
    User --> UC5[View Dashboard]
    User --> UC6[View Recommendations]
    User --> UC7[Set Carbon Goals]
    User --> UC8[Track Progress]
    User --> UC9[View Leaderboard]
    User --> UC10[Edit Profile]
    User --> UC11[Earn Badges]

    UC3 --> UC4
    UC4 --> UC11
    UC7 --> UC8

    style User fill:#059669,stroke:#34d399,color:#fff
```

---

## 3. Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +string username
        +string email
        +string password_hash
        +string full_name
        +string location
        +int eco_points
        +datetime created_at
        +set_password(password)
        +check_password(password) bool
    }

    class Activity {
        +int id
        +int user_id
        +string category
        +string activity_type
        +float value
        +string unit
        +float carbon_kg
        +date date
        +string notes
        +datetime created_at
    }

    class CarbonRecord {
        +int id
        +int user_id
        +date date
        +float transport_kg
        +float electricity_kg
        +float food_kg
        +float waste_kg
        +float shopping_kg
        +float total_kg
    }

    class Recommendation {
        +int id
        +string category
        +string title
        +string description
        +float potential_savings_kg
        +string difficulty
        +string icon
    }

    class Goal {
        +int id
        +int user_id
        +string title
        +float target_reduction_kg
        +float current_reduction_kg
        +date start_date
        +date end_date
        +string status
        +progress_percent() float
    }

    class Badge {
        +int id
        +int user_id
        +string name
        +string description
        +string icon
        +datetime earned_at
    }

    class CarbonEngine {
        +calculate_emission(category, type, value) dict
        +calculate_eco_score(total_daily_kg) int
        +get_emission_factors_json() dict
    }

    class RecommendationEngine {
        +get_personalized_recommendations(activities) list
        +get_weekly_tips(activities) list
        +get_all_recommendations_by_category() dict
    }

    User "1" --> "*" Activity : logs
    User "1" --> "*" CarbonRecord : has
    User "1" --> "*" Goal : sets
    User "1" --> "*" Badge : earns
    CarbonEngine ..> Activity : calculates for
    RecommendationEngine ..> Activity : analyzes
```

---

## 4. Sequence Diagram — Log Activity Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend (JS)
    participant S as Flask Server
    participant CE as Carbon Engine
    participant DB as SQLite Database

    U->>F: Select category & activity type
    F->>F: Show live preview (local calc)
    U->>F: Enter quantity & submit
    F->>S: POST /api/calculate (JSON)
    S->>CE: calculate_emission(category, type, value)
    CE-->>S: {carbon_kg, unit, factor}
    S->>DB: INSERT INTO activities
    S->>DB: UPDATE carbon_records (daily aggregate)
    S->>DB: UPDATE users.eco_points
    S->>S: check_and_award_badges()
    S-->>F: {success, carbon_kg, daily_total, eco_points}
    F->>F: Show result card
    F->>S: GET /api/activities/recent
    S->>DB: SELECT recent activities
    DB-->>S: Activity list
    S-->>F: JSON activity list
    F->>F: Render activity list
```

---

## 5. Activity Diagram — User Registration Flow

```mermaid
flowchart TD
    A([Start]) --> B[User visits /register]
    B --> C[Fill registration form]
    C --> D{Form valid?}
    D -->|No| E[Show validation errors]
    E --> C
    D -->|Yes| F{Username/Email unique?}
    F -->|No| G[Show duplicate error]
    G --> C
    F -->|Yes| H[Hash password]
    H --> I[Create User in DB]
    I --> J[Award 'Green Starter' badge]
    J --> K[Auto-login user]
    K --> L[Redirect to Dashboard]
    L --> M([End])
```

---

## 6. Data Flow Diagram (DFD) — Level 0

```mermaid
flowchart LR
    U((User)) -->|Activity Data| P[EcoTrack System]
    U -->|Login Credentials| P
    P -->|Dashboard & Reports| U
    P -->|Recommendations| U
    P -->|Badges & Points| U
    P <-->|Read/Write| DB[(Database)]
```

## 7. Data Flow Diagram (DFD) — Level 1

```mermaid
flowchart TB
    U((User))

    U -->|Registration Data| P1[1.0 Authentication Module]
    P1 -->|User Record| DB[(Database)]

    U -->|Activity Input| P2[2.0 Carbon Calculator]
    P2 -->|Emission Query| P2a[2.1 Carbon Engine]
    P2a -->|CO₂ Result| P2
    P2 -->|Activity Record| DB

    DB -->|Activity History| P3[3.0 Recommendation Engine]
    P3 -->|Personalized Tips| U

    DB -->|Carbon Records| P4[4.0 Report Generator]
    P4 -->|Charts & Trends| U

    U -->|Goal Data| P5[5.0 Goal Tracker]
    P5 -->|Goal Record| DB
    P5 -->|Progress Data| U

    DB -->|Points & Milestones| P6[6.0 Gamification Module]
    P6 -->|Badges & Leaderboard| U
```

---

## 8. Entity Relationship (ER) Diagram

```mermaid
erDiagram
    USERS {
        int id PK
        string username UK
        string email UK
        string password_hash
        string full_name
        string location
        int eco_points
        datetime created_at
    }

    ACTIVITIES {
        int id PK
        int user_id FK
        string category
        string activity_type
        float value
        string unit
        float carbon_kg
        date date
        string notes
        datetime created_at
    }

    CARBON_RECORDS {
        int id PK
        int user_id FK
        date date
        float transport_kg
        float electricity_kg
        float food_kg
        float waste_kg
        float shopping_kg
        float total_kg
    }

    RECOMMENDATIONS {
        int id PK
        string category
        string title
        string description
        float potential_savings_kg
        string difficulty
        string icon
    }

    GOALS {
        int id PK
        int user_id FK
        string title
        float target_reduction_kg
        float current_reduction_kg
        date start_date
        date end_date
        string status
    }

    BADGES {
        int id PK
        int user_id FK
        string name
        string description
        string icon
        datetime earned_at
    }

    USERS ||--o{ ACTIVITIES : "logs"
    USERS ||--o{ CARBON_RECORDS : "has"
    USERS ||--o{ GOALS : "sets"
    USERS ||--o{ BADGES : "earns"
```

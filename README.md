# Click-Wave Marketing Analysis Platform

**Click-Wave** is a comprehensive Ad Operations and Marketing Analysis dashboard designed to track campaign performance, manage brand advertising, and generate detailed performance reports.

---

## 📍 Table of Contents
- [🚀 Features](#-features)
- [🧩 Core Domain Objects](#-core-domain-objects-system-entities)
- [🔄 Application Workflow](#-application-workflow-the-data-flow)
- [🛠️ Tech Stack](#-tech-stack)
- [📦 Project Structure](#-project-structure)
- [⚙️ Setup & Installation](#-setup--installation)
- [🏃 Running the Application](#-running-the-application)
- [🤝 GitHub Standards](#-github--industry-standards)
- [👨‍💻 Author](#-author)

---

## 🚀 Features
- **Campaign Dashboard**: Real-time visualization of impressions, clicks, spend, and conversions.
- **Brand Management**: CRUD operations for brands and their associated marketing data.
- **Role-Based Access Control (RBAC)**: Secure access for Admins, Managers, and Executives.
- **Automated Reporting**: Generation of performance reports based on ad data.
- **Data Upload**: Interface for uploading and processing campaign data.

---

## 🧩 Core Domain Objects (System Entities)

If you are explaining this project in an interview, here are the primary "objects" that drive the system:

1.  **User & Role**: The foundation of security. Roles (Admin, Manager, Executive) determine who can see data and who can modify it.
2.  **Brand**: The top-level entity representing a client or business unit (e.g., "Global Electronics").
3.  **Campaign**: A specific marketing initiative tied to a Brand, complete with a platform (e.g., Google Ads, Meta), budget, and timeframe.
4.  **AdData**: The granular performance record. This object stores the actual numbers (impressions, clicks, conversions) for a specific date on a specific campaign.

---

## 🔄 Application Workflow (The Data Flow)

```mermaid
graph TD
    A[Admin: Setup Users & Roles] --> B[Manager: Create Brand & Campaign]
    B --> C[Executive: Upload/Inject Performance Data]
    C --> D[System: Process Metrics - ROI, CTR, CPC]
    D --> E[Dashboard: Visualize Trends & Performance]
    E --> F[Reports: Export Results for Stakeholders]
```

### 🛤️ The User Journey (Step-by-Step Flow Path)

**Step 1: 🔐 Access Control**  
`Admin` → Setup Roles & Invite Users. No one enters without valid JWT credentials.

**Step 2: 🏗️ Foundation Setup**  
`Manager` → Create a **Brand** (e.g., "Nike") → Launch a **Campaign** (e.g., "AirMax 2024 Launch").

**Step 3: 📊 Data Ingestion**  
`Executive` → Upload daily Ad performance data (**Daily Spend, Impressions, Clicks**) into the system.

**Step 4: 🧪 Internal Processing**  
`System` → Backend calculates KPIs automatically:  
*   **CTR** = (Clicks / Impressions) * 100  
*   **CPC** = Total Spend / Clicks  
*   **ROI** = (Revenue from Conversions / Total Spend)

**Step 5: 📈 Insights & Decisions**  
`All Users` → View the **Dynamic Dashboard** → Compare platforms → Export **Performance Reports**.

---

## 🛠️ Tech Stack
- **Backend**: Python 3.x, [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy](https://www.sqlalchemy.org/)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Database**: SQLite (default for local dev) / MySQL (production ready)
- **Authentication**: JWT (JSON Web Tokens) with OAuth2

---

## 📦 Project Structure
```text
Click-wave-Marketing-Analysis/
├── backend/                # FastAPI application
│   ├── routes/             # API endpoints (users, brands, campaigns, etc.)
│   ├── models.py           # SQLAlchemy database models
│   ├── schemas.py          # Pydantic validation schemas
│   ├── auth.py             # JWT & RBAC logic
│   └── database.py         # DB connection configuration
├── frontend/               # UI components
│   ├── pages/              # HTML views (dashboard, login, reports)
│   ├── js/                 # Frontend logic
│   └── css/                # Styling
├── database/               # SQL scripts and schema definitions
└── README.md
```

---

## ⚙️ Setup & Installation

### 1. Prerequisites
- Python 3.10+
- Git

### 2. Clone the Repository
```bash
git clone https://github.com/Ramesh-188/Click-wave-Marketing-Analysis.git
cd Click-wave-Marketing-Analysis
```

### 3. Backend Setup
```bash
cd backend
python -m venv venv
./venv/Scripts/activate  # Windows
# source venv/bin/activate # Linux/macOS

pip install -r requirements.txt
```

### 4. Database Initialization
The project is pre-configured to use **SQLite** for local development. To create the tables and seed initial roles/users, run:
```bash
python seed.py
```
*Note: Default Admin login is `admin@example.com` / `adminpassword`*

---

## 🏃 Running the Application

Start the FastAPI server:
```bash
uvicorn main:app --reload
```
- **Frontend**: [http://127.0.0.1:8000/frontend/pages/login.html](http://127.0.0.1:8000/frontend/pages/login.html)
- **API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🤝 GitHub & Industry Standards

### Branching Strategy
We follow the **Git Flow** pattern:
- `main`: Production-ready code.
- `develop`: Stable code for the next release.
- `feature/*`: New features or enhancements.
- `bugfix/*`: Critical bug fixes.

### Commit Guidelines
Use [Conventional Commits](https://www.conventionalcommits.org/):
- `feat: add user registration endpoint`
- `fix: resolve JWT expiration bug`
- `docs: update readme with installation steps`

### Pull Request (PR) Workflow
1. Create a feature branch from `develop`.
2. Commit changes with clear messages.
3. Push branch to GitHub.
4. Open a PR with a description of changes and screenshots (if applicable).
5. Ensure all tests pass before merging.

---

## 👨‍💻 Author

**Dayananda S K**  
*Backend Engineer | Data Science Enthusiast*

I am passionate about building data-driven applications that solve complex business problems. This project is a reflection of my journey in mastering **FastAPI**, **Full-Stack development**, and **Performance Analytics**.

---

## 📄 License
This project is for internal marketing analysis use. All rights reserved.
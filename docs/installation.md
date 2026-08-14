# Installation & Setup Guide

This document describes how to configure, bootstrap, run, and verify the backend API gateway and the React frontend.

---

## 📋 Prerequisites
Ensure you have the following installed on your machine:
*   **Python 3.10+** (Python 3.11 recommended)
*   **Node.js 18+** (with `npm` package manager)
*   **uv** (Python package installer)

---

## 🐍 Backend Configuration

1.  **Clone & Navigate:**
    ```bash
    cd backend
    ```

2.  **Create Virtual Environment & Install Packages:**
    ```bash
    uv venv
    .venv\Scripts\activate  # Windows
    # source .venv/bin/activate  # macOS / Linux
    
    uv pip install -r requirements.txt
    uv pip install email-validator
    ```

3.  **Database Migration Setup:**
    Create a local `.env` configuration file inside `backend/` and configure database endpoints:
    ```ini
    DATABASE_URL=sqlite+aiosqlite:///../wip.db
    SECRET_KEY=yoursecretjwtkeyhere
    ```

    Run migrations to build all SQLite database tables:
    ```bash
    alembic upgrade head
    ```

4.  **Run Development Server:**
    ```bash
    uvicorn app.main:app --reload --port 8000
    ```
    The API documentation will be available at `http://localhost:8000/docs`.

---

## 🖥️ Frontend Configuration

1.  **Navigate & Install Node Modules:**
    ```bash
    cd ../frontend
    npm install
    ```

2.  **Run Vite Development Server:**
    ```bash
    npm run dev
    ```
    The application interface will be live at `http://localhost:5173`.

---

## 🧪 Running Automated Tests

Run the backend test suite verifying authentication, website routes, organization routing checks, and capabilities selection:
```bash
cd backend
.venv\Scripts\python -m pytest tests/
```
All tests should pass.

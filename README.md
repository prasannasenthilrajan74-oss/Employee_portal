# IT Onboarding Portal

A premium, full-stack role-based onboarding application for managing software provision requests for new employees. Features glassmorphism dark-mode aesthetics, asynchronous email notifications, and detailed system analytics.

---

## Technology Stack

*   **Frontend:** React 18, Vite, TailwindCSS, Recharts, Zustand (State Management), React Router
*   **Backend:** Django 4.2, Django REST Framework (DRF), Celery (Background Tasks)
*   **Database:** PostgreSQL
*   **Caching & Broker:** Redis
*   **Mail Testing:** MailHog

---

## Project Structure

```text
Employee portal/
├── backend/                  # Django backend codebase
│   ├── config/               # Settings, routing, and Celery configuration
│   └── apps/
│       ├── users/            # Custom User model, JWT authentication, and permissions
│       ├── onboarding/       # Onboarding requests and catalog database schema
│       ├── audit/            # Audit log middleware and logging models
│       └── mail/             # Asynchronous Celery tasks for email notifications
├── frontend/                 # Vite React frontend codebase
│   ├── public/               # Public assets
│   └── src/                  # React source files (components, pages, store, api, utils)
├── postgres_data/            # Local PostgreSQL data directory (ignored by git)
├── docker-compose.mailhog.yml # Dev infrastructure for MailHog
├── MailHog.exe               # Local MailHog executable for Windows (ignored by git)
├── user.md                   # Test credentials and role descriptions
└── README.md                 # Main project documentation
```

---

## Setup & Running Locally

### Prerequisites
*   Python 3.11+
*   Node.js 20+
*   Redis running locally
*   PostgreSQL running locally

### 1. Initialize Database & MailHog
*   Ensure **PostgreSQL** is running and the database `onboarding_portal` is created.
*   Ensure **Redis** is running on port `6379`.
*   Start **MailHog** (SMTP on port `1025`, HTTP UI on port `8025`).

### 2. Backend Setup
1. Open a terminal in the `backend` directory:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
2. Copy and configure the environment variables:
   ```bash
   cp .env.example .env
   # Update the DATABASE_URL if necessary to match your PostgreSQL credentials
   ```
3. Run migrations and seed the software catalog:
   ```bash
   python manage.py migrate
   python manage.py seed_catalog
   ```
4. Start the Django REST API server:
   ```bash
   python manage.py runserver
   ```

### 3. Start Celery Worker
Activate the virtual environment in another terminal inside the `backend` directory and run:
```bash
celery -A config worker --loglevel=info -P solo
```

### 4. Frontend Setup
1. Open a terminal in the `frontend` directory:
   ```bash
   cd frontend
   npm install
   ```
2. Start the Vite React development server:
   ```bash
   npm run dev
   ```
3. Access the portal at [http://localhost:5173/](http://localhost:5173/).

---

## Testing Credentials

Please refer to [`user.md`](./user.md) for a complete list of verification accounts (`IT_ADMIN`, `HOD`, `IT_HELP`, `END_USER`) and passwords.

---

## Running Tests
To run the Django backend integration test suite, execute the following from the `backend` folder:
```bash
pytest apps/tests/ -v
```

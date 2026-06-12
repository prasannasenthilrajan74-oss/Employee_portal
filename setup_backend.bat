@echo off
echo.
echo ============================================================
echo  IT Onboarding Portal — Backend Setup
echo ============================================================
echo.

REM Navigate to backend
cd /d "%~dp0backend"

REM Create virtual environment
echo [1/5] Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate

REM Install dependencies
echo [2/5] Installing Python dependencies...
pip install -r requirements.txt

REM Copy env file
echo [3/5] Setting up .env file...
if not exist .env (
    copy .env.example .env
    echo   .env created from .env.example. Update DATABASE_URL and other settings!
) else (
    echo   .env already exists, skipping.
)

REM Run migrations
echo [4/5] Running database migrations...
python manage.py makemigrations users onboarding audit mail
python manage.py migrate

REM Create superuser
echo [5/5] Creating IT Admin superuser...
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(email='admin@portal.local').exists():
    User.objects.create_superuser(email='admin@portal.local', emp_id='EMP0001', name='IT Administrator', password='admin123')
    print('Superuser created: admin@portal.local / admin123')
else:
    print('Superuser already exists.')
"

echo.
echo ============================================================
echo  Setup complete!
echo ============================================================
echo.
echo  Next steps:
echo    1. Start MailHog:     docker-compose -f docker-compose.mailhog.yml up -d
echo    2. Start Django:      python manage.py runserver
echo    3. Start Celery:      celery -A config worker --loglevel=info
echo    4. Start Frontend:    cd ../frontend && npm run dev
echo.
echo  Login: admin@portal.local / admin123
echo  MailHog UI: http://localhost:8025
echo  API docs:   http://localhost:8000/api/docs/
echo.
pause

#!/bin/bash
# WSL setup script: starts PostgreSQL and Redis, creates the database, runs MailHog
set -e

echo "=== Starting PostgreSQL ==="
service postgresql start
# Set postgres password and create DB
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';" 2>/dev/null || true
sudo -u postgres createdb onboarding_portal 2>/dev/null || echo "DB already exists"
echo "PostgreSQL ready on :5432"

echo ""
echo "=== Starting Redis ==="
service redis-server start
echo "Redis ready on :6379"

echo ""
echo "=== Starting MailHog ==="
if ! command -v mailhog &> /dev/null; then
    echo "Downloading MailHog..."
    curl -sL https://github.com/mailhog/MailHog/releases/latest/download/MailHog_linux_amd64 -o /usr/local/bin/mailhog
    chmod +x /usr/local/bin/mailhog
fi
nohup mailhog > /tmp/mailhog.log 2>&1 &
echo "MailHog SMTP on :1025, UI at http://localhost:8025"

echo ""
echo "=== All services started! ==="
echo "Run Django migrations from Windows with:"
echo "  cd backend && .\\venv\\Scripts\\python manage.py migrate"

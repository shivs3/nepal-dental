#!/bin/bash
set -e

echo "=============================="
echo " NepalDental.com Deployment"
echo "=============================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# Check dependencies
command -v docker &>/dev/null || log_error "Docker not installed"
command -v docker-compose &>/dev/null || log_error "Docker Compose not installed"

# Check .env files
[ -f backend/.env ] || log_error "backend/.env not found. Copy backend/.env.example and fill in values."
[ -f frontend/.env ] || log_warn "frontend/.env not found. Using defaults."

# Create required directories
log_info "Creating directories..."
mkdir -p nginx/ssl nginx/logs logs

# Pull latest images (if using registry)
log_info "Building images..."
docker-compose build --no-cache

# Start database and redis first
log_info "Starting database and cache..."
docker-compose up -d db redis
sleep 5

# Run migrations
log_info "Running migrations..."
docker-compose run --rm backend python manage.py migrate --noinput

# Collect static files
log_info "Collecting static files..."
docker-compose run --rm backend python manage.py collectstatic --noinput

# Create superuser if needed
if [ "$CREATE_SUPERUSER" = "true" ]; then
    log_info "Creating superuser..."
    docker-compose run --rm backend python manage.py createsuperuser --noinput \
        --email "${SUPERUSER_EMAIL:-admin@nepaldental.com}" \
        || log_warn "Superuser already exists"
fi

# Start all services
log_info "Starting all services..."
docker-compose up -d

# Wait for backend health check
log_info "Waiting for backend to be healthy..."
for i in {1..30}; do
    if docker-compose exec -T backend curl -sf http://localhost:8000/health/ > /dev/null 2>&1; then
        log_info "Backend is healthy!"
        break
    fi
    echo -n "."
    sleep 2
done

log_info "=============================="
log_info " Deployment Complete!"
log_info " Frontend: https://nepaldental.com"
log_info " API: https://api.nepaldental.com"
log_info " API Docs: https://api.nepaldental.com/api/docs/"
log_info " Admin: https://api.nepaldental.com/admin/"
log_info "=============================="

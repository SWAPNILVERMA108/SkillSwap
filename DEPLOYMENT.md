# SkillSwap Deployment Guide

## Overview
This guide covers deploying SkillSwap to Render or Railway using Docker.

## Prerequisites
- Docker and Docker Compose installed
- Git repository
- PostgreSQL database (managed service recommended)
- Redis instance (managed service recommended)
- Domain name (optional)

## Environment Variables

Create a `.env` file with the following variables:

```bash
# Django
SECRET_KEY=your-very-long-random-secret-key
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database (PostgreSQL)
DB_NAME=skillswap
DB_USER=skillswap_user
DB_PASSWORD=secure-password
DB_HOST=your-postgres-host
DB_PORT=5432

# Redis
REDIS_URL=redis://your-redis-host:6379/0
CELERY_BROKER_URL=redis://your-redis-host:6379/1
CELERY_RESULT_BACKEND=redis://your-redis-host:6379/2

# Email (configure for production)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your-sendgrid-api-key
DEFAULT_FROM_EMAIL=SkillSwap <noreply@yourdomain.com>

# CORS
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

## Option 1: Deploy to Render

The root-level `render.yaml` is a Render Blueprint. It configures the Django ASGI web service, Celery worker and scheduler, PostgreSQL, and a private Redis-compatible Key Value service. The default instance plans in the Blueprint are paid; review Render's estimated charges before creating the services.

1. Push the project, including `render.yaml`, to a GitHub repository.
2. In Render, choose **New → Blueprint**, connect the repository, and select the branch to deploy.
3. Review the services and estimated costs, then apply the Blueprint.
4. Wait for the web service deployment and open `/health/` on its `onrender.com` URL; it should return `{"status":"ok"}`.
5. To send real email instead of printing email content to service logs, set `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `DEFAULT_FROM_EMAIL` on the `skillswap-common` environment group in Render.
6. Create an admin account from the web service's Shell using `python manage.py createsuperuser`.

The Blueprint runs database migrations before deploying the web service and collects static files during build. Render's local filesystem is ephemeral, so configure external media storage before relying on uploaded files in production.

## Option 2: Deploy to Railway

### 1. Create Project on Railway

1. Connect GitHub repo
2. Add services:
   - **Web Service**: Django app
   - **Worker**: Celery worker
   - **Beat**: Celery beat
   - **PostgreSQL**: Database
   - **Redis**: Cache/Queue

### 2. Railway Configuration

Create `railway.json`:

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "Dockerfile"
  },
  "deploy": {
    "startCommand": "gunicorn skillswap.wsgi:application --bind 0.0.0.0:$PORT",
    "healthcheckPath": "/",
    "healthcheckTimeout": 100,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### 3. Dockerfile for Railway

```dockerfile
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --no-input

EXPOSE 8000

CMD ["gunicorn", "skillswap.wsgi:application", "--bind", "0.0.0.0:8000"]
```

## Database Migrations

Run migrations after deployment:

```bash
# On Render: Use shell access or run as one-off job
python manage.py migrate

# On Railway: Use CLI
railway run python manage.py migrate
```

## Static Files

Static files are served by WhiteNoise in production. Ensure:
- `STATIC_ROOT = BASE_DIR / 'staticfiles'`
- `STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'`
- Run `collectstatic` during build

## Media Files

For production, use cloud storage (AWS S3, Cloudinary, etc.):

```python
# settings.py additions for production
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_STORAGE_BUCKET_NAME = 'your-bucket'
AWS_S3_REGION_NAME = 'us-east-1'
AWS_ACCESS_KEY_ID = config('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = config('AWS_SECRET_ACCESS_KEY')
```

## WebSocket (Django Channels)

For WebSocket support in production:

1. Use Redis as channel layer (already configured)
2. Ensure your load balancer/proxy supports WebSocket upgrades
3. On Render: WebSocket works automatically
4. On Railway: Works with default configuration

## Celery Monitoring

Add Flower for Celery monitoring:

```bash
pip install flower
```

Run: `celery -A skillswap flower --port=5555`

## Health Checks

Add health check endpoint:

```python
# skillswap/views.py
from django.http import JsonResponse

def health_check(request):
    return JsonResponse({'status': 'healthy'})
```

Add to urls.py:
```python
path('health/', views.health_check, name='health_check'),
```

## SSL/HTTPS

Both Render and Railway provide automatic HTTPS. Ensure:
- `SECURE_SSL_REDIRECT = True` in production
- `SESSION_COOKIE_SECURE = True`
- `CSRF_COOKIE_SECURE = True`

## Scaling

### Horizontal Scaling
- Increase web service instances
- Increase Celery worker concurrency: `celery -A skillswap worker -c 4`

### Vertical Scaling
- Upgrade instance types on Render/Railway
- Increase PostgreSQL/Redis plans

## Monitoring & Logging

1. **Sentry** for error tracking:
   ```python
   import sentry_sdk
   sentry_sdk.init(dsn="your-sentry-dsn")
   ```

2. **Logtail/Datadog** for logs

3. **Uptime monitoring**: UptimeRobot, Pingdom

## Backup Strategy

1. **Database**: Daily automated backups (Render/Railway provide this)
2. **Media**: Sync to S3 with versioning
3. **Code**: GitHub/GitLab repository

## Rollback Plan

1. Keep previous Docker images tagged
2. Database migrations should be backward compatible
3. Use feature flags for risky changes

## Checklist Before Go-Live

- [ ] DEBUG = False
- [ ] SECRET_KEY is secure and unique
- [ ] ALLOWED_HOSTS configured
- [ ] Database migrations run
- [ ] Static files collected
- [ ] Email configured and tested
- [ ] SSL/HTTPS working
- [ ] WebSocket connections working
- [ ] Celery tasks processing
- [ ] Celery Beat scheduled tasks running
- [ ] Health checks passing
- [ ] Monitoring configured
- [ ] Backups verified
- [ ] Load testing completed

## Troubleshooting

### Common Issues

1. **Static files not loading**: Check `collectstatic` ran, WhiteNoise middleware order
2. **WebSocket failing**: Check Redis connection, proxy WebSocket support
3. **Celery tasks not running**: Check Redis connection, worker logs
4. **Database connection errors**: Check credentials, network access
5. **Email not sending**: Check SMTP credentials, port 587/465

### Debug Commands

```bash
# Check Django config
python manage.py check --deploy

# Test database
python manage.py dbshell

# Test Redis
redis-cli ping

# Test Celery
celery -A skillswap inspect active

# View logs
heroku logs --tail  # or render/railway equivalent
```

## Support

For issues, check:
1. Application logs
2. Render/Railway service logs
3. Database logs
4. Redis logs
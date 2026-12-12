"""
Celery configuration for SkillSwap project.
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'skillswap.settings')

app = Celery('skillswap')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat Schedule
app.conf.beat_schedule = {
    # Run matching algorithm every hour
    'run-matching-algorithm': {
        'task': 'matching.tasks.run_matching_algorithm',
        'schedule': crontab(minute=0, hour='*'),  # Every hour
    },
    # Send session reminders every 15 minutes
    'send-session-reminders': {
        'task': 'sessions_app.tasks.send_session_reminders',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
    },
    # Clean up expired matches daily
    'cleanup-expired-matches': {
        'task': 'matching.tasks.cleanup_expired_matches',
        'schedule': crontab(minute=0, hour=3),  # 3 AM daily
    },
}

app.conf.timezone = 'UTC'


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
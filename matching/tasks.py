"""
Celery tasks for matching app.
"""
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from matching.models import Match, MatchStatus
from matching.utils import create_or_update_matches_for_user
from accounts.models import User


@shared_task
def run_matching_algorithm():
    """
    Run matching algorithm for all active users.
    Called hourly by Celery Beat.
    """
    users = User.objects.filter(is_active=True, is_verified=True)
    total_created = 0
    
    for user in users:
        try:
            created = create_or_update_matches_for_user(user)
            total_created += created
        except Exception as e:
            # Log error but continue with other users
            print(f"Error creating matches for user {user.id}: {e}")
    
    return f"Created {total_created} new match suggestions"


@shared_task
def cleanup_expired_matches():
    """
    Mark old suggested matches as expired.
    Called daily by Celery Beat.
    """
    # Expire matches older than 7 days that are still SUGGESTED
    expiry_date = timezone.now() - timedelta(days=7)
    
    expired_count = Match.objects.filter(
        status=MatchStatus.SUGGESTED,
        created_at__lt=expiry_date
    ).update(status=MatchStatus.EXPIRED)
    
    return f"Expired {expired_count} old matches"
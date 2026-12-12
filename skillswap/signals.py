"""
Signals for SkillSwap project.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import models
from django.conf import settings
from accounts.models import User
from matching.models import Match
from sessions_app.models import SwapSession
from reviews.models import Review


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create user profile when a new user is created."""
    if created:
        # User profile is handled by the custom user model itself
        pass


@receiver(post_save, sender=Match)
def notify_match_status_change(sender, instance, created, **kwargs):
    """Send notifications when match status changes."""
    if not created and instance.status in ['ACCEPTED', 'DECLINED']:
        # Could send email/websocket notification here
        pass


@receiver(post_save, sender=SwapSession)
def notify_session_scheduled(sender, instance, created, **kwargs):
    """Send notification when a session is scheduled."""
    if created:
        # Could send email/websocket notification here
        pass


@receiver(post_save, sender=Review)
def update_user_rating(sender, instance, created, **kwargs):
    """Update user's average rating when a new review is added."""
    if created:
        reviewee = instance.reviewee
        reviews = Review.objects.filter(reviewee=reviewee)
        if reviews.exists():
            avg_rating = reviews.aggregate(avg=models.Avg('rating'))['avg']
            reviewee.average_rating = round(avg_rating, 2)
            reviewee.save(update_fields=['average_rating'])
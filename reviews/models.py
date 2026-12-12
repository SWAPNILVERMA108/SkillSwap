"""
Reviews models for SkillSwap.
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


class Review(models.Model):
    """
    A review for a completed session.
    One review per user per session.
    """
    session = models.ForeignKey(
        'sessions_app.SwapSession',
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='given_reviews'
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_reviews'
    )
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'reviews_review'
        unique_together = ['session', 'reviewer']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reviewee', 'created_at']),
            models.Index(fields=['session', 'reviewer']),
        ]
    
    def __str__(self):
        return f'{self.reviewer.email} -> {self.reviewee.email}: {self.rating}/5'
    
    def clean(self):
        # Validate reviewer and reviewee are part of the session
        if self.reviewer not in [self.session.teacher, self.session.learner]:
            raise ValidationError('Reviewer must be a participant of the session.')
        if self.reviewee not in [self.session.teacher, self.session.learner]:
            raise ValidationError('Reviewee must be a participant of the session.')
        if self.reviewer == self.reviewee:
            raise ValidationError('Cannot review yourself.')
        
        # Validate session is completed
        if self.session.status != self.session.SessionStatus.COMPLETED:
            raise ValidationError('Can only review completed sessions.')
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        # Update reviewee's average rating
        self._update_reviewee_rating()
    
    def _update_reviewee_rating(self):
        """Update the reviewee's average rating."""
        from django.db.models import Avg
        avg_rating = Review.objects.filter(reviewee=self.reviewee).aggregate(
            avg=Avg('rating')
        )['avg']
        if avg_rating is not None:
            self.reviewee.average_rating = round(avg_rating, 2)
            self.reviewee.save(update_fields=['average_rating'])
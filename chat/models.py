"""
Chat models for SkillSwap.
"""
from django.db import models
from django.conf import settings
from matching.models import Match


class Message(models.Model):
    """
    A chat message between matched users.
    """
    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'chat_message'
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['match', 'timestamp']),
            models.Index(fields=['sender', 'timestamp']),
            models.Index(fields=['match', 'is_read']),
        ]
    
    def __str__(self):
        return f'{self.sender.email}: {self.text[:50]}...'
    
    def mark_as_read(self):
        """Mark message as read."""
        if not self.is_read:
            from django.utils import timezone
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
"""
Session models for SkillSwap.
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone


class SessionMode(models.TextChoices):
    ONLINE = 'ONLINE', 'Online'
    OFFLINE = 'OFFLINE', 'Offline'


class SessionStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    CONFIRMED = 'CONFIRMED', 'Confirmed'
    COMPLETED = 'COMPLETED', 'Completed'
    CANCELLED = 'CANCELLED', 'Cancelled'


class SwapSession(models.Model):
    """
    A skill swap session between matched users.
    """
    match = models.ForeignKey(
        'matching.Match',
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teaching_sessions'
    )
    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_sessions'
    )
    skill = models.ForeignKey(
        'skills.Skill',
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    scheduled_at = models.DateTimeField()
    duration = models.PositiveIntegerField(
        help_text='Duration in minutes',
        validators=[MinValueValidator(15), MaxValueValidator(480)]
    )
    mode = models.CharField(
        max_length=10,
        choices=SessionMode.choices,
        default=SessionMode.ONLINE
    )
    meeting_link = models.URLField(blank=True, help_text='Video call link for online sessions')
    location = models.CharField(max_length=200, blank=True, help_text='Physical location for offline sessions')
    status = models.CharField(
        max_length=15,
        choices=SessionStatus.choices,
        default=SessionStatus.PENDING
    )
    # Notes for the session
    teacher_notes = models.TextField(blank=True)
    learner_notes = models.TextField(blank=True)
    # Cancellation
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_sessions'
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sessions_app_swapsession'
        ordering = ['-scheduled_at']
        indexes = [
            models.Index(fields=['teacher', 'status', 'scheduled_at']),
            models.Index(fields=['learner', 'status', 'scheduled_at']),
            models.Index(fields=['match', 'status']),
            models.Index(fields=['scheduled_at', 'status']),
        ]
    
    def __str__(self):
        return f'{self.teacher.email} teaches {self.skill.name} to {self.learner.email} at {self.scheduled_at}'
    
    def clean(self):
        # Validate teacher and learner are part of the match
        if self.teacher not in [self.match.user_a, self.match.user_b]:
            raise ValidationError('Teacher must be one of the matched users.')
        if self.learner not in [self.match.user_a, self.match.user_b]:
            raise ValidationError('Learner must be one of the matched users.')
        if self.teacher == self.learner:
            raise ValidationError('Teacher and learner cannot be the same person.')
        
        # Validate skill is offered by teacher and wanted by learner
        from skills.models import UserSkill, SkillType
        if not UserSkill.objects.filter(user=self.teacher, skill=self.skill, type=SkillType.OFFER).exists():
            raise ValidationError('Teacher must offer this skill.')
        if not UserSkill.objects.filter(user=self.learner, skill=self.skill, type=SkillType.WANT).exists():
            raise ValidationError('Learner must want to learn this skill.')
        
        # Check for time clashes
        self._check_time_clash()
    
    def _check_time_clash(self):
        """Check if teacher or learner has another session at the same time."""
        end_time = self.scheduled_at + timezone.timedelta(minutes=self.duration)
        
        # Check teacher clashes
        teacher_clashes = SwapSession.objects.filter(
            teacher=self.teacher,
            status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
            scheduled_at__lt=end_time,
        ).exclude(pk=self.pk).filter(
            models.Q(scheduled_at__gte=self.scheduled_at) | 
            models.Q(scheduled_at__lt=end_time)
        ).filter(
            models.Q(scheduled_at__lt=end_time) & 
            models.Q(scheduled_at__gte=self.scheduled_at) |
            models.Q(scheduled_at__lt=self.scheduled_at, scheduled_at__gte=end_time)
        )
        
        # Simpler clash detection: sessions overlap if:
        # new_start < existing_end AND new_end > existing_start
        teacher_clashes = SwapSession.objects.filter(
            teacher=self.teacher,
            status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
        ).exclude(pk=self.pk).filter(
            scheduled_at__lt=end_time,
        ).filter(
            models.Q(scheduled_at__gte=self.scheduled_at) | 
            models.Q(scheduled_at__lt=end_time)
        )
        
        # Actually simpler: check each existing session
        for session in SwapSession.objects.filter(
            teacher=self.teacher,
            status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
        ).exclude(pk=self.pk):
            existing_end = session.scheduled_at + timezone.timedelta(minutes=session.duration)
            if self.scheduled_at < existing_end and end_time > session.scheduled_at:
                raise ValidationError(f'Teacher has a conflicting session at {session.scheduled_at}.')
        
        # Check learner clashes
        for session in SwapSession.objects.filter(
            learner=self.learner,
            status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
        ).exclude(pk=self.pk):
            existing_end = session.scheduled_at + timezone.timedelta(minutes=session.duration)
            if self.scheduled_at < existing_end and end_time > session.scheduled_at:
                raise ValidationError(f'Learner has a conflicting session at {session.scheduled_at}.')
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    def confirm(self):
        """Confirm the session."""
        self.status = SessionStatus.CONFIRMED
        self.save()
    
    def complete(self):
        """Mark session as completed."""
        self.status = SessionStatus.COMPLETED
        self.save()
    
    def cancel(self, user, reason=''):
        """Cancel the session."""
        if user not in [self.teacher, self.learner]:
            raise ValidationError('Only teacher or learner can cancel.')
        self.status = SessionStatus.CANCELLED
        self.cancelled_by = user
        self.cancelled_at = timezone.now()
        self.cancellation_reason = reason
        self.save()
    
    def reschedule(self, new_time, user):
        """Reschedule the session."""
        if user not in [self.teacher, self.learner]:
            raise ValidationError('Only teacher or learner can reschedule.')
        if self.status not in [SessionStatus.PENDING, SessionStatus.CONFIRMED]:
            raise ValidationError('Cannot reschedule a completed or cancelled session.')
        
        old_time = self.scheduled_at
        self.scheduled_at = new_time
        try:
            self.full_clean()
            self.save()
        except ValidationError as e:
            self.scheduled_at = old_time
            raise e
    
    @property
    def end_time(self):
        """Return session end time."""
        from django.utils import timezone
        return self.scheduled_at + timezone.timedelta(minutes=self.duration)
    
    @property
    def is_upcoming(self):
        """Check if session is in the future."""
        from django.utils import timezone
        return self.scheduled_at > timezone.now() and self.status in [SessionStatus.PENDING, SessionStatus.CONFIRMED]
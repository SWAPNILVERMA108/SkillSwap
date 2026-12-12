"""
Accounts models for SkillSwap.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    """
    Custom User model using email as the login field.
    Extends AbstractUser to add profile fields.
    """
    # Remove username requirement, use email instead
    username = models.CharField(
        max_length=150,
        unique=True,
        blank=True,
        null=True,
        help_text='Optional username for display purposes'
    )
    email = models.EmailField(unique=True)
    
    # Profile fields
    bio = models.TextField(blank=True, max_length=500)
    college = models.CharField(max_length=200, blank=True)
    year_of_study = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    profile_photo = models.ImageField(
        upload_to='profile_photos/',
        blank=True,
        null=True
    )
    timezone = models.CharField(max_length=50, default='UTC')
    is_verified = models.BooleanField(default=False)
    average_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    # For blocking users
    blocked_users = models.ManyToManyField(
        'self',
        symmetrical=False,
        blank=True,
        related_name='blocked_by'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    class Meta:
        db_table = 'accounts_user'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        """Return first_name + last_name or email if not set."""
        full_name = super().get_full_name()
        return full_name if full_name else self.email
    
    def get_short_name(self):
        """Return first name or email prefix."""
        return self.first_name or self.email.split('@')[0]
    
    @property
    def offered_skills(self):
        """Return skills this user offers."""
        from skills.models import UserSkill
        return UserSkill.objects.filter(user=self, type='OFFER').select_related('skill')
    
    @property
    def wanted_skills(self):
        """Return skills this user wants to learn."""
        from skills.models import UserSkill
        return UserSkill.objects.filter(user=self, type='WANT').select_related('skill')
    
    def get_match_score_with(self, other_user):
        """Calculate match score with another user."""
        from matching.utils import calculate_match_score
        return calculate_match_score(self, other_user)
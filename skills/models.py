"""
Skills models for SkillSwap.
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class SkillCategory(models.TextChoices):
    PROGRAMMING = 'PROGRAMMING', 'Programming'
    DESIGN = 'DESIGN', 'Design'
    MUSIC = 'MUSIC', 'Music'
    LANGUAGE = 'LANGUAGE', 'Language'
    WRITING = 'WRITING', 'Writing'
    MARKETING = 'MARKETING', 'Marketing'
    BUSINESS = 'BUSINESS', 'Business'
    SCIENCE = 'SCIENCE', 'Science'
    MATH = 'MATH', 'Mathematics'
    SPORTS = 'SPORTS', 'Sports'
    COOKING = 'COOKING', 'Cooking'
    CRAFTS = 'CRAFTS', 'Crafts'
    OTHER = 'OTHER', 'Other'


class ProficiencyLevel(models.TextChoices):
    BEGINNER = 'BEGINNER', 'Beginner'
    INTERMEDIATE = 'INTERMEDIATE', 'Intermediate'
    EXPERT = 'EXPERT', 'Expert'


class SkillType(models.TextChoices):
    OFFER = 'OFFER', 'Offer'
    WANT = 'WANT', 'Want'


class Skill(models.Model):
    """
    A skill that can be offered or wanted.
    """
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(
        max_length=20,
        choices=SkillCategory.choices,
        default=SkillCategory.OTHER
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'skills_skill'
        ordering = ['name']
        indexes = [
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return self.name


class UserSkill(models.Model):
    """
    A user's skill - either offered or wanted.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='user_skills'
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name='user_skills'
    )
    type = models.CharField(
        max_length=10,
        choices=SkillType.choices
    )
    proficiency = models.CharField(
        max_length=15,
        choices=ProficiencyLevel.choices,
        default=ProficiencyLevel.BEGINNER
    )
    notes = models.TextField(blank=True, help_text='Additional details about this skill')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'skills_userskill'
        unique_together = ['user', 'skill', 'type']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'type']),
            models.Index(fields=['skill', 'type']),
        ]
    
    def __str__(self):
        return f'{self.user.email} - {self.skill.name} ({self.type})'
    
    def clean(self):
        from django.core.exceptions import ValidationError
        # Prevent duplicate user-skill-type combinations
        if UserSkill.objects.filter(user=self.user, skill=self.skill, type=self.type).exclude(pk=self.pk).exists():
            raise ValidationError('This user already has this skill with the same type.')
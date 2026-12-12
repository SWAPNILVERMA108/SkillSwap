"""
Matching models for SkillSwap.
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class MatchStatus(models.TextChoices):
    SUGGESTED = 'SUGGESTED', 'Suggested'
    ACCEPTED = 'ACCEPTED', 'Accepted'
    DECLINED = 'DECLINED', 'Declined'
    EXPIRED = 'EXPIRED', 'Expired'


class Match(models.Model):
    """
    A match between two users.
    """
    user_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='matches_as_a'
    )
    user_b = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='matches_as_b'
    )
    score = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    status = models.CharField(
        max_length=15,
        choices=MatchStatus.choices,
        default=MatchStatus.SUGGESTED
    )
    # Track who initiated the match request
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='initiated_matches'
    )
    # For mutual matches, track acceptance
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='accepted_matches'
    )
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'matching_match'
        unique_together = ['user_a', 'user_b']
        ordering = ['-score', '-created_at']
        indexes = [
            models.Index(fields=['user_a', 'status']),
            models.Index(fields=['user_b', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f'Match: {self.user_a.email} <-> {self.user_b.email} ({self.status})'
    
    def save(self, *args, **kwargs):
        # Ensure user_a has lower ID for consistent ordering
        if self.user_a.id > self.user_b.id:
            self.user_a, self.user_b = self.user_b, self.user_a
        super().save(*args, **kwargs)
    
    def accept(self, user):
        """Accept the match."""
        if user not in [self.user_a, self.user_b]:
            raise ValueError('Only matched users can accept.')
        self.status = MatchStatus.ACCEPTED
        self.accepted_by = user
        self.accepted_at = timezone.now()
        self.save()
    
    def decline(self, user):
        """Decline the match."""
        if user not in [self.user_a, self.user_b]:
            raise ValueError('Only matched users can decline.')
        self.status = MatchStatus.DECLINED
        self.save()
    
    def is_mutual(self):
        """Check if this is a fully mutual match (both users offer what the other wants)."""
        from skills.models import UserSkill, SkillType
        
        user_a_offers = set(UserSkill.objects.filter(user=self.user_a, type=SkillType.OFFER).values_list('skill_id', flat=True))
        user_a_wants = set(UserSkill.objects.filter(user=self.user_a, type=SkillType.WANT).values_list('skill_id', flat=True))
        user_b_offers = set(UserSkill.objects.filter(user=self.user_b, type=SkillType.OFFER).values_list('skill_id', flat=True))
        user_b_wants = set(UserSkill.objects.filter(user=self.user_b, type=SkillType.WANT).values_list('skill_id', flat=True))
        
        # Mutual if A offers what B wants AND B offers what A wants
        return bool(user_a_offers & user_b_wants) and bool(user_b_offers & user_a_wants)
    
    @property
    def other_user(self, user):
        """Get the other user in the match."""
        if user == self.user_a:
            return self.user_b
        elif user == self.user_b:
            return self.user_a
        return None
    
    def get_overlapping_skills(self):
        """Get skills that overlap between users."""
        from skills.models import UserSkill, SkillType
        
        user_a_offers = set(UserSkill.objects.filter(user=self.user_a, type=SkillType.OFFER).values_list('skill_id', flat=True))
        user_a_wants = set(UserSkill.objects.filter(user=self.user_a, type=SkillType.WANT).values_list('skill_id', flat=True))
        user_b_offers = set(UserSkill.objects.filter(user=self.user_b, type=SkillType.OFFER).values_list('skill_id', flat=True))
        user_b_wants = set(UserSkill.objects.filter(user=self.user_b, type=SkillType.WANT).values_list('skill_id', flat=True))
        
        # Mutual overlaps
        mutual_a = user_a_offers & user_b_wants
        mutual_b = user_b_offers & user_a_wants
        
        return {
            'mutual': mutual_a | mutual_b,
            'a_offers_b_wants': mutual_a,
            'b_offers_a_wants': mutual_b,
        }
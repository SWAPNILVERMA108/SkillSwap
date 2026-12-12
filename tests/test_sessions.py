"""
Tests for session clash detection.
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from sessions_app.models import SwapSession, SessionStatus, SessionMode
from sessions_app.forms import SwapSessionForm
from matching.models import Match, MatchStatus
from skills.models import UserSkill, SkillType
from accounts.models import User


@pytest.mark.django_db
class TestSessionClashDetection:
    """Test session scheduling clash detection."""
    
    def setup_method(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='teacher@example.com',
            username='teacher',
            first_name='Teacher',
            last_name='User',
            password='testpass123',
            is_verified=True
        )
        self.learner = User.objects.create_user(
            email='learner@example.com',
            username='learner',
            first_name='Learner',
            last_name='User',
            password='testpass123',
            is_verified=True
        )
        self.other_teacher = User.objects.create_user(
            email='other_teacher@example.com',
            username='otherteacher',
            first_name='Other',
            last_name='Teacher',
            password='testpass123',
            is_verified=True
        )
        
        self.skill = Skill.objects.create(name='Python', category='PROGRAMMING')
        
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER, proficiency='EXPERT')
        UserSkill.objects.create(user=self.learner, skill=self.skill, type=SkillType.WANT)
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.OFFER, proficiency='EXPERT')
        
        self.match = Match.objects.create(
            user_a=self.user,
            user_b=self.learner,
            score=75,
            status=MatchStatus.ACCEPTED
        )
    
    def test_teacher_cannot_have_two_sessions_at_same_time(self):
        """Test teacher clash detection."""
        # Create first session
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        # Try to create overlapping session for same teacher
        match2 = Match.objects.create(
            user_a=self.user,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.WANT)
        
        session2 = SwapSession(
            match=match2,
            teacher=self.user,
            learner=self.other_teacher,
            skill=self.skill,
            scheduled_at=session1.scheduled_at + timedelta(minutes=30),  # Overlaps
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        with pytest.raises(Exception) as exc_info:
            session2.full_clean()
        
        assert 'conflicting session' in str(exc_info.value).lower()
    
    def test_learner_cannot_have_two_sessions_at_same_time(self):
        """Test learner clash detection."""
        # Create first session
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        # Try to create overlapping session for same learner
        match2 = Match.objects.create(
            user_a=self.learner,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.learner, skill=self.skill, type=SkillType.OFFER)
        
        session2 = SwapSession(
            match=match2,
            teacher=self.other_teacher,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=session1.scheduled_at - timedelta(minutes=30),  # Overlaps
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        with pytest.raises(Exception) as exc_info:
            session2.full_clean()
        
        assert 'conflicting session' in str(exc_info.value).lower()
    
    def test_non_overlapping_sessions_allowed(self):
        """Test non-overlapping sessions are allowed."""
        # Create first session
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        # Create second session that starts after first ends
        match2 = Match.objects.create(
            user_a=self.user,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.WANT)
        
        session2 = SwapSession(
            match=match2,
            teacher=self.user,
            learner=self.other_teacher,
            skill=self.skill,
            scheduled_at=session1.scheduled_at + timedelta(minutes=61),  # No overlap
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        # Should not raise
        session2.full_clean()
        session2.save()
        assert session2.id is not None
    
    def test_back_to_back_sessions_allowed(self):
        """Test sessions that end exactly when another starts are allowed."""
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        match2 = Match.objects.create(
            user_a=self.user,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.WANT)
        
        # Starts exactly when first ends
        session2 = SwapSession(
            match=match2,
            teacher=self.user,
            learner=self.other_teacher,
            skill=self.skill,
            scheduled_at=session1.scheduled_at + timedelta(minutes=60),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        session2.full_clean()
        session2.save()
        assert session2.id is not None
    
    def test_cancelled_sessions_dont_block(self):
        """Test cancelled sessions don't block new ones."""
        # Create and cancel first session
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.CANCELLED
        )
        
        # Create new session at same time
        match2 = Match.objects.create(
            user_a=self.user,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.WANT)
        
        session2 = SwapSession(
            match=match2,
            teacher=self.user,
            learner=self.other_teacher,
            skill=self.skill,
            scheduled_at=session1.scheduled_at,
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        session2.full_clean()
        session2.save()
        assert session2.id is not None
    
    def test_completed_sessions_dont_block(self):
        """Test completed sessions don't block new ones."""
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user,
            learner=self.learner,
            skill=self.skill,
            scheduled_at=timezone.now() - timedelta(days=1),  # Past
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1',
            status=SessionStatus.COMPLETED
        )
        
        match2 = Match.objects.create(
            user_a=self.user,
            user_b=self.other_teacher,
            score=50,
            status=MatchStatus.ACCEPTED
        )
        UserSkill.objects.create(user=self.other_teacher, skill=self.skill, type=SkillType.WANT)
        
        session2 = SwapSession(
            match=match2,
            teacher=self.user,
            learner=self.other_teacher,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2',
            status=SessionStatus.PENDING
        )
        
        session2.full_clean()
        session2.save()
        assert session2.id is not None


@pytest.mark.django_db
class TestSessionReschedule:
    """Test session rescheduling with clash detection."""
    
    def setup_method(self):
        self.user = User.objects.create_user(
            email='teacher@example.com',
            username='teacher',
            password='testpass123', is_verified=True
        )
        self.learner = User.objects.create_user(
            email='learner@example.com',
            username='learner',
            password='testpass123', is_verified=True
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            username='other',
            password='testpass123', is_verified=True
        )
        
        self.skill = Skill.objects.create(name='Python', category='PROGRAMMING')
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.learner, skill=self.skill, type=SkillType.WANT)
        UserSkill.objects.create(user=self.other, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.other, skill=self.skill, type=SkillType.WANT)
        
        self.match = Match.objects.create(
            user_a=self.user, user_b=self.learner, score=75, status=MatchStatus.ACCEPTED
        )
        self.match2 = Match.objects.create(
            user_a=self.user, user_b=self.other, score=50, status=MatchStatus.ACCEPTED
        )
    
    def test_reschedule_to_conflicting_time_fails(self):
        """Test rescheduling to a conflicting time fails."""
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user, learner=self.learner, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60, mode=SessionMode.ONLINE, meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        session2 = SwapSession.objects.create(
            match=self.match2,
            teacher=self.user, learner=self.other, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=2),
            duration=60, mode=SessionMode.ONLINE, meeting_link='https://meet.example.com/2',
            status=SessionStatus.CONFIRMED
        )
        
        # Try to reschedule session2 to overlap with session1
        new_time = session1.scheduled_at + timedelta(minutes=30)
        
        with pytest.raises(Exception) as exc_info:
            session2.reschedule(new_time, self.user)
        
        assert 'conflicting session' in str(exc_info.value).lower()
    
    def test_reschedule_to_non_conflicting_time_succeeds(self):
        """Test rescheduling to non-conflicting time succeeds."""
        session1 = SwapSession.objects.create(
            match=self.match,
            teacher=self.user, learner=self.learner, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60, mode=SessionMode.ONLINE, meeting_link='https://meet.example.com/1',
            status=SessionStatus.CONFIRMED
        )
        
        session2 = SwapSession.objects.create(
            match=self.match2,
            teacher=self.user, learner=self.other, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=2),
            duration=60, mode=SessionMode.ONLINE, meeting_link='https://meet.example.com/2',
            status=SessionStatus.CONFIRMED
        )
        
        # Reschedule to after session1 ends
        new_time = session1.scheduled_at + timedelta(minutes=61)
        session2.reschedule(new_time, self.user)
        
        assert session2.scheduled_at == new_time
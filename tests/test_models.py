"""
Tests for model validation and behavior.
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError
from accounts.models import User
from skills.models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory
from matching.models import Match, MatchStatus
from sessions_app.models import SwapSession, SessionStatus, SessionMode
from reviews.models import Review
from chat.models import Message


@pytest.mark.django_db
class TestUserModel:
    """Test User model."""
    
    def test_create_user(self):
        user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            first_name='Test',
            last_name='User',
            password='testpass123'
        )
        assert user.email == 'test@example.com'
        assert user.username == 'testuser'
        assert user.get_full_name() == 'Test User'
        assert user.check_password('testpass123')
    
    def test_email_as_username(self):
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        assert user.USERNAME_FIELD == 'email'
        assert user.username == 'test@example.com'  # Auto-generated from email
    
    def test_blocked_users_symmetry(self):
        user1 = User.objects.create_user(email='u1@example.com', username='u1', password='pass')
        user2 = User.objects.create_user(email='u2@example.com', username='u2', password='pass')
        
        user1.blocked_users.add(user2)
        assert user2 in user1.blocked_users.all()
        assert user1 in user2.blocked_by.all()


@pytest.mark.django_db
class TestSkillModel:
    """Test Skill model."""
    
    def test_skill_creation(self):
        skill = Skill.objects.create(
            name='Python',
            category=SkillCategory.PROGRAMMING,
            description='Python programming'
        )
        assert skill.name == 'Python'
        assert skill.category == SkillCategory.PROGRAMMING
        assert str(skill) == 'Python'
    
    def test_unique_skill_name(self):
        Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        with pytest.raises(Exception):
            Skill.objects.create(name='Python', category=SkillCategory.OTHER)


@pytest.mark.django_db
class TestUserSkillModel:
    """Test UserSkill model."""
    
    def setup_method(self):
        self.user = User.objects.create_user(email='u@example.com', username='u', password='pass')
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
    
    def test_user_skill_creation(self):
        us = UserSkill.objects.create(
            user=self.user,
            skill=self.skill,
            type=SkillType.OFFER,
            proficiency=ProficiencyLevel.EXPERT,
            notes='Expert level'
        )
        assert us.user == self.user
        assert us.skill == self.skill
        assert us.type == SkillType.OFFER
        assert us.proficiency == ProficiencyLevel.EXPERT
    
    def test_unique_user_skill_type(self):
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER)
        with pytest.raises(Exception):
            UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER)
    
    def test_can_have_same_skill_different_types(self):
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.WANT)
        assert UserSkill.objects.filter(user=self.user, skill=self.skill).count() == 2


@pytest.mark.django_db
class TestMatchModel:
    """Test Match model."""
    
    def setup_method(self):
        self.user1 = User.objects.create_user(email='u1@example.com', username='u1', password='pass')
        self.user2 = User.objects.create_user(email='u2@example.com', username='u2', password='pass')
    
    def test_match_creation(self):
        match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75)
        assert match.user_a == self.user1
        assert match.user_b == self.user2
        assert match.score == 75
        assert match.status == MatchStatus.SUGGESTED
    
    def test_match_user_ordering(self):
        # Ensure user_a always has lower ID
        match = Match.objects.create(user_a=self.user2, user_b=self.user1, score=50)
        assert match.user_a.id < match.user_b.id
    
    def test_accept_match(self):
        match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75, status=MatchStatus.SUGGESTED)
        match.accept(self.user1)
        assert match.status == MatchStatus.ACCEPTED
        assert match.accepted_by == self.user1
        assert match.accepted_at is not None
    
    def test_decline_match(self):
        match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75, status=MatchStatus.SUGGESTED)
        match.decline(self.user2)
        assert match.status == MatchStatus.DECLINED
    
    def test_is_mutual(self):
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        UserSkill.objects.create(user=self.user1, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.user1, skill=self.skill, type=SkillType.WANT)
        UserSkill.objects.create(user=self.user2, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.user2, skill=self.skill, type=SkillType.WANT)
        
        match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75)
        assert match.is_mutual() is True
    
    def test_other_user(self):
        match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75)
        assert match.other_user(self.user1) == self.user2
        assert match.other_user(self.user2) == self.user1
        assert match.other_user(User.objects.create_user(email='u3@example.com', username='u3', password='pass')) is None


@pytest.mark.django_db
class TestSwapSessionModel:
    """Test SwapSession model."""
    
    def setup_method(self):
        self.user1 = User.objects.create_user(email='u1@example.com', username='u1', password='pass')
        self.user2 = User.objects.create_user(email='u2@example.com', username='u2', password='pass')
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        UserSkill.objects.create(user=self.user1, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.user2, skill=self.skill, type=SkillType.WANT)
        self.match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
    
    def test_session_creation(self):
        session = SwapSession.objects.create(
            match=self.match,
            teacher=self.user1,
            learner=self.user2,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com'
        )
        assert session.teacher == self.user1
        assert session.learner == self.user2
        assert session.status == SessionStatus.PENDING
    
    def test_teacher_must_offer_skill(self):
        session = SwapSession(
            match=self.match,
            teacher=self.user2,  # user2 doesn't offer Python
            learner=self.user1,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com'
        )
        with pytest.raises(ValidationError) as exc_info:
            session.full_clean()
        assert 'offer' in str(exc_info.value).lower()
    
    def test_learner_must_want_skill(self):
        session = SwapSession(
            match=self.match,
            teacher=self.user1,
            learner=self.user1,  # Same user
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com'
        )
        with pytest.raises(ValidationError) as exc_info:
            session.full_clean()
        assert 'same' in str(exc_info.value).lower()
    
    def test_online_requires_meeting_link(self):
        session = SwapSession(
            match=self.match,
            teacher=self.user1,
            learner=self.user2,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.ONLINE,
            meeting_link=''  # Missing
        )
        with pytest.raises(ValidationError) as exc_info:
            session.full_clean()
        assert 'meeting link' in str(exc_info.value).lower()
    
    def test_offline_requires_location(self):
        session = SwapSession(
            match=self.match,
            teacher=self.user1,
            learner=self.user2,
            skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1),
            duration=60,
            mode=SessionMode.OFFLINE,
            location=''  # Missing
        )
        with pytest.raises(ValidationError) as exc_info:
            session.full_clean()
        assert 'location' in str(exc_info.value).lower()
    
    def test_session_status_transitions(self):
        session = SwapSession.objects.create(
            match=self.match, teacher=self.user1, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=60,
            mode=SessionMode.ONLINE, meeting_link='https://meet.example.com',
            status=SessionStatus.PENDING
        )
        
        session.confirm()
        assert session.status == SessionStatus.CONFIRMED
        
        session.complete()
        assert session.status == SessionStatus.COMPLETED
        
        session2 = SwapSession.objects.create(
            match=self.match, teacher=self.user1, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=2), duration=60,
            mode=SessionMode.ONLINE, meeting_link='https://meet.example.com',
            status=SessionStatus.PENDING
        )
        session2.cancel(self.user1, 'Test reason')
        assert session2.status == SessionStatus.CANCELLED
        assert session2.cancelled_by == self.user1
        assert session2.cancellation_reason == 'Test reason'
    
    def test_end_time_property(self):
        session = SwapSession.objects.create(
            match=self.match, teacher=self.user1, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=90,
            mode=SessionMode.ONLINE, meeting_link='https://meet.example.com'
        )
        expected_end = session.scheduled_at + timedelta(minutes=90)
        assert session.end_time == expected_end


@pytest.mark.django_db
class TestReviewModel:
    """Test Review model."""
    
    def setup_method(self):
        self.user1 = User.objects.create_user(email='u1@example.com', username='u1', password='pass')
        self.user2 = User.objects.create_user(email='u2@example.com', username='u2', password='pass')
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        UserSkill.objects.create(user=self.user1, skill=self.skill, type=SkillType.OFFER)
        UserSkill.objects.create(user=self.user2, skill=self.skill, type=SkillType.WANT)
        self.match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
        self.session = SwapSession.objects.create(
            match=self.match, teacher=self.user1, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() - timedelta(days=1), duration=60,
            mode=SessionMode.ONLINE, meeting_link='https://meet.example.com',
            status=SessionStatus.COMPLETED
        )
    
    def test_review_creation(self):
        review = Review.objects.create(
            session=self.session, reviewer=self.user2, reviewee=self.user1, rating=5, comment='Great!'
        )
        assert review.rating == 5
        assert review.comment == 'Great!'
    
    def test_unique_review_per_session_per_user(self):
        Review.objects.create(session=self.session, reviewer=self.user2, reviewee=self.user1, rating=5)
        with pytest.raises(Exception):
            Review.objects.create(session=self.session, reviewer=self.user2, reviewee=self.user1, rating=4)


@pytest.mark.django_db
class TestMessageModel:
    """Test Message model."""
    
    def setup_method(self):
        self.user1 = User.objects.create_user(email='u1@example.com', username='u1', password='pass')
        self.user2 = User.objects.create_user(email='u2@example.com', username='u2', password='pass')
        self.match = Match.objects.create(user_a=self.user1, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
    
    def test_message_creation(self):
        msg = Message.objects.create(match=self.match, sender=self.user1, text='Hello!')
        assert msg.text == 'Hello!'
        assert msg.sender == self.user1
        assert msg.is_read is False
    
    def test_mark_as_read(self):
        msg = Message.objects.create(match=self.match, sender=self.user1, text='Hello!')
        msg.mark_as_read()
        assert msg.is_read is True
        assert msg.read_at is not None
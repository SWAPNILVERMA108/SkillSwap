"""
Pytest configuration and fixtures for SkillSwap tests.
"""
import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from rest_framework.test import APIClient
from skills.models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory
from matching.models import Match, MatchStatus
from sessions_app.models import SwapSession, SessionStatus, SessionMode
from reviews.models import Review
from chat.models import Message

User = get_user_model()


@pytest.fixture
def user(db):
    """Create a test user."""
    return User.objects.create_user(
        email='test@example.com',
        username='testuser',
        first_name='Test',
        last_name='User',
        password='testpass123',
        college='Test University',
        year_of_study=3,
        is_verified=True
    )


@pytest.fixture
def user2(db):
    """Create a second test user."""
    return User.objects.create_user(
        email='test2@example.com',
        username='testuser2',
        first_name='Test2',
        last_name='User2',
        password='testpass123',
        college='Test University',
        year_of_study=2,
        is_verified=True
    )


@pytest.fixture
def user3(db):
    """Create a third test user."""
    return User.objects.create_user(
        email='test3@example.com',
        username='testuser3',
        first_name='Test3',
        last_name='User3',
        password='testpass123',
        college='Other University',
        year_of_study=1,
        is_verified=True
    )


@pytest.fixture
def authenticated_client(user):
    """Create an authenticated API client."""
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def authenticated_client2(user2):
    """Create an authenticated API client for user2."""
    client = APIClient()
    client.force_authenticate(user=user2)
    return client


@pytest.fixture
def skill_python(db):
    """Create a Python skill."""
    return Skill.objects.create(
        name='Python',
        category=SkillCategory.PROGRAMMING,
        description='Python programming language'
    )


@pytest.fixture
def skill_guitar(db):
    """Create a Guitar skill."""
    return Skill.objects.create(
        name='Guitar',
        category=SkillCategory.MUSIC,
        description='Playing guitar'
    )


@pytest.fixture
def skill_spanish(db):
    """Create a Spanish skill."""
    return Skill.objects.create(
        name='Spanish',
        category=SkillCategory.LANGUAGE,
        description='Spanish language'
    )


@pytest.fixture
def user_skill_offer_python(user, skill_python):
    """User offers Python."""
    return UserSkill.objects.create(
        user=user,
        skill=skill_python,
        type=SkillType.OFFER,
        proficiency=ProficiencyLevel.EXPERT,
        notes='5 years experience'
    )


@pytest.fixture
def user_skill_want_guitar(user, skill_guitar):
    """User wants to learn Guitar."""
    return UserSkill.objects.create(
        user=user,
        skill=skill_guitar,
        type=SkillType.WANT,
        proficiency=ProficiencyLevel.BEGINNER,
        notes='Always wanted to learn'
    )


@pytest.fixture
def user2_skill_offer_guitar(user2, skill_guitar):
    """User2 offers Guitar."""
    return UserSkill.objects.create(
        user=user2,
        skill=skill_guitar,
        type=SkillType.OFFER,
        proficiency=ProficiencyLevel.INTERMEDIATE,
        notes='3 years playing'
    )


@pytest.fixture
def user2_skill_want_python(user2, skill_python):
    """User2 wants to learn Python."""
    return UserSkill.objects.create(
        user=user2,
        skill=skill_python,
        type=SkillType.WANT,
        proficiency=ProficiencyLevel.BEGINNER,
        notes='Need for work'
    )


@pytest.fixture
def mutual_match(user, user2):
    """Create a mutual match between user and user2."""
    match = Match.objects.create(
        user_a=user,
        user_b=user2,
        score=75,
        status=MatchStatus.ACCEPTED,
        initiated_by=user,
        accepted_by=user2
    )
    return match


@pytest.fixture
def suggested_match(user, user2):
    """Create a suggested match."""
    match = Match.objects.create(
        user_a=user,
        user_b=user2,
        score=60,
        status=MatchStatus.SUGGESTED,
        initiated_by=user
    )
    return match


@pytest.fixture
def confirmed_session(mutual_match, user, user2, skill_python):
    """Create a confirmed session."""
    return SwapSession.objects.create(
        match=mutual_match,
        teacher=user,
        learner=user2,
        skill=skill_python,
        scheduled_at='2025-12-20 14:00:00+00:00',
        duration=60,
        mode=SessionMode.ONLINE,
        meeting_link='https://meet.example.com/session',
        status=SessionStatus.CONFIRMED
    )


@pytest.fixture
def completed_session(mutual_match, user, user2, skill_python):
    """Create a completed session."""
    return SwapSession.objects.create(
        match=mutual_match,
        teacher=user,
        learner=user2,
        skill=skill_python,
        scheduled_at='2025-12-10 14:00:00+00:00',
        duration=60,
        mode=SessionMode.ONLINE,
        meeting_link='https://meet.example.com/session',
        status=SessionStatus.COMPLETED
    )


@pytest.fixture
def review(completed_session, user, user2):
    """Create a review."""
    return Review.objects.create(
        session=completed_session,
        reviewer=user2,
        reviewee=user,
        rating=5,
        comment='Great teacher!'
    )
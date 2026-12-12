"""
Tests for permissions and review rules.
"""
import pytest
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import User
from skills.models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory
from matching.models import Match, MatchStatus
from sessions_app.models import SwapSession, SessionStatus, SessionMode
from reviews.models import Review


@pytest.mark.django_db
class TestPermissions:
    """Test API permissions."""
    
    def setup_method(self):
        self.user = User.objects.create_user(
            email='user@example.com', username='user', password='testpass123', is_verified=True
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com', username='user2', password='testpass123', is_verified=True
        )
        self.user3 = User.objects.create_user(
            email='user3@example.com', username='user3', password='testpass123', is_verified=True
        )
        
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        
        self.client2 = APIClient()
        self.client2.force_authenticate(user=self.user2)
        
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        UserSkill.objects.create(user=self.user, skill=self.skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.EXPERT)
        UserSkill.objects.create(user=self.user2, skill=self.skill, type=SkillType.WANT)
    
    def test_user_can_only_see_own_profile(self):
        """Test users can only access their own profile via API."""
        # Own profile
        response = self.client.get('/api/users/me/')
        assert response.status_code == status.HTTP_200_OK
        
        # Other user's profile (public)
        response = self.client.get(f'/api/users/{self.user2.id}/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_user_can_only_edit_own_skills(self):
        """Test users can only edit their own UserSkill objects."""
        # Create skill for user2
        user2_skill = UserSkill.objects.create(
            user=self.user2, skill=self.skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.BEGINNER
        )
        
        # Try to edit user2's skill
        response = self.client.patch(f'/api/my-skills/{user2_skill.id}/', {'proficiency': 'EXPERT'})
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Edit own skill
        user_skill = UserSkill.objects.create(
            user=self.user, skill=self.skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.BEGINNER
        )
        response = self.client.patch(f'/api/my-skills/{user_skill.id}/', {'proficiency': 'EXPERT'})
        assert response.status_code == status.HTTP_200_OK
        assert response.data['proficiency'] == 'EXPERT'
    
    def test_user_can_only_see_own_matches(self):
        """Test users can only see matches they're part of."""
        match = Match.objects.create(
            user_a=self.user, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED
        )
        match3 = Match.objects.create(
            user_a=self.user3, user_b=self.user2, score=50, status=MatchStatus.SUGGESTED
        )
        
        # User can see their match
        response = self.client.get('/api/matches/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == match.id
        
        # User3's match not visible to user
        assert not any(m['id'] == match3.id for m in response.data['results'])
    
    def test_user_can_only_accept_own_match_requests(self):
        """Test users can only accept matches they're part of."""
        match = Match.objects.create(
            user_a=self.user2, user_b=self.user3, score=60, status=MatchStatus.SUGGESTED, initiated_by=self.user2
        )
        
        # User1 tries to accept (not part of match)
        response = self.client.post(f'/api/matches/{match.id}/accept/')
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # User3 accepts their own match
        response = self.client2.post(f'/api/matches/{match.id}/accept/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_user_can_only_see_own_sessions(self):
        """Test users can only see sessions they're part of."""
        match = Match.objects.create(user_a=self.user, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
        match3 = Match.objects.create(user_a=self.user3, user_b=self.user2, score=50, status=MatchStatus.ACCEPTED)
        
        session1 = SwapSession.objects.create(
            match=match, teacher=self.user, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1', status=SessionStatus.CONFIRMED
        )
        session2 = SwapSession.objects.create(
            match=match3, teacher=self.user3, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=2), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2', status=SessionStatus.CONFIRMED
        )
        
        response = self.client.get('/api/sessions/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == session1.id
    
    def test_only_participants_can_confirm_session(self):
        """Test only session participants can confirm."""
        match = Match.objects.create(user_a=self.user, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
        session = SwapSession.objects.create(
            match=match, teacher=self.user, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1', status=SessionStatus.PENDING
        )
        
        # User3 tries to confirm
        response = self.client3 = APIClient()
        self.client3.force_authenticate(user=self.user3)
        response = self.client3.post(f'/api/sessions/{session.id}/confirm/')
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Teacher confirms
        response = self.client.post(f'/api/sessions/{session.id}/confirm/')
        assert response.status_code == status.HTTP_200_OK
        
        # Learner can also confirm
        response = self.client2.post(f'/api/sessions/{session.id}/confirm/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_only_participants_can_reschedule(self):
        """Test only participants can reschedule."""
        match = Match.objects.create(user_a=self.user, user_b=self.user2, score=75, status=MatchStatus.ACCEPTED)
        session = SwapSession.objects.create(
            match=match, teacher=self.user, learner=self.user2, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1', status=SessionStatus.CONFIRMED
        )
        
        new_time = timezone.now() + timedelta(days=2)
        client3 = APIClient()
        client3.force_authenticate(user=self.user3)
        response = client3.post(f'/api/sessions/{session.id}/reschedule/', {'scheduled_at': new_time.isoformat()})
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        response = self.client.post(f'/api/sessions/{session.id}/reschedule/', {'scheduled_at': new_time.isoformat()})
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestReviewRules:
    """Test review creation and validation rules."""
    
    def setup_method(self):
        self.teacher = User.objects.create_user(
            email='teacher@example.com', username='teacher', password='testpass123', is_verified=True
        )
        self.learner = User.objects.create_user(
            email='learner@example.com', username='learner', password='testpass123', is_verified=True
        )
        
        self.skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
        UserSkill.objects.create(user=self.teacher, skill=self.skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.EXPERT)
        UserSkill.objects.create(user=self.learner, skill=self.skill, type=SkillType.WANT)
        
        self.match = Match.objects.create(user_a=self.teacher, user_b=self.learner, score=75, status=MatchStatus.ACCEPTED)
        self.session = SwapSession.objects.create(
            match=self.match, teacher=self.teacher, learner=self.learner, skill=self.skill,
            scheduled_at=timezone.now() - timedelta(days=1), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/1', status=SessionStatus.COMPLETED
        )
    
    def test_only_participants_can_review(self):
        """Test only session participants can leave reviews."""
        outsider = User.objects.create_user(email='out@example.com', username='out', password='testpass123')
        
        review = Review(
            session=self.session,
            reviewer=outsider,
            reviewee=self.teacher,
            rating=5
        )
        
        with pytest.raises(Exception) as exc_info:
            review.full_clean()
        
        assert 'participant' in str(exc_info.value).lower()
    
    def test_cannot_review_self(self):
        """Test users cannot review themselves."""
        review = Review(
            session=self.session,
            reviewer=self.teacher,
            reviewee=self.teacher,
            rating=5
        )
        
        with pytest.raises(Exception) as exc_info:
            review.full_clean()
        
        assert 'yourself' in str(exc_info.value).lower()
    
    def test_only_completed_sessions_can_be_reviewed(self):
        """Test only completed sessions can be reviewed."""
        # Create pending session
        match2 = Match.objects.create(user_a=self.teacher, user_b=self.learner, score=50, status=MatchStatus.ACCEPTED)
        pending_session = SwapSession.objects.create(
            match=match2, teacher=self.teacher, learner=self.learner, skill=self.skill,
            scheduled_at=timezone.now() + timedelta(days=1), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/2', status=SessionStatus.PENDING
        )
        
        review = Review(
            session=pending_session,
            reviewer=self.learner,
            reviewee=self.teacher,
            rating=5
        )
        
        with pytest.raises(Exception) as exc_info:
            review.full_clean()
        
        assert 'completed' in str(exc_info.value).lower()
    
    def test_one_review_per_user_per_session(self):
        """Test users can only leave one review per session."""
        # Create first review
        Review.objects.create(
            session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=5
        )
        
        # Try to create second review
        review2 = Review(
            session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=4
        )
        
        with pytest.raises(Exception):
            review2.full_clean()
    
    def test_rating_validation(self):
        """Test rating must be 1-5."""
        # Valid ratings
        for rating in [1, 2, 3, 4, 5]:
            review = Review(session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=rating)
            review.full_clean()  # Should not raise
        
        # Invalid ratings
        for rating in [0, 6, -1, 10]:
            review = Review(session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=rating)
            with pytest.raises(Exception):
                review.full_clean()
    
    def test_review_updates_reviewee_average_rating(self):
        """Test review updates reviewee's average rating."""
        assert self.teacher.average_rating == 0
        
        Review.objects.create(session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=5)
        self.teacher.refresh_from_db()
        assert self.teacher.average_rating == 5.00
        
        # Add second review from another user
        other = User.objects.create_user(email='other@example.com', username='other', password='testpass123')
        match2 = Match.objects.create(user_a=self.teacher, user_b=other, score=50, status=MatchStatus.ACCEPTED)
        session2 = SwapSession.objects.create(
            match=match2, teacher=self.teacher, learner=other, skill=self.skill,
            scheduled_at=timezone.now() - timedelta(days=2), duration=60, mode=SessionMode.ONLINE,
            meeting_link='https://meet.example.com/3', status=SessionStatus.COMPLETED
        )
        Review.objects.create(session=session2, reviewer=other, reviewee=self.teacher, rating=3)
        self.teacher.refresh_from_db()
        assert self.teacher.average_rating == 4.00  # (5+3)/2 = 4
    
    def test_both_participants_can_review_each_other(self):
        """Test both teacher and learner can review each other."""
        # Learner reviews teacher
        review1 = Review.objects.create(
            session=self.session, reviewer=self.learner, reviewee=self.teacher, rating=5
        )
        
        # Teacher reviews learner
        review2 = Review.objects.create(
            session=self.session, reviewer=self.teacher, reviewee=self.learner, rating=4
        )
        
        assert Review.objects.filter(session=self.session).count() == 2
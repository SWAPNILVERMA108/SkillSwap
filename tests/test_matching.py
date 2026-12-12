"""
Tests for matching algorithm.
"""
import pytest
from matching.utils import calculate_match_score, find_potential_matches
from matching.models import Match, MatchStatus
from skills.models import UserSkill, SkillType, ProficiencyLevel
from accounts.models import User


@pytest.mark.django_db
class TestMatchingAlgorithm:
    """Test the matching algorithm scoring."""
    
    def test_fully_mutual_match_score(self, user, user2, skill_python, skill_guitar,
                                       user_skill_offer_python, user_skill_want_guitar,
                                       user2_skill_offer_guitar, user2_skill_want_python):
        """Test fully mutual match gets +50 base score."""
        score = calculate_match_score(user, user2)
        # Should have at least 50 for mutual match
        assert score >= 50
    
    def test_partial_match_lower_score(self, user, user3, skill_python, skill_spanish,
                                        user_skill_offer_python):
        """Test partial match gets lower score."""
        # user3 wants Python but offers nothing user wants
        UserSkill.objects.create(
            user=user3,
            skill=skill_python,
            type=SkillType.WANT,
            proficiency=ProficiencyLevel.BEGINNER
        )
        
        score = calculate_match_score(user, user3)
        # Partial match should be less than mutual
        assert score < 50
        assert score > 0
    
    def test_no_match_zero_score(self, user, user3):
        """Test users with no overlapping skills get 0."""
        score = calculate_match_score(user, user3)
        assert score == 0
    
    def test_same_college_bonus(self, user, user2, skill_python, user_skill_offer_python, user2_skill_want_python):
        """Test same college gives +5 bonus."""
        # Both users already have same college (Test University)
        score = calculate_match_score(user, user2)
        
        # Create user with different college
        user_diff = User.objects.create_user(
            email='diff@example.com',
            username='diffuser',
            first_name='Diff',
            last_name='User',
            password='testpass123',
            college='Other University',
            is_verified=True
        )
        UserSkill.objects.create(
            user=user_diff,
            skill=skill_python,
            type=SkillType.WANT,
            proficiency=ProficiencyLevel.BEGINNER
        )
        
        score_diff = calculate_match_score(user, user_diff)
        assert score > score_diff  # Same college should have higher score
    
    def test_proficiency_bonus(self, user, user2, skill_python):
        """Test proficiency matching gives +10 bonus."""
        # User offers Python at EXPERT, user2 wants at BEGINNER
        UserSkill.objects.create(
            user=user,
            skill=skill_python,
            type=SkillType.OFFER,
            proficiency=ProficiencyLevel.EXPERT
        )
        UserSkill.objects.create(
            user=user2,
            skill=skill_python,
            type=SkillType.WANT,
            proficiency=ProficiencyLevel.BEGINNER
        )
        
        score = calculate_match_score(user, user2)
        # Should include proficiency bonus
        assert score >= 60  # 50 mutual + 10 proficiency
    
    def test_rating_bonus(self, user, user2, skill_python, user_skill_offer_python, user2_skill_want_python):
        """Test rating bonus up to +10."""
        user2.average_rating = 5.00
        user2.save()
        
        score = calculate_match_score(user, user2)
        # Should include max rating bonus (5.0 * 2 = 10)
        assert score >= 60  # 50 mutual + 10 rating
    
    def test_score_capped_at_100(self, user, user2, skill_python, skill_guitar,
                                  user_skill_offer_python, user_skill_want_guitar,
                                  user2_skill_offer_guitar, user2_skill_want_python):
        """Test score is capped at 100."""
        # Add many overlapping skills
        for i in range(5):
            skill = Skill.objects.create(name=f'Skill{i}', category=SkillCategory.OTHER)
            UserSkill.objects.create(user=user, skill=skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.EXPERT)
            UserSkill.objects.create(user=user2, skill=skill, type=SkillType.WANT, proficiency=ProficiencyLevel.BEGINNER)
            UserSkill.objects.create(user=user2, skill=skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.EXPERT)
            UserSkill.objects.create(user=user, skill=skill, type=SkillType.WANT, proficiency=ProficiencyLevel.BEGINNER)
        
        score = calculate_match_score(user, user2)
        assert score <= 100


@pytest.mark.django_db
class TestFindPotentialMatches:
    """Test finding potential matches."""
    
    def test_excludes_self(self, user, skill_python, user_skill_offer_python):
        """Test user doesn't match with themselves."""
        matches = find_potential_matches(user, limit=10)
        user_ids = [u.id for u, _ in matches]
        assert user.id not in user_ids
    
    def test_excludes_blocked_users(self, user, user2, user3, skill_python,
                                     user_skill_offer_python, user2_skill_want_python):
        """Test blocked users are excluded."""
        user.blocked_users.add(user2)
        matches = find_potential_matches(user, limit=10)
        user_ids = [u.id for u, _ in matches]
        assert user2.id not in user_ids
    
    def test_excludes_existing_matches(self, user, user2, skill_python,
                                        user_skill_offer_python, user2_skill_want_python,
                                        mutual_match):
        """Test already matched users are excluded."""
        matches = find_potential_matches(user, limit=10)
        user_ids = [u.id for u, _ in matches]
        assert user2.id not in user_ids
    
    def test_returns_top_matches(self, user, user2, user3, skill_python, skill_guitar,
                                  user_skill_offer_python, user_skill_want_guitar,
                                  user2_skill_offer_guitar, user2_skill_want_python):
        """Test returns top matches by score."""
        # user3 has partial match
        UserSkill.objects.create(
            user=user3,
            skill=skill_python,
            type=SkillType.WANT,
            proficiency=ProficiencyLevel.BEGINNER
        )
        
        matches = find_potential_matches(user, limit=10)
        assert len(matches) >= 2
        # First should be user2 (mutual match)
        assert matches[0][0].id == user2.id
        # Second should be user3 (partial)
        assert matches[1][0].id == user3.id
        # Scores should be descending
        assert matches[0][1] >= matches[1][1]
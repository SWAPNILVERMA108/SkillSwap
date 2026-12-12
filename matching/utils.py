"""
Matching algorithm for SkillSwap.

Scoring logic:
- +50 for a fully mutual match (both sides' offers and wants overlap)
- +10 per additional overlapping skill
- +10 if the proficiency level of the offered skill fits what the other wants
- +5 if the users are from the same college
- +up to 10 based on the other user's average rating
"""
from django.db.models import Q, Prefetch
from skills.models import UserSkill, SkillType, ProficiencyLevel
from accounts.models import User


def calculate_match_score(user_a, user_b):
    """
    Calculate match score between two users.
    Returns an integer score from 0-100.
    """
    score = 0
    
    # Get user skills efficiently
    user_a_offers = UserSkill.objects.filter(
        user=user_a, type=SkillType.OFFER
    ).select_related('skill')
    user_a_wants = UserSkill.objects.filter(
        user=user_a, type=SkillType.WANT
    ).select_related('skill')
    user_b_offers = UserSkill.objects.filter(
        user=user_b, type=SkillType.OFFER
    ).select_related('skill')
    user_b_wants = UserSkill.objects.filter(
        user=user_b, type=SkillType.WANT
    ).select_related('skill')
    
    # Convert to sets for easy comparison
    a_offers = {us.skill_id: us for us in user_a_offers}
    a_wants = {us.skill_id: us for us in user_a_wants}
    b_offers = {us.skill_id: us for us in user_b_offers}
    b_wants = {us.skill_id: us for us in user_b_wants}
    
    # Check mutual overlaps
    # A offers what B wants
    mutual_a_offers_b_wants = set(a_offers.keys()) & set(b_wants.keys())
    # B offers what A wants
    mutual_b_offers_a_wants = set(b_offers.keys()) & set(a_wants.keys())
    
    has_mutual = bool(mutual_a_offers_b_wants) and bool(mutual_b_offers_a_wants)
    
    if has_mutual:
        # +50 for fully mutual match
        score += 50
        
        # +10 per additional overlapping skill (beyond the first mutual pair)
        total_mutual_skills = len(mutual_a_offers_b_wants) + len(mutual_b_offers_a_wants)
        if total_mutual_skills > 2:  # First pair is covered by the +50
            score += min(10 * (total_mutual_skills - 2), 30)  # Cap at +30
    
    # Check partial matches (one-way)
    partial_a_offers_b_wants = set(a_offers.keys()) & set(b_wants.keys())
    partial_b_offers_a_wants = set(b_offers.keys()) & set(a_wants.keys())
    
    if not has_mutual:
        # For partial matches, give lower base score
        if partial_a_offers_b_wants or partial_b_offers_a_wants:
            score += 20  # Base for partial match
            total_partial = len(partial_a_offers_b_wants) + len(partial_b_offers_a_wants)
            score += min(5 * total_partial, 20)  # +5 per partial skill, cap at 20
    
    # Proficiency matching bonus (+10 if proficiency fits)
    # Check if offered proficiency meets wanted proficiency expectation
    proficiency_order = {
        ProficiencyLevel.BEGINNER: 1,
        ProficiencyLevel.INTERMEDIATE: 2,
        ProficiencyLevel.EXPERT: 3,
    }
    
    for skill_id in mutual_a_offers_b_wants:
        offered = a_offers[skill_id]
        wanted = b_wants[skill_id]
        if proficiency_order.get(offered.proficiency, 0) >= proficiency_order.get(wanted.proficiency, 0):
            score += 10
            break  # Only bonus once
    
    for skill_id in mutual_b_offers_a_wants:
        offered = b_offers[skill_id]
        wanted = a_wants[skill_id]
        if proficiency_order.get(offered.proficiency, 0) >= proficiency_order.get(wanted.proficiency, 0):
            score += 10
            break  # Only bonus once
    
    # Same college bonus (+5)
    if user_a.college and user_a.college == user_b.college:
        score += 5
    
    # Rating bonus (+up to 10 based on other user's average rating)
    # Scale: 0.0-5.0 maps to 0-10 points
    other_rating = user_b.average_rating or 0
    score += int(min(other_rating * 2, 10))
    
    # Cap at 100
    return min(score, 100)


def find_potential_matches(user, limit=10):
    """
    Find potential matches for a user, excluding already matched/declined/blocked users.
    Returns a queryset of User objects with annotated match_score.
    """
    from matching.models import Match, MatchStatus
    
    # Get IDs of users already matched, declined, or blocked
    excluded_user_ids = set()
    
    # Users already in a match (any status except EXPIRED)
    existing_matches = Match.objects.filter(
        Q(user_a=user) | Q(user_b=user),
        status__in=[MatchStatus.SUGGESTED, MatchStatus.ACCEPTED, MatchStatus.DECLINED]
    ).values_list('user_a_id', 'user_b_id')
    
    for ua, ub in existing_matches:
        excluded_user_ids.add(ua)
        excluded_user_ids.add(ub)
    
    # Blocked users
    excluded_user_ids.update(user.blocked_users.values_list('id', flat=True))
    excluded_user_ids.update(user.blocked_by.values_list('id', flat=True))
    
    # Exclude self
    excluded_user_ids.add(user.id)
    
    # Get potential matches: users who have skills this user wants OR want skills this user offers
    user_offers = UserSkill.objects.filter(user=user, type=SkillType.OFFER).values_list('skill_id', flat=True)
    user_wants = UserSkill.objects.filter(user=user, type=SkillType.WANT).values_list('skill_id', flat=True)
    
    # Find users who offer what we want OR want what we offer
    potential_users = User.objects.exclude(id__in=excluded_user_ids).filter(
        Q(user_skills__skill_id__in=user_wants, user_skills__type=SkillType.OFFER) |
        Q(user_skills__skill_id__in=user_offers, user_skills__type=SkillType.WANT)
    ).distinct().select_related().prefetch_related(
        Prefetch('user_skills', queryset=UserSkill.objects.select_related('skill'))
    )
    
    # Calculate scores and sort
    scored_users = []
    for potential_user in potential_users:
        score = calculate_match_score(user, potential_user)
        if score > 0:
            scored_users.append((potential_user, score))
    
    # Sort by score descending
    scored_users.sort(key=lambda x: x[1], reverse=True)
    
    return scored_users[:limit]


def create_or_update_matches_for_user(user):
    """
    Create or update match suggestions for a user.
    Called by Celery task periodically.
    """
    from matching.models import Match, MatchStatus
    
    potential_matches = find_potential_matches(user, limit=20)
    
    created_count = 0
    for other_user, score in potential_matches:
        # Ensure consistent ordering (lower ID first)
        user_a, user_b = (user, other_user) if user.id < other_user.id else (other_user, user)
        
        match, created = Match.objects.get_or_create(
            user_a=user_a,
            user_b=user_b,
            defaults={
                'score': score,
                'status': MatchStatus.SUGGESTED,
                'initiated_by': user,
            }
        )
        
        if created:
            created_count += 1
        else:
            # Update score if it changed significantly
            if abs(match.score - score) > 5:
                match.score = score
                match.save(update_fields=['score', 'updated_at'])
    
    return created_count
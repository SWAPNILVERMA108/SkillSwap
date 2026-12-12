"""
Views for matching app.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import Match, MatchStatus
from .utils import find_potential_matches, create_or_update_matches_for_user
from accounts.models import User


@login_required
def match_suggestions(request):
    """Show match suggestions for the current user."""
    # Refresh matches
    create_or_update_matches_for_user(request.user)
    
    # Get suggested matches
    suggestions = Match.objects.filter(
        Q(user_a=request.user) | Q(user_b=request.user),
        status=MatchStatus.SUGGESTED
    ).select_related('user_a', 'user_b').order_by('-score')
    
    # Also get accepted matches
    accepted_matches = Match.objects.filter(
        Q(user_a=request.user) | Q(user_b=request.user),
        status=MatchStatus.ACCEPTED
    ).select_related('user_a', 'user_b').order_by('-created_at')
    
    # Get pending sent requests
    sent_requests = Match.objects.filter(
        initiated_by=request.user,
        status=MatchStatus.SUGGESTED
    ).select_related('user_a', 'user_b').order_by('-created_at')
    
    context = {
        'suggestions': suggestions,
        'accepted_matches': accepted_matches,
        'sent_requests': sent_requests,
    }
    return render(request, 'matching/suggestions.html', context)


@login_required
@require_POST
def request_match(request, user_id):
    """Send a match request to another user."""
    other_user = get_object_or_404(User, id=user_id)
    
    if other_user == request.user:
        messages.error(request, 'You cannot match with yourself.')
        return redirect('matching:match_suggestions')
    
    # Check if blocked
    if request.user.blocked_users.filter(id=other_user.id).exists():
        messages.error(request, 'You have blocked this user.')
        return redirect('matching:match_suggestions')
    
    if other_user.blocked_users.filter(id=request.user.id).exists():
        messages.error(request, 'This user has blocked you.')
        return redirect('matching:match_suggestions')
    
    # Check if match already exists
    from matching.utils import calculate_match_score
    score = calculate_match_score(request.user, other_user)
    
    if score == 0:
        messages.error(request, 'No matching skills found with this user.')
        return redirect('matching:match_suggestions')
    
    user_a, user_b = (request.user, other_user) if request.user.id < other_user.id else (other_user, request.user)
    
    match, created = Match.objects.get_or_create(
        user_a=user_a,
        user_b=user_b,
        defaults={
            'score': score,
            'status': MatchStatus.SUGGESTED,
            'initiated_by': request.user,
        }
    )
    
    if created:
        messages.success(request, f'Match request sent to {other_user.get_short_name()}!')
    else:
        if match.status == MatchStatus.SUGGESTED:
            messages.info(request, 'Match request already sent.')
        elif match.status == MatchStatus.ACCEPTED:
            messages.info(request, 'You are already matched with this user.')
        elif match.status == MatchStatus.DECLINED:
            # Re-open the match
            match.status = MatchStatus.SUGGESTED
            match.initiated_by = request.user
            match.score = score
            match.save()
            messages.success(request, f'Match request re-sent to {other_user.get_short_name()}!')
    
    return redirect('matching:match_suggestions')


@login_required
@require_POST
def accept_match(request, match_id):
    """Accept a match request."""
    match = get_object_or_404(Match, id=match_id)
    
    # Verify user is part of this match
    if request.user not in [match.user_a, match.user_b]:
        messages.error(request, 'You are not part of this match.')
        return redirect('matching:match_suggestions')
    
    if match.status != MatchStatus.SUGGESTED:
        messages.error(request, 'This match cannot be accepted.')
        return redirect('matching:match_suggestions')
    
    match.accept(request.user)
    messages.success(request, f'Match accepted! You can now chat with {match.other_user(request.user).get_short_name()}.')
    return redirect('matching:match_detail', match_id=match.id)


@login_required
@require_POST
def decline_match(request, match_id):
    """Decline a match request."""
    match = get_object_or_404(Match, id=match_id)
    
    if request.user not in [match.user_a, match.user_b]:
        messages.error(request, 'You are not part of this match.')
        return redirect('matching:match_suggestions')
    
    if match.status != MatchStatus.SUGGESTED:
        messages.error(request, 'This match cannot be declined.')
        return redirect('matching:match_suggestions')
    
    other_user = match.other_user(request.user)
    match.decline(request.user)
    messages.success(request, f'Match with {other_user.get_short_name()} declined.')
    return redirect('matching:match_suggestions')


@login_required
def match_detail(request, match_id):
    """View match details and start chat/session."""
    match = get_object_or_404(
        Match.objects.select_related('user_a', 'user_b'),
        id=match_id
    )
    
    if request.user not in [match.user_a, match.user_b]:
        messages.error(request, 'You are not part of this match.')
        return redirect('matching:match_suggestions')
    
    other_user = match.other_user(request.user)
    
    # Get overlapping skills
    overlaps = match.get_overlapping_skills()
    
    # Get sessions for this match
    from sessions_app.models import SwapSession
    sessions = SwapSession.objects.filter(match=match).select_related('teacher', 'learner', 'skill').order_by('-scheduled_at')
    
    context = {
        'match': match,
        'other_user': other_user,
        'overlaps': overlaps,
        'sessions': sessions,
        'is_mutual': match.is_mutual(),
    }
    return render(request, 'matching/detail.html', context)
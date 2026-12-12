"""
Views for sessions app.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.utils import timezone
from .models import SwapSession, SessionStatus, SessionMode
from .forms import SwapSessionForm
from matching.models import Match, MatchStatus


@login_required
def session_list(request):
    """List all sessions for the current user."""
    # Upcoming sessions
    upcoming = SwapSession.objects.filter(
        Q(teacher=request.user) | Q(learner=request.user),
        status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
        scheduled_at__gte=timezone.now()
    ).select_related('match', 'teacher', 'learner', 'skill').order_by('scheduled_at')
    
    # Past sessions
    past = SwapSession.objects.filter(
        Q(teacher=request.user) | Q(learner=request.user),
        status__in=[SessionStatus.COMPLETED, SessionStatus.CANCELLED]
    ).select_related('match', 'teacher', 'learner', 'skill').order_by('-scheduled_at')
    
    # Pending confirmation
    pending = SwapSession.objects.filter(
        Q(teacher=request.user) | Q(learner=request.user),
        status=SessionStatus.PENDING
    ).select_related('match', 'teacher', 'learner', 'skill').order_by('scheduled_at')
    
    context = {
        'upcoming_sessions': upcoming,
        'past_sessions': past,
        'pending_sessions': pending,
    }
    return render(request, 'sessions_app/list.html', context)


@login_required
def create_session(request, match_id):
    """Create a new session for a match."""
    match = get_object_or_404(
        Match.objects.select_related('user_a', 'user_b'),
        id=match_id,
        status=MatchStatus.ACCEPTED
    )
    
    if request.user not in [match.user_a, match.user_b]:
        messages.error(request, 'You are not part of this match.')
        return redirect('matching:match_suggestions')
    
    other_user = match.other_user(request.user)
    
    # Get overlapping skills for this match
    overlaps = match.get_overlapping_skills()
    
    # Build skill choices: skills that requester offers and other wants, or vice versa
    from skills.models import UserSkill, SkillType
    
    # Skills I can teach (I offer, they want)
    my_offers = UserSkill.objects.filter(
        user=request.user,
        type=SkillType.OFFER,
        skill_id__in=overlaps.get('a_offers_b_wants', set()) if request.user == match.user_a else overlaps.get('b_offers_a_wants', set())
    ).select_related('skill')
    
    # Skills they can teach (they offer, I want)
    their_offers = UserSkill.objects.filter(
        user=other_user,
        type=SkillType.OFFER,
        skill_id__in=overlaps.get('b_offers_a_wants', set()) if request.user == match.user_a else overlaps.get('a_offers_b_wants', set())
    ).select_related('skill')
    
    if request.method == 'POST':
        form = SwapSessionForm(request.POST, user=request.user, match=match)
        if form.is_valid():
            session = form.save(commit=False)
            session.match = match
            session.save()
            messages.success(request, 'Session proposed! Waiting for confirmation.')
            return redirect('sessions_app:session_detail', session_id=session.id)
    else:
        form = SwapSessionForm(user=request.user, match=match)
    
    context = {
        'form': form,
        'match': match,
        'other_user': other_user,
        'my_offers': my_offers,
        'their_offers': their_offers,
    }
    return render(request, 'sessions_app/create.html', context)


@login_required
def session_detail(request, session_id):
    """View session details."""
    session = get_object_or_404(
        SwapSession.objects.select_related('match', 'teacher', 'learner', 'skill', 'match__user_a', 'match__user_b'),
        id=session_id
    )
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not part of this session.')
        return redirect('sessions_app:session_list')
    
    # Check if user can leave a review
    from reviews.models import Review
    can_review = False
    existing_review = None
    if session.status == SessionStatus.COMPLETED:
        existing_review = Review.objects.filter(session=session, reviewer=request.user).first()
        can_review = not existing_review
    
    context = {
        'session': session,
        'is_teacher': request.user == session.teacher,
        'can_review': can_review,
        'existing_review': existing_review,
    }
    return render(request, 'sessions_app/detail.html', context)


@login_required
@require_POST
def confirm_session(request, session_id):
    """Confirm a pending session."""
    session = get_object_or_404(SwapSession, id=session_id)
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not part of this session.')
        return redirect('sessions_app:session_list')
    
    if session.status != SessionStatus.PENDING:
        messages.error(request, 'This session cannot be confirmed.')
        return redirect('sessions_app:session_detail', session_id=session.id)
    
    session.confirm()
    messages.success(request, 'Session confirmed!')
    return redirect('sessions_app:session_detail', session_id=session.id)


@login_required
def reschedule_session(request, session_id):
    """Reschedule a session."""
    session = get_object_or_404(SwapSession, id=session_id)
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not part of this session.')
        return redirect('sessions_app:session_list')
    
    if session.status not in [SessionStatus.PENDING, SessionStatus.CONFIRMED]:
        messages.error(request, 'Cannot reschedule this session.')
        return redirect('sessions_app:session_detail', session_id=session.id)
    
    if request.method == 'POST':
        new_time = request.POST.get('scheduled_at')
        if new_time:
            try:
                from django.utils.dateparse import parse_datetime
                new_datetime = parse_datetime(new_time)
                if new_datetime:
                    session.reschedule(new_datetime, request.user)
                    messages.success(request, 'Session rescheduled successfully!')
                else:
                    messages.error(request, 'Invalid date/time format.')
            except Exception as e:
                messages.error(request, str(e))
        return redirect('sessions_app:session_detail', session_id=session.id)
    
    context = {'session': session}
    return render(request, 'sessions_app/reschedule.html', context)


@login_required
@require_POST
def cancel_session(request, session_id):
    """Cancel a session."""
    session = get_object_or_404(SwapSession, id=session_id)
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not part of this session.')
        return redirect('sessions_app:session_list')
    
    if session.status in [SessionStatus.COMPLETED, SessionStatus.CANCELLED]:
        messages.error(request, 'Cannot cancel this session.')
        return redirect('sessions_app:session_detail', session_id=session.id)
    
    reason = request.POST.get('reason', '')
    session.cancel(request.user, reason)
    messages.success(request, 'Session cancelled.')
    return redirect('sessions_app:session_list')


@login_required
@require_POST
def complete_session(request, session_id):
    """Mark a session as completed."""
    session = get_object_or_404(SwapSession, id=session_id)
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not part of this session.')
        return redirect('sessions_app:session_list')
    
    if session.status != SessionStatus.CONFIRMED:
        messages.error(request, 'Only confirmed sessions can be completed.')
        return redirect('sessions_app:session_detail', session_id=session.id)
    
    session.complete()
    messages.success(request, 'Session marked as complete! You can now leave a review.')
    return redirect('sessions_app:session_detail', session_id=session.id)
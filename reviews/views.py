"""
Views for reviews app.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Review
from .forms import ReviewForm
from sessions_app.models import SwapSession, SessionStatus


@login_required
def review_list(request):
    """List reviews given and received by the user."""
    given = Review.objects.filter(reviewer=request.user).select_related('session', 'reviewee', 'session__skill')
    received = Review.objects.filter(reviewee=request.user).select_related('session', 'reviewer', 'session__skill')
    
    context = {
        'given_reviews': given,
        'received_reviews': received,
    }
    return render(request, 'reviews/list.html', context)


@login_required
def create_review(request, session_id):
    """Create a review for a completed session."""
    session = get_object_or_404(
        SwapSession.objects.select_related('teacher', 'learner', 'skill'),
        id=session_id,
        status=SessionStatus.COMPLETED
    )
    
    if request.user not in [session.teacher, session.learner]:
        messages.error(request, 'You are not a participant of this session.')
        return redirect('reviews:review_list')
    
    # Determine reviewee (the other person)
    reviewee = session.learner if request.user == session.teacher else session.teacher
    
    # Check if already reviewed
    existing = Review.objects.filter(session=session, reviewer=request.user).first()
    if existing:
        messages.info(request, 'You have already reviewed this session.')
        return redirect('reviews:edit_review', review_id=existing.id)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.session = session
            review.reviewer = request.user
            review.reviewee = reviewee
            review.save()
            messages.success(request, 'Review submitted successfully!')
            return redirect('sessions_app:session_detail', session_id=session.id)
    else:
        form = ReviewForm()
    
    context = {
        'form': form,
        'session': session,
        'reviewee': reviewee,
    }
    return render(request, 'reviews/create.html', context)


@login_required
def edit_review(request, review_id):
    """Edit an existing review."""
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, 'Review updated successfully!')
            return redirect('sessions_app:session_detail', session_id=review.session.id)
    else:
        form = ReviewForm(instance=review)
    
    context = {
        'form': form,
        'review': review,
    }
    return render(request, 'reviews/edit.html', context)


@login_required
@require_POST
def delete_review(request, review_id):
    """Delete a review."""
    review = get_object_or_404(Review, id=review_id, reviewer=request.user)
    session_id = review.session.id
    review.delete()
    messages.success(request, 'Review deleted.')
    return redirect('sessions_app:session_detail', session_id=session_id)
"""
Views for accounts app.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.template.loader import render_to_string
from django.contrib.sites.shortcuts import get_current_site
from django.db.models import Q, Avg
from .models import User
from .forms import SignupForm, LoginForm, ProfileEditForm
from matching.models import Match, MatchStatus
from sessions_app.models import SwapSession, SessionStatus
from reviews.models import Review
from chat.models import Message


def home(request):
    """Landing page."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return render(request, 'accounts/home.html')


def signup(request):
    """User registration with email verification."""
    if request.method == 'POST':
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = True  # Allow login before verification
            user.is_verified = False
            user.save()
            
            # Send verification email
            send_verification_email(request, user)
            
            messages.success(request, 'Account created! Please check your email to verify your account.')
            return redirect('accounts:login')
    else:
        form = SignupForm()
    return render(request, 'accounts/signup.html', {'form': form})


def send_verification_email(request, user):
    """Send email verification link."""
    from django.contrib.auth.tokens import default_token_generator
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    
    verification_url = request.build_absolute_uri(
        f'/verify-email/{uid}/{token}/'
    )
    
    subject = 'Verify your SkillSwap account'
    message = render_to_string('accounts/verification_email.html', {
        'user': user,
        'verification_url': verification_url,
    })
    
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message)


def verify_email(request, uidb64, token):
    """Verify user's email address."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    
    from django.contrib.auth.tokens import default_token_generator
    if user and default_token_generator.check_token(user, token):
        user.is_verified = True
        user.save()
        messages.success(request, 'Email verified successfully! You can now log in.')
    else:
        messages.error(request, 'Invalid or expired verification link.')
    
    return redirect('accounts:login')


def login_view(request):
    """User login."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get('remember'):
                request.session.set_expiry(0)
            messages.success(request, f'Welcome back, {user.get_short_name()}!')
            return redirect('accounts:dashboard')
    else:
        form = LoginForm(request)
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    """User logout."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:home')


@login_required
def profile(request):
    """User's own profile page."""
    user = request.user
    offered_skills = user.offered_skills
    wanted_skills = user.wanted_skills
    reviews_given = user.given_reviews.select_related('session', 'reviewee')
    reviews_received = user.received_reviews.select_related('session', 'reviewer')
    
    context = {
        'profile_user': user,
        'offered_skills': offered_skills,
        'wanted_skills': wanted_skills,
        'reviews_given': reviews_given,
        'reviews_received': reviews_received,
        'is_own_profile': True,
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile(request):
    """Edit user profile."""
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, 'accounts/edit_profile.html', {'form': form})


@login_required
def public_profile(request, user_id):
    """Public profile of another user."""
    profile_user = get_object_or_404(User, id=user_id)
    
    # Check if blocked
    if request.user.blocked_users.filter(id=profile_user.id).exists():
        messages.error(request, 'You cannot view this profile.')
        return redirect('accounts:dashboard')
    
    offered_skills = profile_user.offered_skills
    wanted_skills = profile_user.wanted_skills
    reviews_received = profile_user.received_reviews.select_related('session', 'reviewer')[:10]
    
    # Check if matched
    from matching.models import Match
    match = Match.objects.filter(
        (Q(user_a=request.user) & Q(user_b=profile_user)) |
        (Q(user_a=profile_user) & Q(user_b=request.user)),
        status=MatchStatus.ACCEPTED
    ).first()
    
    context = {
        'profile_user': profile_user,
        'offered_skills': offered_skills,
        'wanted_skills': wanted_skills,
        'reviews_received': reviews_received,
        'match': match,
        'is_own_profile': False,
    }
    return render(request, 'accounts/public_profile.html', context)


@login_required
def dashboard(request):
    """Main dashboard with matches, sessions, and messages."""
    user = request.user
    
    # Match suggestions (top 10)
    from matching.utils import find_potential_matches
    suggestions = find_potential_matches(user, limit=10)
    
    # Upcoming sessions
    upcoming_sessions = SwapSession.objects.filter(
        Q(teacher=user) | Q(learner=user),
        status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
        scheduled_at__gte=timezone.now()
    ).select_related('match', 'teacher', 'learner', 'skill').order_by('scheduled_at')[:5]
    
    # Unread messages count
    from matching.models import Match
    matched_user_ids = Match.objects.filter(
        Q(user_a=user) | Q(user_b=user),
        status=MatchStatus.ACCEPTED
    ).values_list('user_a_id', 'user_b_id')
    
    matched_ids = set()
    for ua, ub in matched_user_ids:
        matched_ids.add(ua)
        matched_ids.add(ub)
    matched_ids.discard(user.id)
    
    unread_count = Message.objects.filter(
        match__in=Match.objects.filter(
            Q(user_a=user) | Q(user_b=user),
            status=MatchStatus.ACCEPTED
        ),
        is_read=False
    ).exclude(sender=user).count()
    
    sessions_taught_count = user.teaching_sessions.filter(status='COMPLETED').count()
    sessions_learned_count = user.learning_sessions.filter(status='COMPLETED').count()
    
    context = {
        'suggestions': suggestions,
        'upcoming_sessions': upcoming_sessions,
        'unread_count': unread_count,
        'sessions_taught_count': sessions_taught_count,
        'sessions_learned_count': sessions_learned_count,
    }
    return render(request, 'accounts/dashboard.html', context)


def search_users(request):
    """Search and filter users by skill, category, rating."""
    from skills.models import Skill, UserSkill, SkillType, SkillCategory
    
    query = request.GET.get('q', '')
    skill_id = request.GET.get('skill')
    category = request.GET.get('category')
    min_rating = request.GET.get('min_rating')
    
    users = User.objects.filter(is_active=True).exclude(id=request.user.id if request.user.is_authenticated else None)
    
    if query:
        users = users.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query) |
            Q(college__icontains=query) |
            Q(bio__icontains=query)
        )
    
    if skill_id:
        users = users.filter(user_skills__skill_id=skill_id)
    
    if category:
        users = users.filter(user_skills__skill__category=category)
    
    if min_rating:
        users = users.filter(average_rating__gte=float(min_rating))
    
    users = users.distinct().select_related().prefetch_related(
        'user_skills__skill'
    ).order_by('-average_rating', '-created_at')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(users, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    skills = Skill.objects.all().order_by('name')
    categories = SkillCategory.choices
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'selected_skill': int(skill_id) if skill_id else None,
        'selected_category': category,
        'min_rating': min_rating,
        'skills': skills,
        'categories': categories,
    }
    return render(request, 'accounts/search.html', context)

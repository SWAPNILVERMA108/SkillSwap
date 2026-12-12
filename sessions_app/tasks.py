"""
Celery tasks for sessions app.
"""
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from sessions_app.models import SwapSession, SessionStatus


@shared_task
def send_session_reminders():
    """
    Send email reminders 1 hour before sessions.
    Called every 15 minutes by Celery Beat.
    """
    now = timezone.now()
    # Sessions starting in 1 hour (with 15 min window)
    reminder_window_start = now + timedelta(minutes=45)
    reminder_window_end = now + timedelta(minutes=75)
    
    sessions = SwapSession.objects.filter(
        status=SessionStatus.CONFIRMED,
        scheduled_at__gte=reminder_window_start,
        scheduled_at__lte=reminder_window_end
    ).select_related('teacher', 'learner', 'skill')
    
    sent_count = 0
    for session in sessions:
        # Send to teacher
        if session.teacher.email:
            send_reminder_email(session, session.teacher, is_teacher=True)
            sent_count += 1
        
        # Send to learner
        if session.learner.email:
            send_reminder_email(session, session.learner, is_teacher=False)
            sent_count += 1
    
    return f"Sent {sent_count} session reminders"


def send_reminder_email(session, user, is_teacher):
    """Send session reminder email."""
    role = 'teacher' if is_teacher else 'learner'
    other_user = session.learner if is_teacher else session.teacher
    
    subject = f'Reminder: Your SkillSwap session in 1 hour'
    
    context = {
        'user': user,
        'session': session,
        'role': role,
        'other_user': other_user,
        'meeting_link': session.meeting_link,
        'location': session.location,
    }
    
    html_message = render_to_string('sessions_app/reminder_email.html', context)
    text_message = render_to_string('sessions_app/reminder_email.txt', context)
    
    send_mail(
        subject,
        text_message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        html_message=html_message,
        fail_silently=True,
    )


@shared_task
def send_session_confirmation(session_id):
    """Send confirmation email when session is confirmed."""
    try:
        session = SwapSession.objects.select_related('teacher', 'learner', 'skill').get(id=session_id)
    except SwapSession.DoesNotExist:
        return "Session not found"
    
    for user, is_teacher in [(session.teacher, True), (session.learner, False)]:
        if user.email:
            send_confirmation_email(session, user, is_teacher)
    
    return f"Sent confirmation emails for session {session_id}"


def send_confirmation_email(session, user, is_teacher):
    """Send session confirmation email."""
    role = 'teacher' if is_teacher else 'learner'
    other_user = session.learner if is_teacher else session.teacher
    
    subject = f'Session Confirmed: {session.skill.name} on {session.scheduled_at.strftime("%B %d, %Y")}'
    
    context = {
        'user': user,
        'session': session,
        'role': role,
        'other_user': other_user,
    }
    
    html_message = render_to_string('sessions_app/confirmation_email.html', context)
    text_message = render_to_string('sessions_app/confirmation_email.txt', context)
    
    send_mail(
        subject,
        text_message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        html_message=html_message,
        fail_silently=True,
    )
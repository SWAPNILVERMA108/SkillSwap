"""
Views for chat app.
"""
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Max
from matching.models import Match, MatchStatus
from .models import Message


@login_required
def chat_list(request):
    """List all chat conversations for the user."""
    # Get accepted matches
    matches = Match.objects.filter(
        Q(user_a=request.user) | Q(user_b=request.user),
        status=MatchStatus.ACCEPTED
    ).select_related('user_a', 'user_b').prefetch_related(
        'messages'
    ).annotate(
        last_message_time=Max('messages__timestamp')
    ).order_by('-last_message_time')
    
    # Build chat list with unread counts
    chat_data = []
    for match in matches:
        other_user = match.other_user(request.user)
        last_message = match.messages.order_by('-timestamp').first()
        unread_count = match.messages.filter(is_read=False).exclude(sender=request.user).count()
        
        chat_data.append({
            'match': match,
            'other_user': other_user,
            'last_message': last_message,
            'unread_count': unread_count,
        })
    
    context = {'chat_data': chat_data}
    return render(request, 'chat/list.html', context)


@login_required
def chat_room(request, match_id):
    """Chat room for a specific match."""
    match = get_object_or_404(
        Match.objects.select_related('user_a', 'user_b'),
        id=match_id,
        status=MatchStatus.ACCEPTED
    )
    
    if request.user not in [match.user_a, match.user_b]:
        from django.contrib import messages
        messages.error(request, 'You are not part of this match.')
        return redirect('chat:chat_list')
    
    other_user = match.other_user(request.user)
    
    # Get messages
    messages_qs = match.messages.select_related('sender').order_by('timestamp')
    
    # Mark unread messages as read
    unread_messages = messages_qs.filter(is_read=False).exclude(sender=request.user)
    for msg in unread_messages:
        msg.mark_as_read()
    
    context = {
        'match': match,
        'other_user': other_user,
        'messages': messages_qs,
    }
    return render(request, 'chat/room.html', context)
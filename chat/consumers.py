"""
WebSocket consumers for chat app.
"""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from matching.models import Match, MatchStatus
from .models import Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.match_id = self.scope['url_route']['kwargs']['match_id']
        self.room_group_name = f'chat_{self.match_id}'
        self.user = self.scope['user']
        
        # Check authentication
        if isinstance(self.user, AnonymousUser) or not self.user.is_authenticated:
            await self.close()
            return
        
        # Verify user is part of this match
        match = await self.get_match()
        if not match or self.user not in [match.user_a, match.user_b]:
            await self.close()
            return
        
        if match.status != MatchStatus.ACCEPTED:
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_text = data.get('message', '').strip()
            
            if not message_text:
                return
            
            # Save message to database
            message = await self.save_message(message_text)
            
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message_text,
                    'sender_id': self.user.id,
                    'sender_name': self.user.get_short_name(),
                    'sender_email': self.user.email,
                    'timestamp': message.timestamp.isoformat(),
                    'message_id': message.id,
                }
            )
        except json.JSONDecodeError:
            pass
    
    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'sender_email': event['sender_email'],
            'timestamp': event['timestamp'],
            'message_id': event['message_id'],
            'is_own': event['sender_id'] == self.user.id,
        }))
    
    @database_sync_to_async
    def get_match(self):
        try:
            return Match.objects.select_related('user_a', 'user_b').get(id=self.match_id)
        except Match.DoesNotExist:
            return None
    
    @database_sync_to_async
    def save_message(self, text):
        match = Match.objects.get(id=self.match_id)
        message = Message.objects.create(
            match=match,
            sender=self.user,
            text=text
        )
        return message
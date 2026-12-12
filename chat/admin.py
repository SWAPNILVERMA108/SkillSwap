"""
Admin configuration for chat app.
"""
from django.contrib import admin
from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('match', 'sender', 'text_preview', 'timestamp', 'is_read')
    list_filter = ('is_read', 'timestamp')
    search_fields = ('sender__email', 'text', 'match__user_a__email', 'match__user_b__email')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp', 'read_at')
    raw_id_fields = ('match', 'sender')
    
    def text_preview(self, obj):
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Message'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('match', 'sender')
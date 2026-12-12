"""
Admin configuration for matching app.
"""
from django.contrib import admin
from .models import Match


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('user_a', 'user_b', 'score', 'status', 'initiated_by', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user_a__email', 'user_b__email', 'initiated_by__email')
    ordering = ('-score', '-created_at')
    readonly_fields = ('created_at', 'updated_at', 'accepted_at')
    raw_id_fields = ('user_a', 'user_b', 'initiated_by', 'accepted_by')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user_a', 'user_b', 'initiated_by', 'accepted_by')
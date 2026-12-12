"""
Admin configuration for sessions app.
"""
from django.contrib import admin
from .models import SwapSession


@admin.register(SwapSession)
class SwapSessionAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'learner', 'skill', 'scheduled_at', 'duration', 'mode', 'status')
    list_filter = ('status', 'mode', 'scheduled_at', 'skill__category')
    search_fields = ('teacher__email', 'learner__email', 'skill__name')
    ordering = ('-scheduled_at',)
    readonly_fields = ('created_at', 'updated_at', 'cancelled_at')
    raw_id_fields = ('match', 'teacher', 'learner', 'skill', 'cancelled_by')
    date_hierarchy = 'scheduled_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('match', 'teacher', 'learner', 'skill', 'cancelled_by')
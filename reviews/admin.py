"""
Admin configuration for reviews app.
"""
from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('session', 'reviewer', 'reviewee', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('reviewer__email', 'reviewee__email', 'comment')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('session', 'reviewer', 'reviewee')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('session', 'reviewer', 'reviewee')
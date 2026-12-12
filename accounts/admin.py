"""
Admin configuration for accounts app.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'first_name', 'last_name', 'college', 'year_of_study', 'is_verified', 'is_staff', 'created_at')
    list_filter = ('is_verified', 'is_staff', 'is_superuser', 'is_active', 'college', 'year_of_study')
    search_fields = ('email', 'username', 'first_name', 'last_name', 'college')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at', 'average_rating')
    
    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'bio', 'college', 'year_of_study', 'profile_photo', 'timezone')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_verified', 'groups', 'user_permissions')}),
        ('Ratings', {'fields': ('average_rating',)}),
        ('Blocked Users', {'fields': ('blocked_users',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'first_name', 'last_name', 'password1', 'password2'),
        }),
    )
    
    filter_horizontal = ('groups', 'user_permissions', 'blocked_users')
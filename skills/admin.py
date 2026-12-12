"""
Admin configuration for skills app.
"""
from django.contrib import admin
from .models import Skill, UserSkill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'created_at')
    list_filter = ('category', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(UserSkill)
class UserSkillAdmin(admin.ModelAdmin):
    list_display = ('user', 'skill', 'type', 'proficiency', 'created_at')
    list_filter = ('type', 'proficiency', 'skill__category', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'skill__name')
    ordering = ('-created_at',)
    raw_id_fields = ('user', 'skill')
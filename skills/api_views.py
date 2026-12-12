"""
API views for skills app.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from .models import Skill, UserSkill, SkillType
from .serializers import SkillSerializer, SkillCategorySerializer, UserSkillSerializer, UserSkillCreateSerializer
from accounts.permissions import IsOwnerOrReadOnly


class IsSkillOwner(permissions.BasePermission):
    """Permission to only allow owners of a UserSkill to edit it."""
    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for browsing skills."""
    queryset = Skill.objects.all().order_by('category', 'name')
    serializer_class = SkillSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['category']
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'category']
    ordering = ['category', 'name']
    
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """Get skills grouped by category."""
        skills_by_category = {}
        for skill in self.get_queryset():
            if skill.category not in skills_by_category:
                skills_by_category[skill.category] = []
            skills_by_category[skill.category].append(skill)
        
        data = []
        for category, skills in skills_by_category.items():
            data.append({
                'category': category,
                'label': dict(Skill.SkillCategory.choices).get(category, category),
                'skills': SkillSerializer(skills, many=True, context={'request': request}).data
            })
        return Response(data)


class UserSkillViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user's skills."""
    serializer_class = UserSkillSerializer
    permission_classes = [permissions.IsAuthenticated, IsSkillOwner]
    filterset_fields = ['type', 'skill__category']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return UserSkill.objects.filter(user=self.request.user).select_related('skill')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserSkillCreateSerializer
        return UserSkillSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        # Determine skill type from URL or query param
        if self.action == 'create':
            # Check URL pattern or query param
            skill_type = self.request.query_params.get('type', SkillType.OFFER)
            context['skill_type'] = skill_type
        return context
    
    def perform_create(self, serializer):
        skill_type = self.request.query_params.get('type', SkillType.OFFER)
        serializer.save(user=self.request.user, type=skill_type)
    
    @action(detail=False, methods=['get'])
    def offered(self, request):
        """Get user's offered skills."""
        skills = self.get_queryset().filter(type=SkillType.OFFER)
        serializer = self.get_serializer(skills, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def wanted(self, request):
        """Get user's wanted skills."""
        skills = self.get_queryset().filter(type=SkillType.WANT)
        serializer = self.get_serializer(skills, many=True)
        return Response(serializer.data)
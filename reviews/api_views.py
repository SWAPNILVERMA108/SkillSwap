"""
API views for reviews app.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from .models import Review
from .serializers import ReviewSerializer, ReviewCreateSerializer, ReviewUpdateSerializer
from sessions_app.models import SwapSession, SessionStatus


class IsReviewOwner(permissions.BasePermission):
    """Permission to only allow review owner to edit/delete."""
    def has_object_permission(self, request, view, obj):
        return obj.reviewer == request.user


class ReviewViewSet(viewsets.ModelViewSet):
    """ViewSet for managing reviews."""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated, IsReviewOwner]
    filterset_fields = ['reviewee', 'rating']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return Review.objects.filter(
            Q(reviewer=self.request.user) | Q(reviewee=self.request.user)
        ).select_related('session', 'reviewer', 'reviewee', 'session__skill')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReviewCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ReviewUpdateSerializer
        return ReviewSerializer
    
    @action(detail=False, methods=['get'])
    def given(self, request):
        """Get reviews given by current user."""
        reviews = self.get_queryset().filter(reviewer=request.user)
        page = self.paginate_queryset(reviews)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(reviews, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def received(self, request):
        """Get reviews received by current user."""
        reviews = self.get_queryset().filter(reviewee=request.user)
        page = self.paginate_queryset(reviews)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(reviews, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get sessions that can be reviewed."""
        from sessions_app.models import SwapSession, SessionStatus
        
        # Completed sessions where user hasn't reviewed yet
        reviewed_session_ids = Review.objects.filter(reviewer=request.user).values_list('session_id', flat=True)
        
        sessions = SwapSession.objects.filter(
            Q(teacher=request.user) | Q(learner=request.user),
            status=SessionStatus.COMPLETED
        ).exclude(id__in=reviewed_session_ids).select_related('teacher', 'learner', 'skill')
        
        # Return sessions that can be reviewed
        data = []
        for session in sessions:
            reviewee = session.learner if request.user == session.teacher else session.teacher
            data.append({
                'session_id': session.id,
                'skill': session.skill.name,
                'reviewee': {
                    'id': reviewee.id,
                    'name': reviewee.get_full_name(),
                },
                'completed_at': session.updated_at,
            })
        return Response(data)
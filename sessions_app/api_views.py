"""
API views for sessions app.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import SwapSession, SessionStatus
from .serializers import SwapSessionSerializer, SwapSessionCreateSerializer, SwapSessionRescheduleSerializer, SwapSessionCancelSerializer
from matching.models import Match, MatchStatus


class IsSessionParticipant(permissions.BasePermission):
    """Permission to only allow session participants to view/edit."""
    def has_object_permission(self, request, view, obj):
        return request.user in [obj.teacher, obj.learner]


class SwapSessionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing sessions."""
    serializer_class = SwapSessionSerializer
    permission_classes = [permissions.IsAuthenticated, IsSessionParticipant]
    filterset_fields = ['status', 'mode']
    ordering = ['-scheduled_at']
    
    def get_queryset(self):
        return SwapSession.objects.filter(
            Q(teacher=self.request.user) | Q(learner=self.request.user)
        ).select_related('match', 'teacher', 'learner', 'skill')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SwapSessionCreateSerializer
        return SwapSessionSerializer
    
    def perform_create(self, serializer):
        # Validation is done in serializer and model
        session = serializer.save()
        # Send confirmation emails (async in production)
        from sessions_app.tasks import send_session_confirmation
        send_session_confirmation.delay(session.id)
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm a pending session."""
        session = self.get_object()
        
        if session.status != SessionStatus.PENDING:
            return Response(
                {'error': 'This session cannot be confirmed.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.confirm()
        serializer = self.get_serializer(session)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reschedule(self, request, pk=None):
        """Reschedule a session."""
        session = self.get_object()
        
        if session.status not in [SessionStatus.PENDING, SessionStatus.CONFIRMED]:
            return Response(
                {'error': 'Cannot reschedule this session.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = SwapSessionRescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            session.reschedule(serializer.validated_data['scheduled_at'], request.user)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
        session_serializer = self.get_serializer(session)
        return Response(session_serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a session."""
        session = self.get_object()
        
        if session.status in [SessionStatus.COMPLETED, SessionStatus.CANCELLED]:
            return Response(
                {'error': 'Cannot cancel this session.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = SwapSessionCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        session.cancel(request.user, serializer.validated_data.get('reason', ''))
        session_serializer = self.get_serializer(session)
        return Response(session_serializer.data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Mark a session as completed."""
        session = self.get_object()
        
        if session.status != SessionStatus.CONFIRMED:
            return Response(
                {'error': 'Only confirmed sessions can be completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.complete()
        serializer = self.get_serializer(session)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming sessions."""
        from django.utils import timezone
        sessions = self.get_queryset().filter(
            status__in=[SessionStatus.PENDING, SessionStatus.CONFIRMED],
            scheduled_at__gte=timezone.now()
        ).order_by('scheduled_at')
        
        page = self.paginate_queryset(sessions)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(sessions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def past(self, request):
        """Get past sessions."""
        from django.utils import timezone
        sessions = self.get_queryset().filter(
            status__in=[SessionStatus.COMPLETED, SessionStatus.CANCELLED]
        ).order_by('-scheduled_at')
        
        page = self.paginate_queryset(sessions)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(sessions, many=True)
        return Response(serializer.data)
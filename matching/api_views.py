"""
API views for matching app.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Match, MatchStatus
from .serializers import MatchSerializer, MatchSuggestionSerializer
from .utils import find_potential_matches, create_or_update_matches_for_user
from accounts.models import User


class IsMatchParticipant(permissions.BasePermission):
    """Permission to only allow match participants to view/edit."""
    def has_object_permission(self, request, view, obj):
        return request.user in [obj.user_a, obj.user_b]


class MatchViewSet(viewsets.ModelViewSet):
    """ViewSet for managing matches."""
    serializer_class = MatchSerializer
    permission_classes = [permissions.IsAuthenticated, IsMatchParticipant]
    filterset_fields = ['status']
    ordering = ['-score', '-created_at']
    
    def get_queryset(self):
        return Match.objects.filter(
            Q(user_a=self.request.user) | Q(user_b=self.request.user)
        ).select_related('user_a', 'user_b', 'initiated_by', 'accepted_by')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return MatchSuggestionSerializer
        return MatchSerializer
    
    @action(detail=False, methods=['get'])
    def suggestions(self, request):
        """Get match suggestions for current user."""
        # Refresh matches
        create_or_update_matches_for_user(request.user)
        
        suggestions = Match.objects.filter(
            Q(user_a=request.user) | Q(user_b=request.user),
            status=MatchStatus.SUGGESTED
        ).select_related('user_a', 'user_b').order_by('-score')
        
        page = self.paginate_queryset(suggestions)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(suggestions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def accepted(self, request):
        """Get accepted matches."""
        matches = Match.objects.filter(
            Q(user_a=request.user) | Q(user_b=request.user),
            status=MatchStatus.ACCEPTED
        ).select_related('user_a', 'user_b').order_by('-created_at')
        
        page = self.paginate_queryset(matches)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(matches, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept a match request."""
        match = self.get_object()
        
        if match.status != MatchStatus.SUGGESTED:
            return Response(
                {'error': 'This match cannot be accepted.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if request.user not in [match.user_a, match.user_b]:
            return Response(
                {'error': 'You are not part of this match.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        match.accept(request.user)
        serializer = self.get_serializer(match)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def decline(self, request, pk=None):
        """Decline a match request."""
        match = self.get_object()
        
        if match.status != MatchStatus.SUGGESTED:
            return Response(
                {'error': 'This match cannot be declined.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if request.user not in [match.user_a, match.user_b]:
            return Response(
                {'error': 'You are not part of this match.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        match.decline(request.user)
        serializer = self.get_serializer(match)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def request_match(self, request, pk=None):
        """Send a match request to a user."""
        other_user = get_object_or_404(User, pk=pk)
        
        if other_user == request.user:
            return Response(
                {'error': 'You cannot match with yourself.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if request.user.blocked_users.filter(id=other_user.id).exists():
            return Response(
                {'error': 'You have blocked this user.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if other_user.blocked_users.filter(id=request.user.id).exists():
            return Response(
                {'error': 'This user has blocked you.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from matching.utils import calculate_match_score
        score = calculate_match_score(request.user, other_user)
        
        if score == 0:
            return Response(
                {'error': 'No matching skills found with this user.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_a, user_b = (request.user, other_user) if request.user.id < other_user.id else (other_user, request.user)
        
        match, created = Match.objects.get_or_create(
            user_a=user_a,
            user_b=user_b,
            defaults={
                'score': score,
                'status': MatchStatus.SUGGESTED,
                'initiated_by': request.user,
            }
        )
        
        if not created and match.status == MatchStatus.DECLINED:
            match.status = MatchStatus.SUGGESTED
            match.initiated_by = request.user
            match.score = score
            match.save()
            created = True
        
        serializer = self.get_serializer(match)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
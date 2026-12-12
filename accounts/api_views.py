"""
API views for accounts app.
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from django.db.models import Q, Avg
from .models import User
from .serializers import UserSerializer, RegisterSerializer, ProfileSerializer
from matching.models import Match, MatchStatus
from sessions_app.models import SwapSession, SessionStatus
from reviews.models import Review
from skills.models import UserSkill, SkillType

User = get_user_model()


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Permission to only allow owners to edit their own objects."""
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj == request.user


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing users."""
    queryset = User.objects.filter(is_active=True).select_related().prefetch_related('user_skills__skill')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['college', 'year_of_study']
    search_fields = ['first_name', 'last_name', 'email', 'college', 'bio']
    ordering_fields = ['average_rating', 'created_at']
    ordering = ['-average_rating']
    
    def get_queryset(self):
        qs = super().get_queryset()
        # Exclude current user
        return qs.exclude(id=self.request.user.id)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user's profile."""
        serializer = ProfileSerializer(request.user, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        """Block a user."""
        user = self.get_object()
        request.user.blocked_users.add(user)
        return Response({'status': 'user blocked'})
    
    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        """Unblock a user."""
        user = self.get_object()
        request.user.blocked_users.remove(user)
        return Response({'status': 'user unblocked'})


class RegisterView(viewsets.GenericViewSet):
    """Registration endpoint."""
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Send verification email (async in production)
        from accounts.views import send_verification_email
        send_verification_email(request, user)
        
        return Response({
            'message': 'Registration successful. Please check your email to verify.',
            'user': UserSerializer(user, context={'request': request}).data
        }, status=status.HTTP_201_CREATED)
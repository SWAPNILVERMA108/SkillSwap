"""
API URL configuration for SkillSwap.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

# Import viewsets from each app
from accounts.api_views import UserViewSet, RegisterView
from skills.api_views import SkillViewSet, UserSkillViewSet
from matching.api_views import MatchViewSet
from sessions_app.api_views import SwapSessionViewSet
from reviews.api_views import ReviewViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'skills', SkillViewSet, basename='skill')
router.register(r'my-skills', UserSkillViewSet, basename='user-skill')
router.register(r'matches', MatchViewSet, basename='match')
router.register(r'sessions', SwapSessionViewSet, basename='session')
router.register(r'reviews', ReviewViewSet, basename='review')

urlpatterns = [
    # Auth endpoints
    path('auth/register/', RegisterView.as_view({'post': 'create'}), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # API endpoints
    path('', include(router.urls)),
]
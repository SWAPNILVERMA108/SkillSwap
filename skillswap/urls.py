"""
URL configuration for SkillSwap project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
"""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


def health_check(request):
    return JsonResponse({'status': 'ok'})


urlpatterns = [
    path('health', health_check, name='health'),
    path('health/', health_check),
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('skills/', include('skills.urls')),
    path('matches/', include('matching.urls')),
    path('sessions/', include('sessions_app.urls')),
    path('reviews/', include('reviews.urls')),
    path('chat/', include('chat.urls')),
    path('api/', include('skillswap.api_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

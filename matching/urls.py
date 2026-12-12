"""
URLs for matching app.
"""
from django.urls import path
from . import views

app_name = 'matching'

urlpatterns = [
    path('', views.match_suggestions, name='match_suggestions'),
    path('request/<int:user_id>/', views.request_match, name='request_match'),
    path('accept/<int:match_id>/', views.accept_match, name='accept_match'),
    path('decline/<int:match_id>/', views.decline_match, name='decline_match'),
    path('<int:match_id>/', views.match_detail, name='match_detail'),
]
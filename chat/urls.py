"""
URLs for chat app.
"""
from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('<int:match_id>/', views.chat_room, name='chat_room'),
]
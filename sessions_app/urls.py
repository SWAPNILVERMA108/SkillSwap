"""
URLs for sessions app.
"""
from django.urls import path
from . import views

app_name = 'sessions_app'

urlpatterns = [
    path('', views.session_list, name='session_list'),
    path('create/<int:match_id>/', views.create_session, name='create_session'),
    path('<int:session_id>/', views.session_detail, name='session_detail'),
    path('<int:session_id>/confirm/', views.confirm_session, name='confirm_session'),
    path('<int:session_id>/reschedule/', views.reschedule_session, name='reschedule_session'),
    path('<int:session_id>/cancel/', views.cancel_session, name='cancel_session'),
    path('<int:session_id>/complete/', views.complete_session, name='complete_session'),
]
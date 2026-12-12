"""
URLs for skills app.
"""
from django.urls import path
from . import views

app_name = 'skills'

urlpatterns = [
    path('', views.skill_list, name='skill_list'),
    path('my-skills/', views.my_skills, name='my_skills'),
    path('add/<str:skill_type>/', views.add_skill, name='add_skill'),
    path('remove/<int:userskill_id>/', views.remove_skill, name='remove_skill'),
    path('edit/<int:userskill_id>/', views.edit_skill, name='edit_skill'),
]
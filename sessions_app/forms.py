"""
Forms for sessions app.
"""
from django import forms
from django.utils import timezone
from .models import SwapSession, SessionMode
from skills.models import UserSkill, SkillType
from matching.models import Match


class SwapSessionForm(forms.ModelForm):
    class Meta:
        model = SwapSession
        fields = ('skill', 'scheduled_at', 'duration', 'mode', 'meeting_link', 'location', 'teacher_notes')
        widgets = {
            'skill': forms.Select(attrs={'class': 'form-select'}),
            'scheduled_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'duration': forms.NumberInput(attrs={'class': 'form-control', 'min': 15, 'max': 480, 'step': 15}),
            'mode': forms.Select(attrs={'class': 'form-select'}),
            'meeting_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://meet.example.com/...'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Building, Room, Address'}),
            'teacher_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any notes for the session...'}),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        match = kwargs.pop('match', None)
        super().__init__(*args, **kwargs)
        
        # Set minimum time to now + 30 minutes
        min_time = timezone.now() + timezone.timedelta(minutes=30)
        self.fields['scheduled_at'].widget.attrs['min'] = min_time.strftime('%Y-%m-%dT%H:%M')
        
        if user and match:
            # Determine which skills this user can teach in this match
            other_user = match.other_user(user)
            
            # Skills I offer that they want
            my_teaching_skills = UserSkill.objects.filter(
                user=user,
                type=SkillType.OFFER,
                skill__in=UserSkill.objects.filter(user=other_user, type=SkillType.WANT).values('skill')
            ).select_related('skill')
            
            # Skills they offer that I want (I would be learner)
            their_teaching_skills = UserSkill.objects.filter(
                user=other_user,
                type=SkillType.OFFER,
                skill__in=UserSkill.objects.filter(user=user, type=SkillType.WANT).values('skill')
            ).select_related('skill')
            
            # Combine all possible skills for this match
            all_skills = set()
            skill_choices = []
            
            for us in my_teaching_skills:
                if us.skill_id not in all_skills:
                    all_skills.add(us.skill_id)
                    skill_choices.append((us.skill_id, f'{us.skill.name} (I teach)'))
            
            for us in their_teaching_skills:
                if us.skill_id not in all_skills:
                    all_skills.add(us.skill_id)
                    skill_choices.append((us.skill_id, f'{us.skill.name} (They teach)'))
            
            self.fields['skill'].choices = [('', 'Select a skill...')] + skill_choices
            self.fields['skill'].required = True
            
            # Duration choices
            self.fields['duration'].help_text = 'Duration in minutes (15-480)'
            self.fields['duration'].initial = 60
        
        # Mode field
        self.fields['mode'].choices = SessionMode.choices
        self.fields['mode'].initial = SessionMode.ONLINE
        
        # Conditional fields help text
        self.fields['meeting_link'].help_text = 'Required for online sessions'
        self.fields['location'].help_text = 'Required for offline sessions'
    
    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get('mode')
        meeting_link = cleaned_data.get('meeting_link')
        location = cleaned_data.get('location')
        scheduled_at = cleaned_data.get('scheduled_at')
        
        if mode == SessionMode.ONLINE and not meeting_link:
            self.add_error('meeting_link', 'Meeting link is required for online sessions.')
        
        if mode == SessionMode.OFFLINE and not location:
            self.add_error('location', 'Location is required for offline sessions.')
        
        if scheduled_at and scheduled_at <= timezone.now() + timezone.timedelta(minutes=30):
            self.add_error('scheduled_at', 'Session must be scheduled at least 30 minutes in the future.')
        
        return cleaned_data
"""
Forms for skills app.
"""
from django import forms
from .models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory


class UserSkillForm(forms.ModelForm):
    class Meta:
        model = UserSkill
        fields = ('skill', 'proficiency', 'notes')
        widgets = {
            'skill': forms.Select(attrs={'class': 'form-select'}),
            'proficiency': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes about your experience...'}),
        }
    
    def __init__(self, *args, **kwargs):
        skill_type = kwargs.pop('skill_type', None)
        super().__init__(*args, **kwargs)
        
        # Filter skills based on type (optional: could show all)
        self.fields['skill'].queryset = Skill.objects.all().order_by('category', 'name')
        self.fields['skill'].empty_label = 'Select a skill...'
        
        # Set proficiency choices
        self.fields['proficiency'].choices = ProficiencyLevel.choices
        self.fields['proficiency'].initial = ProficiencyLevel.BEGINNER
        
        # If editing, skill field should be read-only
        if self.instance and self.instance.pk:
            self.fields['skill'].disabled = True
    
    def clean(self):
        cleaned_data = super().clean()
        skill = cleaned_data.get('skill')
        skill_type = getattr(self, 'skill_type', None)
        
        if skill and skill_type:
            # Check for duplicate
            if UserSkill.objects.filter(
                user=self.instance.user if self.instance.pk else None,
                skill=skill,
                type=skill_type
            ).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('You already have this skill in your profile.')
        
        return cleaned_data


class SkillSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search skills...'})
    )
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All Categories')] + list(SkillCategory.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
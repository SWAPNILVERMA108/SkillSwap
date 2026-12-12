"""
Views for skills app.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Skill, UserSkill, SkillType, SkillCategory, ProficiencyLevel
from .forms import UserSkillForm


@login_required
def skill_list(request):
    """List all available skills with categories."""
    category = request.GET.get('category')
    skills = Skill.objects.all().order_by('category', 'name')
    
    if category:
        skills = skills.filter(category=category)
    
    # Group by category
    skills_by_category = {}
    for skill in skills:
        if skill.category not in skills_by_category:
            skills_by_category[skill.category] = []
        skills_by_category[skill.category].append(skill)
    
    context = {
        'skills_by_category': skills_by_category,
        'categories': SkillCategory.choices,
        'selected_category': category,
    }
    return render(request, 'skills/skill_list.html', context)


@login_required
def my_skills(request):
    """Show user's offered and wanted skills."""
    offered = UserSkill.objects.filter(user=request.user, type=SkillType.OFFER).select_related('skill')
    wanted = UserSkill.objects.filter(user=request.user, type=SkillType.WANT).select_related('skill')
    
    context = {
        'offered_skills': offered,
        'wanted_skills': wanted,
        'skill_types': SkillType.choices,
    }
    return render(request, 'skills/my_skills.html', context)


@login_required
def add_skill(request, skill_type):
    """Add a new offered or wanted skill."""
    if skill_type not in [SkillType.OFFER, SkillType.WANT]:
        messages.error(request, 'Invalid skill type.')
        return redirect('skills:my_skills')
    
    if request.method == 'POST':
        form = UserSkillForm(request.POST, skill_type=skill_type)
        if form.is_valid():
            user_skill = form.save(commit=False)
            user_skill.user = request.user
            user_skill.type = skill_type
            user_skill.save()
            messages.success(request, f'Skill added to your {skill_type.lower()}s!')
            return redirect('skills:my_skills')
    else:
        form = UserSkillForm(skill_type=skill_type)
    
    context = {
        'form': form,
        'skill_type': skill_type,
        'skill_type_display': 'Offer' if skill_type == SkillType.OFFER else 'Want',
    }
    return render(request, 'skills/add_skill.html', context)


@login_required
def remove_skill(request, userskill_id):
    """Remove a skill from user's profile."""
    user_skill = get_object_or_404(UserSkill, id=userskill_id, user=request.user)
    
    if request.method == 'POST':
        skill_name = user_skill.skill.name
        skill_type = user_skill.get_type_display()
        user_skill.delete()
        messages.success(request, f'Removed {skill_name} from your {skill_type.lower()}s.')
        return redirect('skills:my_skills')
    
    return render(request, 'skills/remove_skill.html', {'user_skill': user_skill})


@login_required
def edit_skill(request, userskill_id):
    """Edit proficiency or notes for a user skill."""
    user_skill = get_object_or_404(UserSkill, id=userskill_id, user=request.user)
    
    if request.method == 'POST':
        form = UserSkillForm(request.POST, instance=user_skill, skill_type=user_skill.type)
        if form.is_valid():
            form.save()
            messages.success(request, 'Skill updated successfully!')
            return redirect('skills:my_skills')
    else:
        form = UserSkillForm(instance=user_skill, skill_type=user_skill.type)
    
    context = {
        'form': form,
        'user_skill': user_skill,
    }
    return render(request, 'skills/edit_skill.html', context)
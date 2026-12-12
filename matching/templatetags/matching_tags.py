"""
Template tags for matching app.
"""
from django import template
from skills.models import Skill

register = template.Library()


@register.filter
def get_skill_name(skill_id):
    """Get skill name from ID."""
    try:
        skill = Skill.objects.get(id=skill_id)
        return skill.name
    except Skill.DoesNotExist:
        return f'Skill #{skill_id}'
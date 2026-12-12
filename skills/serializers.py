"""
Serializers for skills app.
"""
from rest_framework import serializers
from .models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'name', 'category', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']


class SkillCategorySerializer(serializers.Serializer):
    category = serializers.CharField()
    label = serializers.CharField()
    skills = SkillSerializer(many=True)


class UserSkillSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
        source='skill',
        write_only=True
    )
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    proficiency_display = serializers.CharField(source='get_proficiency_display', read_only=True)
    
    class Meta:
        model = UserSkill
        fields = [
            'id', 'skill', 'skill_id', 'type', 'type_display',
            'proficiency', 'proficiency_display', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'type', 'created_at', 'updated_at']
    
    def validate(self, attrs):
        # Type is set by the view based on URL
        return attrs


class UserSkillCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating user skills."""
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
        source='skill'
    )
    
    class Meta:
        model = UserSkill
        fields = ['skill_id', 'proficiency', 'notes']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        validated_data['type'] = self.context['skill_type']
        return super().create(validated_data)
"""
Serializers for matching app.
"""
from rest_framework import serializers
from .models import Match, MatchStatus
from accounts.serializers import UserSerializer
from skills.serializers import SkillSerializer


class MatchSerializer(serializers.ModelSerializer):
    user_a = UserSerializer(read_only=True)
    user_b = UserSerializer(read_only=True)
    other_user = serializers.SerializerMethodField()
    is_mutual = serializers.SerializerMethodField()
    overlapping_skills = serializers.SerializerMethodField()
    
    class Meta:
        model = Match
        fields = [
            'id', 'user_a', 'user_b', 'other_user', 'score',
            'status', 'is_mutual', 'overlapping_skills',
            'initiated_by', 'accepted_by', 'accepted_at',
            'created_at', 'updated_at', 'expires_at'
        ]
        read_only_fields = [
            'id', 'user_a', 'user_b', 'score', 'status',
            'initiated_by', 'accepted_by', 'accepted_at',
            'created_at', 'updated_at', 'expires_at'
        ]
    
    def get_other_user(self, obj):
        request = self.context.get('request')
        if request and request.user:
            other = obj.other_user(request.user)
            if other:
                return UserSerializer(other, context={'request': request}).data
        return None
    
    def get_is_mutual(self, obj):
        return obj.is_mutual()
    
    def get_overlapping_skills(self, obj):
        overlaps = obj.get_overlapping_skills()
        result = {}
        for key, skill_ids in overlaps.items():
            if skill_ids:
                from skills.models import Skill
                skills = Skill.objects.filter(id__in=skill_ids)
                result[key] = SkillSerializer(skills, many=True, context={'request': self.context.get('request')}).data
        return result


class MatchSuggestionSerializer(serializers.ModelSerializer):
    """Serializer for match suggestions (lightweight)."""
    other_user = UserSerializer(read_only=True)
    is_mutual = serializers.SerializerMethodField()
    overlapping_skills = serializers.SerializerMethodField()
    
    class Meta:
        model = Match
        fields = [
            'id', 'other_user', 'score', 'status',
            'is_mutual', 'overlapping_skills', 'created_at'
        ]
        read_only_fields = fields
    
    def get_other_user(self, obj):
        request = self.context.get('request')
        if request and request.user:
            other = obj.other_user(request.user)
            if other:
                return UserSerializer(other, context={'request': request}).data
        return None
    
    def get_is_mutual(self, obj):
        return obj.is_mutual()
    
    def get_overlapping_skills(self, obj):
        overlaps = obj.get_overlapping_skills()
        result = {}
        for key, skill_ids in overlaps.items():
            if skill_ids:
                from skills.models import Skill
                skills = Skill.objects.filter(id__in=skill_ids)
                result[key] = SkillSerializer(skills, many=True, context={'request': self.context.get('request')}).data
        return result


class MatchActionSerializer(serializers.Serializer):
    """Serializer for match actions (accept/decline)."""
    pass
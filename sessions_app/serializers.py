"""
Serializers for sessions app.
"""
from rest_framework import serializers
from django.db.models import Q
from .models import SwapSession, SessionStatus, SessionMode
from matching.serializers import MatchSerializer
from matching.models import Match, MatchStatus
from accounts.serializers import UserSerializer
from skills.serializers import SkillSerializer
from skills.models import Skill, UserSkill, SkillType


class SwapSessionSerializer(serializers.ModelSerializer):
    match = MatchSerializer(read_only=True)
    teacher = UserSerializer(read_only=True)
    learner = UserSerializer(read_only=True)
    skill = SkillSerializer(read_only=True)
    is_teacher = serializers.SerializerMethodField()
    can_confirm = serializers.SerializerMethodField()
    can_complete = serializers.SerializerMethodField()
    can_review = serializers.SerializerMethodField()
    end_time = serializers.SerializerMethodField()
    
    class Meta:
        model = SwapSession
        fields = [
            'id', 'match', 'teacher', 'learner', 'skill',
            'scheduled_at', 'duration', 'end_time',
            'mode', 'meeting_link', 'location',
            'status', 'teacher_notes', 'learner_notes',
            'cancelled_by', 'cancelled_at', 'cancellation_reason',
            'is_teacher', 'can_confirm', 'can_complete', 'can_review',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'match', 'teacher', 'learner', 'status',
            'cancelled_by', 'cancelled_at', 'created_at', 'updated_at'
        ]
    
    def get_is_teacher(self, obj):
        request = self.context.get('request')
        if request and request.user:
            return obj.teacher == request.user
        return False
    
    def get_can_confirm(self, obj):
        request = self.context.get('request')
        if request and request.user and obj.status == SessionStatus.PENDING:
            return request.user in [obj.teacher, obj.learner]
        return False
    
    def get_can_complete(self, obj):
        request = self.context.get('request')
        if request and request.user and obj.status == SessionStatus.CONFIRMED:
            return request.user in [obj.teacher, obj.learner]
        return False
    
    def get_can_review(self, obj):
        request = self.context.get('request')
        if request and request.user and obj.status == SessionStatus.COMPLETED:
            from reviews.models import Review
            return not Review.objects.filter(session=obj, reviewer=request.user).exists()
        return False
    
    def get_end_time(self, obj):
        return obj.end_time


class SwapSessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating sessions."""
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
        source='skill',
        write_only=True
    )
    match_id = serializers.PrimaryKeyRelatedField(
        queryset=Match.objects.none(),  # Set in get_fields
        source='match',
        write_only=True
    )
    
    class Meta:
        model = SwapSession
        fields = [
            'match_id', 'skill_id', 'scheduled_at', 'duration',
            'mode', 'meeting_link', 'location', 'teacher_notes'
        ]
    
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')
        if request:
            from matching.models import Match, MatchStatus
            from skills.models import UserSkill, SkillType
            
            # Only allow matches where user is a participant and status is ACCEPTED
            fields['match_id'].queryset = Match.objects.filter(
                Q(user_a=request.user) | Q(user_b=request.user),
                status=MatchStatus.ACCEPTED
            )
            
            # Skills that user can teach in this match
            # This will be validated in the view
        return fields
    
    def validate(self, attrs):
        # Validation for mode-specific fields
        mode = attrs.get('mode')
        meeting_link = attrs.get('meeting_link')
        location = attrs.get('location')
        
        if mode == SessionMode.ONLINE and not meeting_link:
            raise serializers.ValidationError({'meeting_link': 'Meeting link is required for online sessions.'})
        
        if mode == SessionMode.OFFLINE and not location:
            raise serializers.ValidationError({'location': 'Location is required for offline sessions.'})
        
        # Check clash detection (will be done in model clean)
        return attrs
    
    def create(self, validated_data):
        request = self.context.get('request')
        match = validated_data['match']
        skill = validated_data['skill']
        
        # Determine teacher and learner based on who offers the skill
        from skills.models import UserSkill, SkillType
        
        if UserSkill.objects.filter(user=request.user, skill=skill, type=SkillType.OFFER).exists():
            teacher = request.user
            learner = match.other_user(request.user)
        else:
            teacher = match.other_user(request.user)
            learner = request.user
        
        validated_data['teacher'] = teacher
        validated_data['learner'] = learner
        
        return super().create(validated_data)


class SwapSessionRescheduleSerializer(serializers.Serializer):
    """Serializer for rescheduling sessions."""
    scheduled_at = serializers.DateTimeField()
    
    def validate_scheduled_at(self, value):
        from django.utils import timezone
        if value <= timezone.now() + timezone.timedelta(minutes=30):
            raise serializers.ValidationError('Session must be scheduled at least 30 minutes in the future.')
        return value


class SwapSessionCancelSerializer(serializers.Serializer):
    """Serializer for cancelling sessions."""
    reason = serializers.CharField(required=False, allow_blank=True)
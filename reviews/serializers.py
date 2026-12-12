"""
Serializers for reviews app.
"""
from rest_framework import serializers
from django.db.models import Q
from .models import Review
from sessions_app.serializers import SwapSessionSerializer
from sessions_app.models import SwapSession, SessionStatus
from accounts.serializers import UserSerializer


class ReviewSerializer(serializers.ModelSerializer):
    session = SwapSessionSerializer(read_only=True)
    reviewer = UserSerializer(read_only=True)
    reviewee = UserSerializer(read_only=True)
    
    class Meta:
        model = Review
        fields = [
            'id', 'session', 'reviewer', 'reviewee',
            'rating', 'comment', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'session', 'reviewer', 'reviewee', 'created_at', 'updated_at']


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating reviews."""
    session_id = serializers.PrimaryKeyRelatedField(
        queryset=SwapSession.objects.none(),  # Set in get_fields
        source='session',
        write_only=True
    )
    
    class Meta:
        model = Review
        fields = ['session_id', 'rating', 'comment']
    
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get('request')
        if request:
            from sessions_app.models import SwapSession, SessionStatus
            # Only allow completed sessions where user is a participant
            fields['session_id'].queryset = SwapSession.objects.filter(
                Q(teacher=request.user) | Q(learner=request.user),
                status=SessionStatus.COMPLETED
            )
        return fields
    
    def validate(self, attrs):
        session = attrs['session']
        request = self.context.get('request')
        
        # Check if user is participant
        if request.user not in [session.teacher, session.learner]:
            raise serializers.ValidationError('You are not a participant of this session.')
        
        # Determine reviewee
        reviewee = session.learner if request.user == session.teacher else session.teacher
        attrs['reviewee'] = reviewee
        
        # Check if already reviewed
        from .models import Review
        if Review.objects.filter(session=session, reviewer=request.user).exists():
            raise serializers.ValidationError('You have already reviewed this session.')
        
        return attrs
    
    def create(self, validated_data):
        validated_data['reviewer'] = self.context['request'].user
        return super().create(validated_data)


class ReviewUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating reviews."""
    class Meta:
        model = Review
        fields = ['rating', 'comment']
"""
Serializers for accounts app.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import User
from skills.serializers import UserSkillSerializer

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer."""
    full_name = serializers.SerializerMethodField()
    offered_skills_count = serializers.SerializerMethodField()
    wanted_skills_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name',
            'full_name', 'bio', 'college', 'year_of_study',
            'profile_photo', 'timezone', 'is_verified',
            'average_rating', 'created_at',
            'offered_skills_count', 'wanted_skills_count',
        ]
        read_only_fields = ['id', 'email', 'created_at', 'average_rating', 'is_verified']
    
    def get_full_name(self, obj):
        return obj.get_full_name()
    
    def get_offered_skills_count(self, obj):
        return obj.offered_skills.count()
    
    def get_wanted_skills_count(self, obj):
        return obj.wanted_skills.count()


class ProfileSerializer(UserSerializer):
    """Extended profile serializer with skills."""
    offered_skills = UserSkillSerializer(many=True, read_only=True)
    wanted_skills = UserSkillSerializer(many=True, read_only=True)
    reviews_given_count = serializers.SerializerMethodField()
    reviews_received_count = serializers.SerializerMethodField()
    sessions_taught_count = serializers.SerializerMethodField()
    sessions_learned_count = serializers.SerializerMethodField()
    
    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + [
            'offered_skills', 'wanted_skills',
            'reviews_given_count', 'reviews_received_count',
            'sessions_taught_count', 'sessions_learned_count',
        ]
    
    def get_reviews_given_count(self, obj):
        return obj.given_reviews.count()
    
    def get_reviews_received_count(self, obj):
        return obj.received_reviews.count()
    
    def get_sessions_taught_count(self, obj):
        return obj.teaching_sessions.filter(status='COMPLETED').count()
    
    def get_sessions_learned_count(self, obj):
        return obj.learning_sessions.filter(status='COMPLETED').count()


class RegisterSerializer(serializers.ModelSerializer):
    """Registration serializer."""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'email', 'username', 'first_name', 'last_name',
            'password', 'password_confirm', 'college', 'year_of_study',
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        
        if User.objects.filter(email=attrs['email'].lower()).exists():
            raise serializers.ValidationError({'email': 'An account with this email already exists.'})
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating profile."""
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'username', 'bio',
            'college', 'year_of_study', 'profile_photo', 'timezone',
        ]
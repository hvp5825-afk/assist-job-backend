from rest_framework import serializers
from .models import User, Job, Application

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'first_name', 'role']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'role']

    def create(self, validated_data):
        base_username = validated_data['email'].split('@')[0].replace('.', '_').replace('+', '_')
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1
        user = User.objects.create_user(
            username=username,
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            role=validated_data.get('role', 'worker'),
        )
        return user

class JobSerializer(serializers.ModelSerializer):
    recruiter_name = serializers.CharField(source='recruiter.first_name', read_only=True)

    class Meta:
        model = Job
        fields = ['id', 'title', 'company', 'location', 'description', 'requirements', 'salary', 'job_type', 'recruiter', 'recruiter_name', 'created_at']
        read_only_fields = ['recruiter', 'created_at']

class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['id', 'job', 'applicant', 'cover_letter', 'status', 'applied_at']
        read_only_fields = ['applicant', 'applied_at']

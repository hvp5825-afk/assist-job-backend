from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, Job, Application
from .serializers import RegisterSerializer, UserSerializer, JobSerializer, ApplicationSerializer
from google import genai

def get_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {'access': str(refresh.access_token), 'refresh': str(refresh)}

# Auth Views
@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    password = request.data.get('password', '')
    try:
        validate_password(password)
    except ValidationError as e:
        return Response({'error': list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({**UserSerializer(user).data, **get_tokens(user)}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    email = request.data.get('email', '')
    password = request.data.get('password', '')

    if not email or not password:
        return Response({'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user_obj = User.objects.get(email=email)
        user = authenticate(request, username=user_obj.username, password=password)
        if user:
            return Response({**UserSerializer(user).data, **get_tokens(user)})
        return Response({'error': 'Invalid password'}, status=status.HTTP_401_UNAUTHORIZED)
    except User.DoesNotExist:
        return Response({'error': 'No account found with this email'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    try:
        refresh_token = request.data.get('refresh')
        token = RefreshToken(refresh_token)
        token.blacklist()
    except Exception:
        pass
    return Response({'message': 'Logged out successfully'})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    return Response(UserSerializer(request.user).data)

# Job Views
class JobListCreateView(generics.ListCreateAPIView):
    serializer_class = JobSerializer

    def get_queryset(self):
        return Job.objects.all().order_by('-created_at')

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def perform_create(self, serializer):
        serializer.save(recruiter=self.request.user)

class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

# Application Views
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def apply_job(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
        if Application.objects.filter(job=job, applicant=request.user).exists():
            return Response({'error': 'Already applied'}, status=status.HTTP_400_BAD_REQUEST)
        application = Application.objects.create(
            job=job,
            applicant=request.user,
            cover_letter=request.data.get('cover_letter', '')
        )
        return Response(ApplicationSerializer(application).data, status=status.HTTP_201_CREATED)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_applications(request):
    applications = Application.objects.filter(applicant=request.user).select_related('job')
    return Response(ApplicationSerializer(applications, many=True).data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_applicants(request, job_id):
    applications = Application.objects.filter(job_id=job_id).select_related('applicant')
    return Response(ApplicationSerializer(applications, many=True).data)

# Gemini AI Chat View
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ai_chat(request):
    message = request.data.get('message', '')
    user_role = request.data.get('role', 'worker')

    if not message:
        return Response({'error': 'Message is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        if user_role == 'worker':
            system_prompt = "You are an AI Career Assistant helping job seekers with resume building, job search, interview preparation, and career advice. Be helpful, concise, and professional."
        else:
            system_prompt = "You are an AI Recruiter Assistant helping recruiters write job descriptions, screen candidates, and improve hiring processes. Be helpful, concise, and professional."

        response = client.models.generate_content(
            model='gemini-1.5-flash',
            contents=f"{system_prompt}\n\nUser: {message}"
        )
        return Response({'reply': response.text})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

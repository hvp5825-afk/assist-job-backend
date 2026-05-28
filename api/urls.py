from django.urls import path
from . import views

urlpatterns = [
    path('auth/register/', views.register_view),
    path('auth/login/', views.login_view),
    path('auth/logout/', views.logout_view),
    path('auth/me/', views.me_view),
    path('jobs/', views.JobListCreateView.as_view()),
    path('jobs/<int:pk>/', views.JobDetailView.as_view()),
    path('jobs/<int:job_id>/apply/', views.apply_job),
    path('jobs/<int:job_id>/applicants/', views.job_applicants),
    path('applications/my/', views.my_applications),
    path('ai/chat/', views.ai_chat),
]

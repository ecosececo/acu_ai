"""
URL configuration for the chat application.

Defines routes for:
- Web interface
- REST API endpoints
"""

from django.urls import path
from . import views

urlpatterns = [
    # Web interface
    path('', views.chat_interface, name='chat_interface'),

    # API endpoints
    path('api/chat/', views.ChatAPIView.as_view(), name='chat_api'),
    path('api/sessions/', views.ChatSessionListView.as_view(), name='session_list'),
    path('api/sessions/<uuid:session_id>/', views.ChatSessionDetailView.as_view(), name='session_detail'),
    path('api/health/', views.HealthCheckView.as_view(), name='health_check'),
]

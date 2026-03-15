"""
Views for the chat API.

Provides endpoints for:
- Chat interaction (POST /api/chat/)
- Session management (GET /api/sessions/)
- Health monitoring (GET /api/health/)
"""

import logging
from django.utils import timezone
from django.shortcuts import render
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import ChatSession, Message
from .serializers import (
    ChatRequestSerializer,
    ChatResponseSerializer,
    ChatSessionListSerializer,
    HealthCheckSerializer,
)
from .services import ollama_service, prompt_service

logger = logging.getLogger(__name__)


def chat_interface(request):
    """
    Render the main chat interface.

    GET /
    """
    return render(request, 'chat/index.html')


class ChatAPIView(APIView):
    """
    Main chat endpoint for interacting with the ACU AI assistant.

    POST /api/chat/
    {
        "message": "User's question",
        "session_id": "optional-uuid"
    }
    """

    def post(self, request):
        # Validate request data
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "error": "Invalid request",
                    "details": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        user_message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id')

        # Get or create session
        session = self._get_or_create_session(session_id, request)

        # Save user message
        Message.objects.create(
            session=session,
            role='user',
            content=user_message
        )

        # Build conversation context
        history = list(session.messages.values('role', 'content').order_by('created_at'))
        context = prompt_service.format_conversation_context(history[:-1])  # Exclude current

        # Detect context type and get appropriate system prompt
        context_type = prompt_service.detect_context_type(user_message)
        system_prompt = prompt_service.get_system_prompt(context_type)

        logger.info(f"Processing chat request - Session: {session.id}, Context: {context_type}")

        # Generate response from LLM
        result = ollama_service.generate(
            prompt=user_message,
            context=context,
            system_prompt=system_prompt
        )

        # Save assistant response
        assistant_message = Message.objects.create(
            session=session,
            role='assistant',
            content=result['response'],
            model_used=result.get('model', ''),
            response_time_ms=result.get('response_time_ms')
        )

        # Update session title if first exchange
        if session.messages.count() == 2 and not session.title:
            title = user_message[:50]
            if len(user_message) > 50:
                title += '...'
            session.title = title
            session.save(update_fields=['title', 'updated_at'])

        # Build response
        response_data = ChatResponseSerializer({
            'session_id': session.id,
            'response': result['response'],
            'response_time_ms': result['response_time_ms'],
            'model_used': result.get('model', '')
        }).data

        return Response(response_data, status=status.HTTP_200_OK)

    def _get_or_create_session(self, session_id, request):
        """Get existing session or create new one."""
        if session_id:
            try:
                return ChatSession.objects.get(id=session_id, is_active=True)
            except ChatSession.DoesNotExist:
                logger.warning(f"Session not found: {session_id}")

        # Create new session with metadata
        session = ChatSession.objects.create(
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            ip_address=self._get_client_ip(request)
        )
        logger.info(f"Created new session: {session.id}")
        return session

    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


class ChatSessionListView(APIView):
    """
    List recent chat sessions.

    GET /api/sessions/
    """

    def get(self, request):
        sessions = ChatSession.objects.filter(is_active=True)[:20]
        serializer = ChatSessionListSerializer(sessions, many=True)
        return Response(serializer.data)


class ChatSessionDetailView(APIView):
    """
    Get details of a specific chat session.

    GET /api/sessions/<uuid>/
    """

    def get(self, request, session_id):
        try:
            session = ChatSession.objects.get(id=session_id)
            messages = session.messages.all()

            return Response({
                'id': session.id,
                'title': session.title,
                'created_at': session.created_at,
                'messages': [
                    {
                        'role': msg.role,
                        'content': msg.content,
                        'created_at': msg.created_at,
                        'response_time_ms': msg.response_time_ms
                    }
                    for msg in messages
                ]
            })
        except ChatSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class HealthCheckView(APIView):
    """
    Health check endpoint for monitoring.

    GET /api/health/

    Returns status of all services:
    - database: connection status
    - ollama: LLM service availability
    """

    def get(self, request):
        # Check Ollama status
        ollama_status = ollama_service.is_available()

        # Check database (if we got here, it's working)
        db_status = True

        # Determine overall status
        if ollama_status and db_status:
            overall_status = 'healthy'
        elif db_status:
            overall_status = 'degraded'
        else:
            overall_status = 'unhealthy'

        response_data = {
            'status': overall_status,
            'services': {
                'database': 'connected' if db_status else 'disconnected',
                'ollama': 'connected' if ollama_status else 'disconnected'
            },
            'timestamp': timezone.now().isoformat()
        }

        # Return appropriate status code
        if overall_status == 'healthy':
            return Response(response_data, status=status.HTTP_200_OK)
        elif overall_status == 'degraded':
            return Response(response_data, status=status.HTTP_200_OK)
        else:
            return Response(response_data, status=status.HTTP_503_SERVICE_UNAVAILABLE)

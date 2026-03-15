"""
Serializers for the chat API.

Defines request/response formats for the REST API endpoints.
"""

from rest_framework import serializers
from .models import ChatSession, Message, ScrapedContent


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for Message model."""

    class Meta:
        model = Message
        fields = [
            'id',
            'role',
            'content',
            'created_at',
            'model_used',
            'response_time_ms'
        ]
        read_only_fields = [
            'id',
            'created_at',
            'model_used',
            'response_time_ms'
        ]


class ChatSessionSerializer(serializers.ModelSerializer):
    """Serializer for ChatSession model with nested messages."""

    messages = MessageSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()
    last_message_preview = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
            'is_active',
            'message_count',
            'last_message_preview',
            'messages'
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at'
        ]

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_last_message_preview(self, obj):
        last_msg = obj.messages.order_by('-created_at').first()
        if last_msg:
            content = last_msg.content
            return content[:100] + '...' if len(content) > 100 else content
        return None


class ChatSessionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing sessions (without messages)."""

    message_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
            'message_count'
        ]

    def get_message_count(self, obj):
        return obj.messages.count()


class ChatRequestSerializer(serializers.Serializer):
    """Validates incoming chat requests."""

    message = serializers.CharField(
        max_length=4000,
        help_text="User's message to the chatbot"
    )
    session_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text="Existing session ID to continue conversation"
    )

    def validate_message(self, value):
        """Ensure message is not empty or just whitespace."""
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Message cannot be empty")
        return value


class ChatResponseSerializer(serializers.Serializer):
    """Structures chat API responses."""

    session_id = serializers.UUIDField()
    response = serializers.CharField()
    response_time_ms = serializers.IntegerField()
    model_used = serializers.CharField(required=False)


class HealthCheckSerializer(serializers.Serializer):
    """Health check response format."""

    status = serializers.ChoiceField(choices=['healthy', 'degraded', 'unhealthy'])
    services = serializers.DictField()
    timestamp = serializers.DateTimeField()


class ScrapedContentSerializer(serializers.ModelSerializer):
    """Serializer for ScrapedContent model."""

    class Meta:
        model = ScrapedContent
        fields = [
            'id',
            'url',
            'title',
            'content_type',
            'scraped_at',
            'is_active',
            'word_count'
        ]
        read_only_fields = [
            'id',
            'scraped_at',
            'word_count'
        ]

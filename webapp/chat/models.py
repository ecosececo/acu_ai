"""
Database models for ACU AI Chatbot.

Models:
- ChatSession: Represents a conversation session
- Message: Individual messages within a session
- ScrapedContent: Stored content from ACU websites for RAG
"""

from django.db import models
from django.utils import timezone
import uuid


class ChatSession(models.Model):
    """
    Represents a conversation session with a user.
    Each session contains multiple messages and maintains conversation context.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the chat session"
    )
    title = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text="Auto-generated title from first user message"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the session was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When the session was last updated"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this session is active"
    )

    # Metadata
    user_agent = models.CharField(
        max_length=500,
        blank=True,
        default='',
        help_text="Browser user agent of the session creator"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the session creator"
    )

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Chat Session'
        verbose_name_plural = 'Chat Sessions'
        indexes = [
            models.Index(fields=['-updated_at']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        title = self.title or 'Untitled'
        return f"Session {str(self.id)[:8]} - {title}"

    def get_conversation_history(self, limit=10):
        """
        Get recent messages for context building.

        Args:
            limit: Maximum number of messages to retrieve

        Returns:
            List of messages in chronological order
        """
        messages = self.messages.order_by('-created_at')[:limit]
        return list(reversed(messages))

    @property
    def message_count(self):
        """Returns the total number of messages in this session."""
        return self.messages.count()

    @property
    def last_message(self):
        """Returns the most recent message in the session."""
        return self.messages.order_by('-created_at').first()


class Message(models.Model):
    """
    Individual message in a chat session.
    Can be from user, assistant, or system.
    """

    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name='messages',
        help_text="The chat session this message belongs to"
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        help_text="Role of the message sender"
    )
    content = models.TextField(
        help_text="The message content"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the message was created"
    )

    # Metadata for analytics and debugging
    model_used = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="LLM model used for generating response"
    )
    response_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time taken to generate response in milliseconds"
    )
    token_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Estimated token count of the message"
    )

    # For tracking context used in RAG
    context_sources = models.JSONField(
        null=True,
        blank=True,
        help_text="IDs of ScrapedContent used as context"
    )

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
        indexes = [
            models.Index(fields=['session', 'created_at']),
            models.Index(fields=['role']),
        ]

    def __str__(self):
        content_preview = self.content[:50] + '...' if len(self.content) > 50 else self.content
        return f"{self.role}: {content_preview}"

    @property
    def is_user_message(self):
        return self.role == 'user'

    @property
    def is_assistant_message(self):
        return self.role == 'assistant'


class ScrapedContent(models.Model):
    """
    Stores content scraped from ACU websites.
    Used for RAG (Retrieval Augmented Generation) to provide
    accurate information about the university.
    """

    CONTENT_TYPE_CHOICES = [
        ('webpage', 'Web Page'),
        ('pdf', 'PDF Document'),
        ('course', 'Course Information'),
        ('program', 'Academic Program'),
        ('announcement', 'Announcement'),
        ('faq', 'FAQ'),
        ('contact', 'Contact Information'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    url = models.URLField(
        max_length=500,
        unique=True,
        help_text="Source URL of the content"
    )
    title = models.CharField(
        max_length=500,
        help_text="Title of the content"
    )
    content = models.TextField(
        help_text="Main text content extracted from the page"
    )
    content_type = models.CharField(
        max_length=20,
        choices=CONTENT_TYPE_CHOICES,
        default='webpage',
        help_text="Type of content"
    )

    # Metadata
    scraped_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the content was scraped"
    )
    last_updated = models.DateTimeField(
        auto_now=True,
        help_text="When the content was last updated"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this content should be used"
    )

    # Additional metadata
    language = models.CharField(
        max_length=10,
        default='tr',
        help_text="Content language (tr/en)"
    )
    word_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Word count of the content"
    )

    # For future embedding/vector search
    embedding = models.JSONField(
        null=True,
        blank=True,
        help_text="Vector embedding for semantic search"
    )

    class Meta:
        verbose_name = 'Scraped Content'
        verbose_name_plural = 'Scraped Content'
        ordering = ['-scraped_at']
        indexes = [
            models.Index(fields=['content_type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['-scraped_at']),
        ]

    def __str__(self):
        return f"{self.title} ({self.content_type})"

    def save(self, *args, **kwargs):
        # Auto-calculate word count
        if self.content:
            self.word_count = len(self.content.split())
        super().save(*args, **kwargs)

    @property
    def content_preview(self):
        """Returns first 200 characters of content."""
        return self.content[:200] + '...' if len(self.content) > 200 else self.content

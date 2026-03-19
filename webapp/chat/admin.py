"""
Django Admin configuration for the chat application.

Provides admin interfaces for:
- ChatSession management
- Message viewing
- ScrapedContent management
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import ChatSession, Message, ScrapedContent


class MessageInline(admin.TabularInline):
    """Inline display of messages within a session."""

    model = Message
    extra = 0
    readonly_fields = ['id', 'role', 'content_preview', 'created_at', 'response_time_ms', 'model_used']
    fields = ['role', 'content_preview', 'created_at', 'response_time_ms', 'model_used']
    ordering = ['created_at']
    can_delete = False
    max_num = 0  # Prevent adding new messages from admin

    def content_preview(self, obj):
        """Show truncated content."""
        content = obj.content
        if len(content) > 100:
            return content[:100] + '...'
        return content
    content_preview.short_description = 'Content'


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    """Admin interface for ChatSession model."""

    list_display = [
        'short_id',
        'title',
        'message_count',
        'created_at',
        'updated_at',
        'is_active',
        'ip_address'
    ]
    list_filter = ['is_active', 'created_at']
    search_fields = ['id', 'title', 'ip_address']
    readonly_fields = ['id', 'created_at', 'updated_at', 'user_agent']
    ordering = ['-updated_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Session Info', {
            'fields': ('id', 'title', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
        ('Metadata', {
            'fields': ('user_agent', 'ip_address'),
            'classes': ('collapse',)
        }),
    )

    inlines = [MessageInline]

    def short_id(self, obj):
        """Display shortened UUID."""
        return str(obj.id)[:8]
    short_id.short_description = 'ID'

    def message_count(self, obj):
        """Display message count with link."""
        count = obj.messages.count()
        return format_html(
            '<span style="font-weight: bold;">{}</span>',
            count
        )
    message_count.short_description = 'Messages'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Admin interface for Message model."""

    list_display = [
        'short_id',
        'role_badge',
        'content_preview',
        'session_link',
        'created_at',
        'response_time_display'
    ]
    list_filter = ['role', 'created_at', 'model_used']
    search_fields = ['content', 'session__id']
    readonly_fields = ['id', 'created_at', 'session']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Message', {
            'fields': ('id', 'session', 'role', 'content')
        }),
        ('Metadata', {
            'fields': ('created_at', 'model_used', 'response_time_ms', 'token_count')
        }),
        ('Context', {
            'fields': ('context_sources',),
            'classes': ('collapse',)
        }),
    )

    def short_id(self, obj):
        return str(obj.id)[:8]
    short_id.short_description = 'ID'

    def role_badge(self, obj):
        """Display role with colored badge."""
        colors = {
            'user': '#3b82f6',
            'assistant': '#8b5cf6',
            'system': '#6b7280'
        }
        color = colors.get(obj.role, '#6b7280')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 4px; font-size: 11px; font-weight: bold;">{}</span>',
            color,
            obj.role.upper()
        )
    role_badge.short_description = 'Role'

    def content_preview(self, obj):
        content = obj.content
        if len(content) > 75:
            return content[:75] + '...'
        return content
    content_preview.short_description = 'Content'

    def session_link(self, obj):
        """Link to parent session."""
        return format_html(
            '<a href="/admin/chat/chatsession/{}/change/">{}</a>',
            obj.session.id,
            str(obj.session.id)[:8]
        )
    session_link.short_description = 'Session'

    def response_time_display(self, obj):
        """Display response time nicely."""
        if obj.response_time_ms:
            seconds = obj.response_time_ms / 1000
            if seconds >= 1:
                return f"{seconds:.2f}s"
            return f"{obj.response_time_ms}ms"
        return '-'
    response_time_display.short_description = 'Response Time'


@admin.register(ScrapedContent)
class ScrapedContentAdmin(admin.ModelAdmin):
    """Admin interface for ScrapedContent model."""

    list_display = [
        'title',
        'content_type_badge',
        'url_link',
        'word_count',
        'language',
        'scraped_at',
        'is_active'
    ]
    list_filter = ['content_type', 'is_active', 'language', 'scraped_at']
    search_fields = ['title', 'url', 'content']
    readonly_fields = ['id', 'scraped_at', 'last_updated', 'word_count']
    ordering = ['-scraped_at']
    date_hierarchy = 'scraped_at'

    fieldsets = (
        ('Content', {
            'fields': ('title', 'url', 'content_type', 'content')
        }),
        ('Status', {
            'fields': ('is_active', 'language')
        }),
        ('Metadata', {
            'fields': ('id', 'scraped_at', 'last_updated', 'word_count'),
            'classes': ('collapse',)
        }),
        ('Embedding', {
            'fields': ('embedding',),
            'classes': ('collapse',)
        }),
    )

    def content_type_badge(self, obj):
        """Display content type with colored badge."""
        colors = {
            'webpage': '#3b82f6',
            'pdf': '#ef4444',
            'course': '#22c55e',
            'program': '#8b5cf6',
            'announcement': '#f59e0b',
            'faq': '#06b6d4',
            'contact': '#ec4899',
            'other': '#6b7280'
        }
        color = colors.get(obj.content_type, '#6b7280')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 4px; font-size: 11px;">{}</span>',
            color,
            obj.get_content_type_display()
        )
    content_type_badge.short_description = 'Type'

    def url_link(self, obj):
        """Display clickable URL."""
        short_url = obj.url[:50] + '...' if len(obj.url) > 50 else obj.url
        return format_html(
            '<a href="{}" target="_blank" title="{}">{}</a>',
            obj.url,
            obj.url,
            short_url
        )
    url_link.short_description = 'URL'

    actions = ['mark_active', 'mark_inactive']

    @admin.action(description='Mark selected content as active')
    def mark_active(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} content item(s) marked as active.')

    @admin.action(description='Mark selected content as inactive')
    def mark_inactive(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} content item(s) marked as inactive.')


# Customize admin site header
admin.site.site_header = 'ACU AI Chatbot Admin'
admin.site.site_title = 'ACU AI Admin'
admin.site.index_title = 'Dashboard'

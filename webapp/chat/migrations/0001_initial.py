# Generated migration for chat models

from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ChatSession',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, help_text='Unique identifier for the chat session', primary_key=True, serialize=False)),
                ('title', models.CharField(blank=True, default='', help_text='Auto-generated title from first user message', max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When the session was created')),
                ('updated_at', models.DateTimeField(auto_now=True, help_text='When the session was last updated')),
                ('is_active', models.BooleanField(default=True, help_text='Whether this session is active')),
                ('user_agent', models.CharField(blank=True, default='', help_text='Browser user agent of the session creator', max_length=500)),
                ('ip_address', models.GenericIPAddressField(blank=True, help_text='IP address of the session creator', null=True)),
            ],
            options={
                'verbose_name': 'Chat Session',
                'verbose_name_plural': 'Chat Sessions',
                'ordering': ['-updated_at'],
            },
        ),
        migrations.CreateModel(
            name='ScrapedContent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('url', models.URLField(help_text='Source URL of the content', max_length=500, unique=True)),
                ('title', models.CharField(help_text='Title of the content', max_length=500)),
                ('content', models.TextField(help_text='Main text content extracted from the page')),
                ('content_type', models.CharField(choices=[('webpage', 'Web Page'), ('pdf', 'PDF Document'), ('course', 'Course Information'), ('program', 'Academic Program'), ('announcement', 'Announcement'), ('faq', 'FAQ'), ('contact', 'Contact Information'), ('other', 'Other')], default='webpage', help_text='Type of content', max_length=20)),
                ('scraped_at', models.DateTimeField(auto_now_add=True, help_text='When the content was scraped')),
                ('last_updated', models.DateTimeField(auto_now=True, help_text='When the content was last updated')),
                ('is_active', models.BooleanField(default=True, help_text='Whether this content should be used')),
                ('language', models.CharField(default='tr', help_text='Content language (tr/en)', max_length=10)),
                ('word_count', models.IntegerField(blank=True, help_text='Word count of the content', null=True)),
                ('embedding', models.JSONField(blank=True, help_text='Vector embedding for semantic search', null=True)),
            ],
            options={
                'verbose_name': 'Scraped Content',
                'verbose_name_plural': 'Scraped Content',
                'ordering': ['-scraped_at'],
            },
        ),
        migrations.CreateModel(
            name='Message',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('role', models.CharField(choices=[('user', 'User'), ('assistant', 'Assistant'), ('system', 'System')], help_text='Role of the message sender', max_length=10)),
                ('content', models.TextField(help_text='The message content')),
                ('created_at', models.DateTimeField(auto_now_add=True, help_text='When the message was created')),
                ('model_used', models.CharField(blank=True, default='', help_text='LLM model used for generating response', max_length=100)),
                ('response_time_ms', models.IntegerField(blank=True, help_text='Time taken to generate response in milliseconds', null=True)),
                ('token_count', models.IntegerField(blank=True, help_text='Estimated token count of the message', null=True)),
                ('context_sources', models.JSONField(blank=True, help_text='IDs of ScrapedContent used as context', null=True)),
                ('session', models.ForeignKey(help_text='The chat session this message belongs to', on_delete=models.deletion.CASCADE, related_name='messages', to='chat.chatsession')),
            ],
            options={
                'verbose_name': 'Message',
                'verbose_name_plural': 'Messages',
                'ordering': ['created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='chatsession',
            index=models.Index(fields=['-updated_at'], name='chat_chatse_updated_61a3e6_idx'),
        ),
        migrations.AddIndex(
            model_name='chatsession',
            index=models.Index(fields=['is_active'], name='chat_chatse_is_acti_c5d04e_idx'),
        ),
        migrations.AddIndex(
            model_name='scrapedcontent',
            index=models.Index(fields=['content_type'], name='chat_scrape_content_f6ecd5_idx'),
        ),
        migrations.AddIndex(
            model_name='scrapedcontent',
            index=models.Index(fields=['is_active'], name='chat_scrape_is_acti_ee9ea9_idx'),
        ),
        migrations.AddIndex(
            model_name='scrapedcontent',
            index=models.Index(fields=['-scraped_at'], name='chat_scrape_scraped_d2e661_idx'),
        ),
        migrations.AddIndex(
            model_name='message',
            index=models.Index(fields=['session', 'created_at'], name='chat_messag_session_7c6db0_idx'),
        ),
        migrations.AddIndex(
            model_name='message',
            index=models.Index(fields=['role'], name='chat_messag_role_929d2c_idx'),
        ),
    ]

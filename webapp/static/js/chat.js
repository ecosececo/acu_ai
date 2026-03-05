/**
 * ACU AI Chatbot - Frontend JavaScript
 * Handles chat functionality, API communication, and UI interactions
 */

class ACUChatbot {
    constructor() {
        // DOM Elements
        this.form = document.getElementById('chatForm');
        this.input = document.getElementById('userInput');
        this.messages = document.getElementById('messages');
        this.messagesContainer = document.getElementById('messagesContainer');
        this.sendBtn = document.getElementById('sendBtn');
        this.charCount = document.getElementById('charCount');
        this.statusIndicator = document.getElementById('statusIndicator');
        this.newChatBtn = document.getElementById('newChatBtn');
        this.historyList = document.getElementById('historyList');
        this.loadingTemplate = document.getElementById('loadingTemplate');

        // State
        this.sessionId = null;
        this.isLoading = false;

        // Initialize
        this.init();
    }

    init() {
        this.bindEvents();
        this.checkHealth();
        this.loadChatHistory();
        this.autoResizeTextarea();
    }

    bindEvents() {
        // Form submission
        this.form.addEventListener('submit', (e) => this.handleSubmit(e));

        // Input events
        this.input.addEventListener('input', () => this.handleInput());
        this.input.addEventListener('keydown', (e) => this.handleKeydown(e));

        // New chat button
        this.newChatBtn.addEventListener('click', () => this.startNewChat());

        // Suggestion clicks
        this.messages.addEventListener('click', (e) => {
            if (e.target.closest('.suggestions li')) {
                const text = e.target.textContent;
                this.input.value = text;
                this.handleInput();
                this.input.focus();
            }
        });
    }

    async handleSubmit(e) {
        e.preventDefault();

        const message = this.input.value.trim();
        if (!message || this.isLoading) return;

        // Add user message to UI
        this.addMessage(message, 'user');

        // Clear input
        this.input.value = '';
        this.handleInput();

        // Show loading
        this.setLoading(true);
        const loadingEl = this.showLoading();

        try {
            const response = await this.sendMessage(message);

            // Remove loading indicator
            loadingEl.remove();

            // Add assistant response
            this.addMessage(response.response, 'assistant', response.response_time_ms);

            // Update session ID
            this.sessionId = response.session_id;

            // Update chat history
            this.loadChatHistory();

        } catch (error) {
            console.error('Chat error:', error);
            loadingEl.remove();
            this.addMessage(
                'Üzgünüm, bir hata oluştu. Lütfen tekrar deneyin.',
                'assistant',
                null,
                true
            );
        } finally {
            this.setLoading(false);
        }
    }

    async sendMessage(message) {
        const csrfToken = this.getCookie('csrftoken');

        const response = await fetch('/api/chat/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({
                message: message,
                session_id: this.sessionId
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    }

    addMessage(content, role, responseTime = null, isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}${isError ? ' error' : ''}`;

        const avatar = role === 'user' ? '👤' : '🤖';

        let responseTimeHtml = '';
        if (responseTime) {
            const seconds = (responseTime / 1000).toFixed(2);
            responseTimeHtml = `<div class="response-time">Response time: ${seconds}s</div>`;
        }

        messageDiv.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-text">${this.escapeHtml(content)}</div>
                ${responseTimeHtml}
            </div>
        `;

        this.messages.appendChild(messageDiv);
        this.scrollToBottom();
    }

    showLoading() {
        const loadingEl = this.loadingTemplate.content.cloneNode(true).children[0];
        this.messages.appendChild(loadingEl);
        this.scrollToBottom();
        return loadingEl;
    }

    setLoading(loading) {
        this.isLoading = loading;
        this.sendBtn.disabled = loading;
        this.input.disabled = loading;
    }

    handleInput() {
        // Update character count
        const length = this.input.value.length;
        this.charCount.textContent = length;

        // Auto-resize textarea
        this.autoResizeTextarea();
    }

    handleKeydown(e) {
        // Submit on Enter (without Shift)
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            this.form.dispatchEvent(new Event('submit'));
        }
    }

    autoResizeTextarea() {
        this.input.style.height = 'auto';
        this.input.style.height = Math.min(this.input.scrollHeight, 200) + 'px';
    }

    scrollToBottom() {
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }

    startNewChat() {
        this.sessionId = null;
        this.messages.innerHTML = '';

        // Add welcome message
        this.addMessage(
            'Merhaba! Ben ACU AI Assistant. Size nasıl yardımcı olabilirim?',
            'assistant'
        );

        this.input.focus();
    }

    async checkHealth() {
        try {
            const response = await fetch('/api/health/');
            const data = await response.json();

            const statusDot = this.statusIndicator.querySelector('.status-dot');
            const statusText = this.statusIndicator.querySelector('.status-text');

            if (data.status === 'healthy') {
                statusDot.className = 'status-dot online';
                statusText.textContent = 'Connected';
            } else {
                statusDot.className = 'status-dot offline';
                statusText.textContent = 'LLM Offline';
            }
        } catch (error) {
            console.error('Health check failed:', error);
            const statusDot = this.statusIndicator.querySelector('.status-dot');
            const statusText = this.statusIndicator.querySelector('.status-text');
            statusDot.className = 'status-dot offline';
            statusText.textContent = 'Disconnected';
        }
    }

    async loadChatHistory() {
        try {
            const response = await fetch('/api/sessions/');
            if (!response.ok) return;

            const sessions = await response.json();

            this.historyList.innerHTML = '';

            sessions.forEach(session => {
                const item = document.createElement('div');
                item.className = 'history-item';
                if (session.id === this.sessionId) {
                    item.className += ' active';
                }
                item.textContent = session.title || 'New Chat';
                item.dataset.sessionId = session.id;

                item.addEventListener('click', () => this.loadSession(session.id));

                this.historyList.appendChild(item);
            });
        } catch (error) {
            console.error('Failed to load chat history:', error);
        }
    }

    async loadSession(sessionId) {
        // This would load a previous session
        // For now, just update the session ID
        this.sessionId = sessionId;
        this.loadChatHistory();
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML.replace(/\n/g, '<br>');
    }

    getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.chatbot = new ACUChatbot();
});

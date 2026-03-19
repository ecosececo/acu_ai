# ACU AI Chatbot

An AI-powered chatbot web application for Acibadem University, built with Django, PostgreSQL, and Ollama LLM. The chatbot can answer questions about the university using locally-run open-source language models.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Network                        │
├─────────────────┬─────────────────┬────────────────────┤
│    webapp       │      db         │       llm          │
│   (Django)      │  (PostgreSQL)   │    (Ollama)        │
│   Port 8000     │   Port 5432     │   Port 11434       │
└─────────────────┴─────────────────┴────────────────────┘
```

## Features

- Modern dark-themed chat interface
- Real-time AI responses using local LLM
- Chat session history and management
- Context-aware responses for different topics
- Health monitoring endpoint
- Django admin panel for data management
- Turkish and English language support

## Tech Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Backend | Django | 5.x |
| API | Django REST Framework | 3.14+ |
| Database | PostgreSQL | 15 |
| LLM | Ollama + Mistral | 7B |
| Containerization | Docker Compose | 3.9 |

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- At least 8GB RAM (for LLM)
- ~5GB disk space for the Mistral model

### Running the Application

1. Clone the repository:
```bash
git clone <repository-url>
cd acu_ai
```

2. Copy environment file:
```bash
cp .env.example .env
```

3. Start all services:
```bash
docker-compose up --build
```

4. Pull the LLM model (first time only):
```bash
docker exec -it acu_ollama ollama pull mistral:7b
```

5. Create admin superuser (optional):
```bash
docker exec -it acu_webapp python manage.py createsuperuser
```

6. Access the application:
- Chat Interface: http://localhost:8000
- Admin Panel: http://localhost:8000/admin
- API Health Check: http://localhost:8000/api/health/

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat/` | Send a message and get AI response |
| GET | `/api/sessions/` | List chat sessions |
| GET | `/api/sessions/<id>/` | Get session details |
| GET | `/api/health/` | Health check status |

### Example API Request

```bash
curl -X POST http://localhost:8000/api/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "Acibadem Universitesi hangi bolumlere sahip?"}'
```

## Project Structure

```
acu_ai/
├── docker-compose.yml          # Container orchestration
├── .env.example                # Environment template
├── README.md                   # This file
├── webapp/
│   ├── Dockerfile              # Web app container
│   ├── requirements.txt        # Python dependencies
│   ├── manage.py               # Django CLI
│   ├── config/                 # Django project settings
│   │   ├── settings.py         # Main configuration
│   │   ├── urls.py             # URL routing
│   │   └── wsgi.py             # WSGI config
│   ├── chat/                   # Main chat application
│   │   ├── models.py           # Database models
│   │   ├── views.py            # API views
│   │   ├── serializers.py      # DRF serializers
│   │   ├── urls.py             # App routes
│   │   ├── admin.py            # Admin configuration
│   │   └── services/           # Business logic
│   │       ├── llm_service.py  # Ollama integration
│   │       └── prompt_service.py # Prompt engineering
│   ├── templates/              # HTML templates
│   │   └── chat/
│   │       └── index.html      # Chat interface
│   └── static/                 # Static files
│       ├── css/chat.css        # Styling
│       └── js/chat.js          # Frontend logic
└── docs/
    └── report.pdf              # Technical report
```

## Database Models

- **ChatSession**: Conversation tracking with metadata
- **Message**: Individual messages (user/assistant/system)
- **ScrapedContent**: University data for RAG (future feature)

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DEBUG | Django debug mode | True |
| SECRET_KEY | Django secret key | (dev key) |
| POSTGRES_DB | Database name | acu_chatbot |
| POSTGRES_USER | Database user | acu_user |
| POSTGRES_PASSWORD | Database password | acu_secret_123 |
| OLLAMA_MODEL | LLM model to use | mistral:7b |
| OLLAMA_TIMEOUT | Request timeout (sec) | 120 |

## Development

### Running without Docker

1. Create virtual environment:
```bash
cd webapp
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

2. Run migrations:
```bash
python manage.py migrate
```

3. Start development server:
```bash
python manage.py runserver
```

Note: You'll need PostgreSQL and Ollama running separately.

## Team

| Member | Role |
|--------|------|
| ecosececo | Docker setup, Frontend |
| ardahzr | Backend, LLM integration |
| OmerV7 | Admin, Documentation |

## Course

**CSE 322 - Cloud Computing**
Acibadem University
Spring 2026

## License

This project is for educational purposes as part of CSE 322 coursework.

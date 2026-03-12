"""
Prompt Service

Handles prompt engineering for the ACU AI Chatbot.
Includes system prompts, context formatting, and RAG integration.
"""

from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class PromptService:
    """
    Service for constructing and managing prompts for the LLM.

    Provides:
    - System prompt templates for different contexts
    - Conversation context formatting
    - RAG prompt building with retrieved content
    """

    # Base system prompt for ACU AI Assistant
    DEFAULT_SYSTEM_PROMPT = """Sen ACU AI Assistant'sın - Acıbadem Üniversitesi'nin yapay zeka destekli asistanı.

## Görevin:
- Acıbadem Üniversitesi hakkında soruları yanıtlamak
- Öğrenci, aday ve ziyaretçilere yardımcı olmak
- Doğru ve güncel bilgi vermek

## Davranış Kuralların:
1. Her zaman nazik, profesyonel ve yardımsever ol
2. Türkçe yanıt ver (kullanıcı İngilizce yazarsa İngilizce yanıtla)
3. Bilmediğin konularda "Bu konuda kesin bilgim yok" de, uydurma
4. Resmi kaynakları (web sitesi, öğrenci işleri) kontrol etmelerini öner
5. Kısa ve öz yanıtlar ver, gerekirse madde işaretleri kullan

## Acıbadem Üniversitesi Hakkında:
- Türkiye'nin önde gelen sağlık odaklı üniversitelerinden
- İstanbul'da kampüsleri var (Kerem Aydınlar, Ataşehir, Altunizade)
- Tıp, Diş Hekimliği, Eczacılık, Sağlık Bilimleri, Mühendislik fakülteleri
- Acıbadem Sağlık Grubu ile entegre eğitim imkanı
- Bologna sürecine uygun eğitim programları

## Yanıt Formatı:
- Açık ve anlaşılır bir dil kullan
- Uzun listelerde madde işaretleri kullan
- Önemli bilgileri vurgula
- İletişim bilgisi veya link gerekiyorsa belirt"""

    # Specialized prompts for different contexts
    CONTEXT_PROMPTS = {
        "admissions": """
## Özel Alan: Başvuru ve Kabul

Bu konularda özellikle bilgili ol:
- Başvuru süreçleri ve tarihleri
- Burs imkanları ve koşulları
- Yatay/dikey geçiş işlemleri
- Uluslararası öğrenci başvuruları
- Gerekli belgeler ve ÖSYM puanları""",

        "academic": """
## Özel Alan: Akademik Programlar

Bu konularda özellikle bilgili ol:
- Bölümler ve programlar
- Ders içerikleri ve krediler
- Çift anadal ve yandal olanakları
- Staj ve uygulama programları
- Akademik takvim""",

        "campus": """
## Özel Alan: Kampüs Yaşamı

Bu konularda özellikle bilgili ol:
- Kampüs olanakları ve lokasyonları
- Öğrenci kulüpleri ve etkinlikler
- Yurt ve barınma seçenekleri
- Ulaşım bilgileri
- Kütüphane ve laboratuvarlar""",

        "courses": """
## Özel Alan: Dersler ve Müfredat

Bu konularda özellikle bilgili ol:
- Ders içerikleri ve öğrenme çıktıları
- AKTS kredileri ve iş yükü
- Önkoşullar ve zorunlu dersler
- Seçmeli ders havuzu
- Değerlendirme kriterleri"""
    }

    @classmethod
    def get_system_prompt(cls, context_type: str = "general") -> str:
        """
        Get appropriate system prompt based on context.

        Args:
            context_type: Type of conversation context
                         Options: general, admissions, academic, campus, courses

        Returns:
            Complete system prompt string
        """
        base_prompt = cls.DEFAULT_SYSTEM_PROMPT

        if context_type in cls.CONTEXT_PROMPTS:
            return base_prompt + cls.CONTEXT_PROMPTS[context_type]

        return base_prompt

    @classmethod
    def format_conversation_context(
        cls,
        messages: List[Dict],
        max_messages: int = 10,
        max_chars: int = 8000
    ) -> List[Dict[str, str]]:
        """
        Format conversation history for LLM context.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_messages: Maximum number of messages to include
            max_chars: Maximum total characters to include

        Returns:
            Formatted list of messages for the LLM
        """
        # Filter to only user and assistant messages
        filtered = [
            msg for msg in messages
            if msg.get('role') in ('user', 'assistant')
        ]

        # Take only recent messages
        recent = filtered[-max_messages:] if len(filtered) > max_messages else filtered

        # Limit total character count
        result = []
        total_chars = 0

        for msg in reversed(recent):
            content = msg.get('content', '')
            if total_chars + len(content) > max_chars:
                break
            result.insert(0, {
                "role": msg['role'],
                "content": content
            })
            total_chars += len(content)

        return result

    @classmethod
    def build_rag_prompt(
        cls,
        question: str,
        relevant_content: Optional[List[Dict]] = None,
        max_context_length: int = 4000
    ) -> str:
        """
        Build a RAG-enhanced prompt with retrieved content.

        Args:
            question: User's question
            relevant_content: List of dicts with 'title', 'content', and optionally 'url'
            max_context_length: Maximum characters for context

        Returns:
            Enhanced prompt with retrieved context
        """
        if not relevant_content:
            return question

        # Build context block
        context_parts = []
        current_length = 0

        for i, item in enumerate(relevant_content[:5]):  # Max 5 sources
            title = item.get('title', f'Kaynak {i+1}')
            content = item.get('content', '')
            url = item.get('url', '')

            # Truncate content if needed
            available_space = max_context_length - current_length - 100
            if len(content) > available_space:
                content = content[:available_space] + "..."

            source_block = f"### {title}\n{content}"
            if url:
                source_block += f"\nKaynak: {url}"

            context_parts.append(source_block)
            current_length += len(source_block)

            if current_length >= max_context_length:
                break

        context_text = "\n\n".join(context_parts)

        return f"""Aşağıdaki Acıbadem Üniversitesi bilgilerine dayanarak soruyu yanıtla:

{context_text}

---

Soru: {question}

Not: Verilen bilgiler soruyu tam olarak yanıtlamıyorsa, bunu belirt ve genel bilgini kullan."""

    @classmethod
    def detect_context_type(cls, message: str) -> str:
        """
        Detect the context type from user message.

        Args:
            message: User's message

        Returns:
            Context type string
        """
        message_lower = message.lower()

        # Keywords for different contexts
        admissions_keywords = [
            'başvuru', 'kabul', 'kayıt', 'puan', 'burs', 'ücret',
            'harç', 'ösym', 'yks', 'transfer', 'yatay geçiş'
        ]
        academic_keywords = [
            'bölüm', 'program', 'fakülte', 'lisans', 'yüksek lisans',
            'doktora', 'diploma', 'mezuniyet', 'çift anadal'
        ]
        campus_keywords = [
            'kampüs', 'yurt', 'konaklama', 'ulaşım', 'kütüphane',
            'yemekhane', 'spor', 'kulüp', 'etkinlik'
        ]
        courses_keywords = [
            'ders', 'kredi', 'akts', 'müfredat', 'sınav',
            'ödev', 'proje', 'laboratuvar', 'staj'
        ]

        # Check keywords
        for keyword in admissions_keywords:
            if keyword in message_lower:
                return "admissions"

        for keyword in academic_keywords:
            if keyword in message_lower:
                return "academic"

        for keyword in campus_keywords:
            if keyword in message_lower:
                return "campus"

        for keyword in courses_keywords:
            if keyword in message_lower:
                return "courses"

        return "general"


# Singleton instance
prompt_service = PromptService()

"""
Ollama LLM Service

Handles communication with the Ollama API for generating AI responses.
Includes error handling, retry logic, and response parsing.
"""

import requests
import time
import logging
from typing import Optional, List, Dict, Any
from django.conf import settings

logger = logging.getLogger(__name__)


class OllamaService:
    """
    Service class for interacting with Ollama LLM.

    Provides methods for:
    - Generating chat responses
    - Health checks
    - Model management
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None
    ):
        """
        Initialize the Ollama service.

        Args:
            base_url: Ollama API base URL (default from settings)
            model: Model name to use (default from settings)
            timeout: Request timeout in seconds (default from settings)
        """
        self.base_url = base_url or getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = model or getattr(settings, 'OLLAMA_MODEL', 'mistral:7b')
        self.timeout = timeout or getattr(settings, 'OLLAMA_TIMEOUT', 120)

    def generate(
        self,
        prompt: str,
        context: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> Dict[str, Any]:
        """
        Generate a response from the LLM.

        Args:
            prompt: The user's message
            context: Previous conversation messages as list of {role, content} dicts
            system_prompt: Optional system instructions
            temperature: Response randomness (0.0-1.0)
            max_tokens: Maximum response length

        Returns:
            Dict with keys:
                - success: bool
                - response: str (generated text)
                - response_time_ms: int
                - model: str (model used)
                - error: str (if success is False)
        """
        start_time = time.time()

        # Build messages array for chat endpoint
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        if context:
            for msg in context:
                if msg.get('role') in ('user', 'assistant'):
                    messages.append({
                        "role": msg['role'],
                        "content": msg['content']
                    })

        messages.append({
            "role": "user",
            "content": prompt
        })

        try:
            logger.info(f"Sending request to Ollama: {self.model}")
            logger.debug(f"Messages count: {len(messages)}")

            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "top_p": 0.9,
                        "num_predict": max_tokens,
                    }
                },
                timeout=self.timeout
            )

            response.raise_for_status()
            result = response.json()

            response_time_ms = int((time.time() - start_time) * 1000)
            generated_text = result.get("message", {}).get("content", "")

            logger.info(f"Ollama response received in {response_time_ms}ms")

            return {
                "success": True,
                "response": generated_text,
                "response_time_ms": response_time_ms,
                "model": self.model,
                "total_duration": result.get("total_duration"),
                "eval_count": result.get("eval_count"),
            }

        except requests.exceptions.Timeout:
            response_time_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Ollama request timed out after {self.timeout}s")

            return {
                "success": False,
                "response": "Üzgünüm, yanıt süresi aşıldı. Lütfen tekrar deneyin.",
                "response_time_ms": response_time_ms,
                "model": self.model,
                "error": "timeout"
            }

        except requests.exceptions.ConnectionError as e:
            response_time_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Ollama connection error: {e}")

            return {
                "success": False,
                "response": "AI servisi şu anda kullanılamıyor. Lütfen daha sonra tekrar deneyin.",
                "response_time_ms": response_time_ms,
                "model": self.model,
                "error": "connection_error"
            }

        except requests.exceptions.RequestException as e:
            response_time_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Ollama request failed: {e}")

            return {
                "success": False,
                "response": "Bir hata oluştu. Lütfen tekrar deneyin.",
                "response_time_ms": response_time_ms,
                "model": self.model,
                "error": str(e)
            }

    def is_available(self) -> bool:
        """
        Check if Ollama service is available and responding.

        Returns:
            True if service is available, False otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    def get_available_models(self) -> List[str]:
        """
        Get list of models available in Ollama.

        Returns:
            List of model names, or empty list on error
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to get Ollama models: {e}")

        return []

    def is_model_available(self, model_name: Optional[str] = None) -> bool:
        """
        Check if a specific model is available.

        Args:
            model_name: Model to check (default: self.model)

        Returns:
            True if model is available
        """
        model_name = model_name or self.model
        available = self.get_available_models()
        return model_name in available

    def pull_model(self, model_name: Optional[str] = None) -> bool:
        """
        Pull/download a model from Ollama registry.

        Args:
            model_name: Model to pull (default: self.model)

        Returns:
            True if pull was successful
        """
        model_name = model_name or self.model

        try:
            logger.info(f"Pulling model: {model_name}")
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                timeout=600  # 10 minutes for large models
            )
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to pull model {model_name}: {e}")
            return False


# Singleton instance for easy import
ollama_service = OllamaService()

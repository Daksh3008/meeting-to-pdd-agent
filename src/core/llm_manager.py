# src/core/llm_manager.py
"""
LLM Manager with automatic fallback support.

Provides unified interface for multiple LLM providers with automatic fallback
when primary providers fail or hit rate limits.

Supported Providers:
- Groq (Primary) - Free tier with 10k requests/day
- Google Gemini (Fallback)
"""

import json
from typing import Any, Dict, List, Optional

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .exceptions import LLMError, LLMFallbackExhaustedError, LLMRateLimitError
from .logger import get_logger

logger = get_logger(__name__)


class LLMProvider:
    """Base class for LLM providers."""

    def __init__(self, name: str):
        self.name = name
        self.is_available = True

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate text response."""
        raise NotImplementedError

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate JSON response."""
        raise NotImplementedError


class GroqProvider(LLMProvider):
    """Groq provider implementation - Fast and free tier available."""

    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.3-70b-versatile",
        timeout: int = 60,
    ):
        super().__init__("groq")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._client = None

        # Validate API key format
        if not api_key or not api_key.startswith("gsk_"):
            raise LLMError(
                message="Invalid Groq API key format. API key should start with 'gsk_'",
                provider=self.name,
                context={"key_prefix": api_key[:8] + "..." if api_key else "None"},
            )

        logger.debug(f"Initializing Groq provider with model: {model}")

    def _get_client(self):
        """Lazy initialization of Groq client."""
        if self._client is None:
            try:
                from groq import Groq

                self._client = Groq(
                    api_key=self.api_key,
                    timeout=self.timeout,
                )
                logger.debug("Groq client initialized")
            except ImportError:
                raise LLMError(
                    message="Groq package not installed. Run: pip install groq",
                    provider=self.name,
                )
            except Exception as e:
                logger.error(f"Failed to initialize Groq client: {e}")
                raise LLMError(
                    message=f"Failed to initialize Groq: {e}",
                    provider=self.name,
                )
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMRateLimitError,)),
    )
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate text using Groq."""
        try:
            client = self._get_client()

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or 4096,
            )

            if response.choices and response.choices[0].message:
                return response.choices[0].message.content or ""

            raise LLMError(
                message="Empty response from Groq",
                provider=self.name,
            )

        except Exception as e:
            error_str = str(e).lower()
            if "rate limit" in error_str or "429" in error_str:
                raise LLMRateLimitError(
                    message=f"Groq rate limit: {e}",
                    provider=self.name,
                )
            elif "invalid api key" in error_str or "401" in error_str or "unauthorized" in error_str:
                raise LLMError(
                    message=f"Invalid Groq API key. Please check your GROQ_API_KEY in .env file: {e}",
                    provider=self.name,
                    error_code="INVALID_API_KEY",
                )
            logger.error(f"Groq generation error: {e}")
            raise LLMError(
                message=f"Groq generation failed: {e}",
                provider=self.name,
            )

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate JSON using Groq."""
        json_system_prompt = (
            "You are a helpful assistant that always responds with valid JSON. "
            "Do not include any explanations, markdown formatting, or code blocks. "
            "Only return the raw JSON object."
        )

        combined_system = f"{json_system_prompt}\n\n{system_prompt}" if system_prompt else json_system_prompt

        response = self.generate(
            prompt=prompt,
            system_prompt=combined_system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            # Clean up response - remove markdown code blocks if present
            cleaned = response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nResponse: {response}")
            raise LLMError(
                message=f"Invalid JSON response: {e}",
                provider=self.name,
                context={"response": response},
            )


class GeminiProvider(LLMProvider):
    """Google Gemini provider implementation using new google-genai package."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        timeout: int = 60,
    ):
        super().__init__("gemini")
        self.api_key = api_key
        self.model_name = model
        self.timeout = timeout
        self._client = None
        self._initialize()

    def _initialize(self):
        """Initialize Gemini client."""
        try:
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
            logger.debug(f"Gemini client initialized with model: {self.model_name}")
        except ImportError:
            try:
                # Fallback to old package if new one not installed
                import google.genai as genai_old
                genai_old.configure(api_key=self.api_key)
                self._client = genai_old.GenerativeModel(self.model_name)
                self._use_old_api = True
                logger.debug(f"Gemini client initialized (legacy) with model: {self.model_name}")
            except ImportError:
                raise LLMError(
                    message="Google GenAI package not installed. Run: pip install google-genai",
                    provider=self.name,
                )
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            self.is_available = False

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMRateLimitError,)),
    )
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate text using Gemini."""
        if not self.is_available or self._client is None:
            raise LLMError(
                message="Gemini client not initialized",
                provider=self.name,
            )

        try:
            # Combine system prompt with user prompt if provided
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"

            # Check if using new or old API
            if hasattr(self, '_use_old_api') and self._use_old_api:
                # Old API
                generation_config = {"temperature": temperature}
                if max_tokens:
                    generation_config["max_output_tokens"] = max_tokens

                response = self._client.generate_content(
                    full_prompt,
                    generation_config=generation_config,
                )
                if response and response.text:
                    return response.text
            else:
                # New google-genai API
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=full_prompt,
                    config={
                        "temperature": temperature,
                        "max_output_tokens": max_tokens or 4096,
                    }
                )
                if response and response.text:
                    return response.text

            raise LLMError(
                message="Empty response from Gemini",
                provider=self.name,
            )

        except Exception as e:
            error_str = str(e).lower()
            if "rate limit" in error_str or "429" in error_str or "quota" in error_str:
                raise LLMRateLimitError(
                    message=f"Gemini rate limit: {e}",
                    provider=self.name,
                )
            logger.error(f"Gemini generation error: {e}")
            raise LLMError(
                message=f"Gemini generation failed: {e}",
                provider=self.name,
            )

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate JSON using Gemini."""
        json_instruction = (
            "Respond with valid JSON only. Do not include markdown formatting, "
            "explanations, or code blocks. Only return the raw JSON object."
        )

        full_prompt = f"{json_instruction}\n\n{prompt}"

        response = self.generate(
            prompt=full_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            # Clean up response
            cleaned = response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nResponse: {response}")
            raise LLMError(
                message=f"Invalid JSON response: {e}",
                provider=self.name,
                context={"response": response},
            )


class OllamaProvider(LLMProvider):
    """Ollama provider implementation for local LLM serving."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 11434,
        model: str = "llama3.1:8b",
        timeout: int = 300,
    ):
        super().__init__("ollama")
        self.host = host
        self.port = port
        self.model = model
        self.timeout = timeout
        self._client = None

        self.base_url = f"http://{host}:{port}"
        logger.debug(f"Initializing Ollama provider at {self.base_url} with model: {model}")

    def _get_client(self):
        """Lazy initialization of Ollama client."""
        if self._client is None:
            try:
                import requests
                
                # Test connection
                response = requests.get(f"{self.base_url}/api/tags", timeout=5)
                if response.status_code != 200:
                    raise LLMError(
                        message=f"Ollama server not reachable at {self.base_url}",
                        provider=self.name,
                    )
                
                self._client = requests
                logger.debug("Ollama client initialized successfully")
                
            except ImportError:
                raise LLMError(
                    message="Requests package not installed. Run: pip install requests",
                    provider=self.name,
                )
            except Exception as e:
                logger.error(f"Failed to initialize Ollama client: {e}")
                raise LLMError(
                    message=f"Failed to connect to Ollama: {e}",
                    provider=self.name,
                )
        return self._client

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate text using Ollama."""
        try:
            client = self._get_client()

            # Build request payload
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens or 512,  # Reduced for faster responses
                    "num_ctx": 2048,  # Smaller context for speed
                    "top_p": 0.9,
                    "top_k": 20,
                }
            }

            response = client.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                result = response.json()
                if "message" in result and "content" in result["message"]:
                    return result["message"]["content"]
            
            raise LLMError(
                message=f"Ollama request failed: {response.text}",
                provider=self.name,
            )

        except Exception as e:
            error_str = str(e).lower()
            if "connection" in error_str or "timeout" in error_str:
                raise LLMError(
                    message=f"Ollama server connection failed: {e}",
                    provider=self.name,
                )
            logger.error(f"Ollama generation error: {e}")
            raise LLMError(
                message=f"Ollama generation failed: {e}",
                provider=self.name,
            )

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate JSON using Ollama."""
        json_system_prompt = (
            "You are a helpful assistant that always responds with valid JSON. "
            "Do not include any explanations, markdown formatting, or code blocks. "
            "Only return the raw JSON object."
        )

        combined_system = f"{json_system_prompt}\n\n{system_prompt}" if system_prompt else json_system_prompt

        response = self.generate(
            prompt=prompt,
            system_prompt=combined_system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            # Clean up response - remove markdown code blocks if present
            cleaned = response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nResponse: {response}")
            raise LLMError(
                message=f"Invalid JSON response: {e}",
                provider=self.name,
                context={"response": response},
            )


class LLMManager:
    """
    Manager for LLM operations with automatic fallback.

    Supports multiple providers with automatic fallback when primary fails.

    Default chain: Groq (primary) -> Gemini (fallback)
    """

    def __init__(
        self,
        groq_api_key: Optional[str] = None,
        groq_model: str = "llama-3.3-70b-versatile",
        google_api_key: Optional[str] = None,
        gemini_model: str = "gemini-2.0-flash",
        ollama_host: Optional[str] = None,
        ollama_port: Optional[int] = None,
        ollama_model: str = "llama3.1:8b",
        fallback_chain: Optional[List[str]] = None,
        timeout: int = 60,
    ):
        """
        Initialize LLM Manager.

        Args:
            groq_api_key: Groq API key
            groq_model: Groq model name
            google_api_key: Google API key for Gemini
            gemini_model: Gemini model name
            ollama_host: Ollama server host IP
            ollama_port: Ollama server port
            ollama_model: Ollama model name
            fallback_chain: Order of providers to try (e.g., ["groq", "gemini"])
            timeout: Request timeout in seconds
        """
        self.providers: Dict[str, LLMProvider] = {}
        self.fallback_chain = fallback_chain or ["ollama", "groq", "gemini"]
        self.timeout = timeout
        
        # Store Ollama parameters
        self.ollama_host = ollama_host
        self.ollama_port = ollama_port
        self.ollama_model = ollama_model

        # Initialize providers based on what's configured
        # Only initialize providers that have valid configuration
        # The fallback chain will handle ordering at runtime
        
        # Initialize Groq if configured
        if groq_api_key:
            try:
                self.providers["groq"] = GroqProvider(
                    api_key=groq_api_key,
                    model=groq_model,
                    timeout=timeout,
                )
                logger.info(f"Groq provider initialized with model: {groq_model}")
            except Exception as e:
                logger.warning(f"Failed to initialize Groq: {e}")

        # Initialize Ollama if configured  
        if self.ollama_host:
            try:
                self.providers["ollama"] = OllamaProvider(
                    host=self.ollama_host,
                    port=self.ollama_port or 11434,
                    model=self.ollama_model,
                    timeout=timeout,
                )
                logger.info(f"Ollama provider initialized with model: {self.ollama_model} at {self.ollama_host}:{self.ollama_port or 11434}")
            except Exception as e:
                logger.warning(f"Failed to initialize Ollama: {e}")

        # Initialize Gemini if configured
        if google_api_key:
            try:
                self.providers["gemini"] = GeminiProvider(
                    api_key=google_api_key,
                    model=gemini_model,
                    timeout=timeout,
                )
                logger.info(f"Gemini provider initialized with model: {gemini_model}")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini: {e}")

        if not self.providers:
            raise LLMError(
                message="No LLM providers configured. Please set GROQ_API_KEY, GOOGLE_API_KEY, or OLLAMA_HOST.",
                context={"fallback_chain": self.fallback_chain},
            )

        logger.info(f"LLM Manager initialized with providers: {list(self.providers.keys())}")

    def _get_available_providers(self) -> List[str]:
        """Get list of available providers in fallback order."""
        available = []
        for provider_name in self.fallback_chain:
            if provider_name in self.providers:
                provider = self.providers[provider_name]
                if provider.is_available:
                    available.append(provider_name)
        return available

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text with automatic fallback.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text

        Raises:
            LLMFallbackExhaustedError: If all providers fail
        """
        available_providers = self._get_available_providers()

        if not available_providers:
            raise LLMFallbackExhaustedError(
                message="No LLM providers available",
                attempted_providers=list(self.providers.keys()),
            )

        last_error = None
        attempted = []

        for provider_name in available_providers:
            provider = self.providers[provider_name]
            attempted.append(provider_name)

            try:
                logger.debug(f"Trying provider: {provider_name}")
                result = provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                logger.debug(f"Successfully generated with {provider_name}")
                return result

            except LLMRateLimitError as e:
                logger.warning(f"Rate limit hit for {provider_name}, trying next...")
                last_error = e
                continue

            except LLMError as e:
                logger.warning(f"LLM error from {provider_name}: {e}")
                last_error = e
                continue

            except Exception as e:
                logger.error(f"Unexpected error from {provider_name}: {e}")
                last_error = e
                continue

        # All providers failed
        raise LLMFallbackExhaustedError(
            message=f"All LLM providers failed. Last error: {last_error}",
            attempted_providers=attempted,
            context={"last_error": str(last_error)},
        )

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Generate JSON with automatic fallback.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Parsed JSON response

        Raises:
            LLMFallbackExhaustedError: If all providers fail
        """
        available_providers = self._get_available_providers()

        if not available_providers:
            raise LLMFallbackExhaustedError(
                message="No LLM providers available",
                attempted_providers=list(self.providers.keys()),
            )

        last_error = None
        attempted = []

        for provider_name in available_providers:
            provider = self.providers[provider_name]
            attempted.append(provider_name)

            try:
                logger.debug(f"Trying provider for JSON: {provider_name}")
                result = provider.generate_json(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                logger.debug(f"Successfully generated JSON with {provider_name}")
                return result

            except LLMRateLimitError as e:
                logger.warning(f"Rate limit hit for {provider_name}, trying next...")
                last_error = e
                continue

            except LLMError as e:
                logger.warning(f"LLM error from {provider_name}: {e}")
                last_error = e
                continue

            except Exception as e:
                logger.error(f"Unexpected error from {provider_name}: {e}")
                last_error = e
                continue

        # All providers failed
        raise LLMFallbackExhaustedError(
            message=f"All LLM providers failed. Last error: {last_error}",
            attempted_providers=attempted,
            context={"last_error": str(last_error)},
        )

    def is_healthy(self) -> bool:
        """Check if at least one provider is available."""
        return len(self._get_available_providers()) > 0

    def get_active_provider(self) -> Optional[str]:
        """Get the name of the first available provider."""
        available = self._get_available_providers()
        return available[0] if available else None
"""
AI Model definitions, model registry, and API call encapsulation.

Provides a unified interface for interacting with multiple AI providers
(OpenAI, Claude, GLM, DeepSeek, Gemini) including streaming support.
All HTTP communication is handled via httpx.
"""

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Dict, Generator, List, Optional, Tuple

import httpx

from chatnexus.config import Config


class MessageRole(str, Enum):
    """Enumeration of valid message roles in a conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    """Represents a single message in a conversation.

    Attributes:
        role: The role of the message sender (system, user, or assistant).
        content: The text content of the message.
        timestamp: Unix timestamp when the message was created.
        model: The model that generated this message (for assistant messages).
        token_count: Optional token count for this message.
    """

    role: str
    content: str
    timestamp: float = field(default_factory=time.time)
    model: str = ""
    token_count: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert the message to a dictionary for serialization.

        Returns:
            A dictionary representation of the message.
        """
        result: Dict[str, Any] = {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
        }
        if self.model:
            result["model"] = self.model
        if self.token_count is not None:
            result["token_count"] = self.token_count
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create a Message instance from a dictionary.

        Args:
            data: A dictionary containing message data.

        Returns:
            A Message instance.
        """
        return cls(
            role=data.get("role", "user"),
            content=data.get("content", ""),
            timestamp=data.get("timestamp", time.time()),
            model=data.get("model", ""),
            token_count=data.get("token_count"),
        )


@dataclass
class ModelResponse:
    """Represents a response from an AI model.

    Attributes:
        content: The generated text content.
        model: The model identifier that generated the response.
        provider: The provider name.
        input_tokens: Number of input tokens consumed.
        output_tokens: Number of output tokens generated.
        total_tokens: Total tokens consumed.
        finish_reason: The reason the generation finished.
        response_time: Time taken for the response in seconds.
    """

    content: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = ""
    response_time: float = 0.0

    @property
    def cost(self) -> float:
        """Calculate the estimated cost of this response based on token counts.

        Returns:
            The estimated cost in USD.
        """
        return 0.0  # Will be computed by Analytics module with pricing data


@dataclass
class ModelInfo:
    """Metadata about an AI model.

    Attributes:
        model_id: The unique model identifier string.
        provider: The provider name (openai, claude, glm, deepseek, gemini).
        display_name: A human-readable name for display.
        max_context: Maximum context window size in tokens.
        supports_streaming: Whether the model supports streaming responses.
        supports_system_prompt: Whether the model supports system prompts.
    """

    model_id: str
    provider: str
    display_name: str
    max_context: int = 128000
    supports_streaming: bool = True
    supports_system_prompt: bool = True


class ModelRegistry:
    """Registry of all supported AI models with their metadata.

    Provides methods to look up model information, list available models,
    and find models by provider or capability.
    """

    def __init__(self) -> None:
        """Initialize the model registry with all known models."""
        self._models: Dict[str, ModelInfo] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register all default supported models."""
        default_models = [
            # OpenAI models
            ModelInfo("gpt-4o", "openai", "GPT-4o", 128000, True, True),
            ModelInfo("gpt-4o-mini", "openai", "GPT-4o Mini", 128000, True, True),
            ModelInfo("gpt-4-turbo", "openai", "GPT-4 Turbo", 128000, True, True),
            ModelInfo("gpt-3.5-turbo", "openai", "GPT-3.5 Turbo", 16385, True, True),
            # Claude models
            ModelInfo("claude-sonnet-4-20250514", "claude", "Claude Sonnet 4", 200000, True, True),
            ModelInfo("claude-3-5-sonnet-20241022", "claude", "Claude 3.5 Sonnet", 200000, True, True),
            ModelInfo("claude-3-haiku-20240307", "claude", "Claude 3 Haiku", 200000, True, True),
            # GLM models
            ModelInfo("glm-4", "glm", "GLM-4", 128000, True, True),
            ModelInfo("glm-4-flash", "glm", "GLM-4 Flash", 128000, True, True),
            # DeepSeek models
            ModelInfo("deepseek-chat", "deepseek", "DeepSeek Chat", 64000, True, True),
            ModelInfo("deepseek-reasoner", "deepseek", "DeepSeek Reasoner", 64000, True, True),
            # Gemini models
            ModelInfo("gemini-1.5-pro", "gemini", "Gemini 1.5 Pro", 2097152, True, True),
            ModelInfo("gemini-1.5-flash", "gemini", "Gemini 1.5 Flash", 1048576, True, True),
            ModelInfo("gemini-2.0-flash", "gemini", "Gemini 2.0 Flash", 1048576, True, True),
        ]
        for model in default_models:
            self._models[model.model_id] = model

    def register(self, model: ModelInfo) -> None:
        """Register a new model or update an existing one.

        Args:
            model: The ModelInfo instance to register.
        """
        self._models[model.model_id] = model

    def get(self, model_id: str) -> Optional[ModelInfo]:
        """Look up model information by model ID.

        Args:
            model_id: The model identifier string.

        Returns:
            A ModelInfo instance if found, None otherwise.
        """
        return self._models.get(model_id)

    def get_provider(self, model_id: str) -> Optional[str]:
        """Get the provider name for a given model ID.

        Args:
            model_id: The model identifier string.

        Returns:
            The provider name string, or None if model is not found.
        """
        info = self.get(model_id)
        return info.provider if info else None

    def list_models(self) -> List[ModelInfo]:
        """List all registered models.

        Returns:
            A list of all ModelInfo instances.
        """
        return list(self._models.values())

    def list_models_by_provider(self, provider: str) -> List[ModelInfo]:
        """List all models for a specific provider.

        Args:
            provider: The provider name to filter by.

        Returns:
            A list of ModelInfo instances for the given provider.
        """
        return [m for m in self._models.values() if m.provider == provider]

    def list_providers(self) -> List[str]:
        """List all unique provider names.

        Returns:
            A sorted list of provider name strings.
        """
        return sorted(set(m.provider for m in self._models.values()))

    def has_model(self, model_id: str) -> bool:
        """Check if a model is registered.

        Args:
            model_id: The model identifier string.

        Returns:
            True if the model is registered, False otherwise.
        """
        return model_id in self._models


class ModelClient:
    """Unified client for calling AI model APIs across multiple providers.

    Supports both synchronous and streaming calls. Handles provider-specific
    API differences internally, exposing a consistent interface.

    Attributes:
        config: The ChatNexus configuration instance.
        registry: The model registry for looking up model metadata.
    """

    # Timeout configuration for HTTP requests (seconds)
    TIMEOUT = 120.0

    def __init__(self, config: Config) -> None:
        """Initialize the ModelClient with configuration.

        Args:
            config: A Config instance containing API keys and settings.
        """
        self.config = config
        self.registry = ModelRegistry()

    def _get_headers(self, provider: str) -> Dict[str, str]:
        """Construct HTTP headers for a given provider.

        Args:
            provider: The provider name.

        Returns:
            A dictionary of HTTP headers.

        Raises:
            ValueError: If the API key for the provider is not configured.
        """
        api_key = self.config.get_api_key(provider)
        if not api_key:
            raise ValueError(f"API key not configured for provider '{provider}'. "
                             f"Run 'chatnexus config set providers.{provider}.api_key YOUR_KEY'")

        headers: Dict[str, str] = {"Content-Type": "application/json"}

        if provider == "openai":
            headers["Authorization"] = f"Bearer {api_key}"
        elif provider == "claude":
            headers["x-api-key"] = api_key
            headers["anthropic-version"] = "2023-06-01"
        elif provider == "glm":
            headers["Authorization"] = f"Bearer {api_key}"
        elif provider == "deepseek":
            headers["Authorization"] = f"Bearer {api_key}"
        elif provider == "gemini":
            # Gemini uses query parameter for API key, not header
            pass

        return headers

    def _build_openai_payload(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build the request payload for OpenAI-compatible APIs.

        Used by OpenAI, GLM, and DeepSeek providers which share the same
        request/response format.

        Args:
            messages: List of conversation messages.
            model: The model identifier.
            temperature: Sampling temperature (0.0 - 2.0).
            max_tokens: Maximum tokens to generate.
            stream: Whether to enable streaming.

        Returns:
            A dictionary containing the API request payload.
        """
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                "role": msg.role,
                "content": msg.content,
            })

        return {
            "model": model,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

    def _build_claude_payload(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build the request payload for Claude (Anthropic) API.

        Anthropic uses a different format: system is a top-level parameter,
        and messages must alternate between user and assistant.

        Args:
            messages: List of conversation messages.
            model: The model identifier.
            temperature: Sampling temperature (0.0 - 1.0).
            max_tokens: Maximum tokens to generate.
            stream: Whether to enable streaming.

        Returns:
            A dictionary containing the Claude API request payload.
        """
        system_content = ""
        formatted_messages = []

        for msg in messages:
            if msg.role == "system":
                system_content = msg.content
            else:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content,
                })

        payload: Dict[str, Any] = {
            "model": model,
            "messages": formatted_messages,
            "temperature": min(temperature, 1.0),
            "max_tokens": max_tokens,
            "stream": stream,
        }

        if system_content:
            payload["system"] = system_content

        return payload

    def _build_gemini_payload(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build the request payload for Gemini (Google) API.

        Gemini uses a different format with 'contents' array and 'parts'.

        Args:
            messages: List of conversation messages.
            model: The model identifier.
            temperature: Sampling temperature (0.0 - 2.0).
            max_tokens: Maximum tokens to generate.
            stream: Whether to enable streaming.

        Returns:
            A dictionary containing the Gemini API request payload.
        """
        system_instruction = None
        contents = []

        for msg in messages:
            if msg.role == "system":
                system_instruction = {"parts": [{"text": msg.content}]}
            else:
                role = "user" if msg.role == "user" else "model"
                contents.append({
                    "role": role,
                    "parts": [{"text": msg.content}],
                })

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        if system_instruction:
            payload["systemInstruction"] = system_instruction

        return payload

    def _parse_openai_response(self, response_data: Dict[str, Any], model: str, provider: str) -> ModelResponse:
        """Parse a response from OpenAI-compatible APIs.

        Args:
            response_data: The parsed JSON response data.
            model: The model identifier.
            provider: The provider name.

        Returns:
            A ModelResponse instance with parsed data.
        """
        choice = response_data.get("choices", [{}])[0]
        message = choice.get("message", {})
        usage = response_data.get("usage", {})

        return ModelResponse(
            content=message.get("content", ""),
            model=response_data.get("model", model),
            provider=provider,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
            finish_reason=choice.get("finish_reason", ""),
        )

    def _parse_claude_response(self, response_data: Dict[str, Any], model: str, provider: str) -> ModelResponse:
        """Parse a response from Claude (Anthropic) API.

        Args:
            response_data: The parsed JSON response data.
            model: The model identifier.
            provider: The provider name.

        Returns:
            A ModelResponse instance with parsed data.
        """
        content_blocks = response_data.get("content", [])
        text_parts = [block.get("text", "") for block in content_blocks if block.get("type") == "text"]
        content = "\n".join(text_parts)

        usage = response_data.get("usage", {})

        return ModelResponse(
            content=content,
            model=response_data.get("model", model),
            provider=provider,
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            total_tokens=usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            finish_reason=response_data.get("stop_reason", ""),
        )

    def _parse_gemini_response(self, response_data: Dict[str, Any], model: str, provider: str) -> ModelResponse:
        """Parse a response from Gemini (Google) API.

        Args:
            response_data: The parsed JSON response data.
            model: The model identifier.
            provider: The provider name.

        Returns:
            A ModelResponse instance with parsed data.
        """
        candidates = response_data.get("candidates", [{}])
        content_parts = candidates[0].get("content", {}).get("parts", [])
        text_parts = [part.get("text", "") for part in content_parts]
        content = "\n".join(text_parts)

        usage_metadata = response_data.get("usageMetadata", {})

        return ModelResponse(
            content=content,
            model=model,
            provider=provider,
            input_tokens=usage_metadata.get("promptTokenCount", 0),
            output_tokens=usage_metadata.get("candidatesTokenCount", 0),
            total_tokens=usage_metadata.get("totalTokenCount", 0),
            finish_reason=candidates[0].get("finishReason", ""),
        )

    def _get_api_url(self, provider: str, model: str, stream: bool = False) -> str:
        """Construct the full API URL for a provider and model.

        Args:
            provider: The provider name.
            model: The model identifier.
            stream: Whether the request is for streaming.

        Returns:
            The full API URL string.
        """
        api_base = self.config.get_api_base(provider)

        if provider == "openai":
            return f"{api_base}/chat/completions"
        elif provider == "claude":
            return f"{api_base}/messages"
        elif provider == "glm":
            return f"{api_base}/chat/completions"
        elif provider == "deepseek":
            return f"{api_base}/chat/completions"
        elif provider == "gemini":
            api_key = self.config.get_api_key(provider)
            action = "streamGenerateContent" if stream else "generateContent"
            return f"{api_base}/models/{model}:{action}?key={api_key}"

        return f"{api_base}/chat/completions"

    def chat(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> ModelResponse:
        """Send a synchronous chat completion request to the specified model.

        Automatically detects the provider from the model ID and uses the
        appropriate API format.

        Args:
            messages: List of conversation messages.
            model: The model identifier to use.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.

        Returns:
            A ModelResponse instance with the generated content and metadata.

        Raises:
            ValueError: If the model is unknown or API key is missing.
            httpx.HTTPStatusError: If the API returns an error status code.
            httpx.RequestError: If the network request fails.
        """
        provider = self.registry.get_provider(model)
        if not provider:
            raise ValueError(f"Unknown model: '{model}'. Use 'chatnexus models' to list available models.")

        headers = self._get_headers(provider)
        url = self._get_api_url(provider, model, stream=False)

        # Build provider-specific payload
        if provider == "claude":
            payload = self._build_claude_payload(messages, model, temperature, max_tokens, stream=False)
        elif provider == "gemini":
            payload = self._build_gemini_payload(messages, model, temperature, max_tokens, stream=False)
        else:
            payload = self._build_openai_payload(messages, model, temperature, max_tokens, stream=False)

        start_time = time.time()

        with httpx.Client(timeout=self.TIMEOUT) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            response_data = response.json()

        elapsed = time.time() - start_time

        # Parse provider-specific response
        if provider == "claude":
            result = self._parse_claude_response(response_data, model, provider)
        elif provider == "gemini":
            result = self._parse_gemini_response(response_data, model, provider)
        else:
            result = self._parse_openai_response(response_data, model, provider)

        result.response_time = elapsed
        return result

    def chat_stream(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> Generator[Tuple[str, Optional[Dict[str, Any]]], None, None]:
        """Send a streaming chat completion request to the specified model.

        Yields tuples of (content_chunk, usage_info). The usage_info is None
        for most chunks and contains token counts only in the final chunk
        (for providers that support it).

        Args:
            messages: List of conversation messages.
            model: The model identifier to use.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.

        Yields:
            Tuples of (content_chunk_string, optional_usage_dict).

        Raises:
            ValueError: If the model is unknown or API key is missing.
            httpx.HTTPStatusError: If the API returns an error status code.
            httpx.RequestError: If the network request fails.
        """
        provider = self.registry.get_provider(model)
        if not provider:
            raise ValueError(f"Unknown model: '{model}'. Use 'chatnexus models' to list available models.")

        headers = self._get_headers(provider)
        url = self._get_api_url(provider, model, stream=True)

        # Build provider-specific payload
        if provider == "claude":
            payload = self._build_claude_payload(messages, model, temperature, max_tokens, stream=True)
        elif provider == "gemini":
            payload = self._build_gemini_payload(messages, model, temperature, max_tokens, stream=True)
        else:
            payload = self._build_openai_payload(messages, model, temperature, max_tokens, stream=True)

        with httpx.Client(timeout=self.TIMEOUT) as client:
            with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()

                if provider == "claude":
                    yield from self._stream_claude(response)
                elif provider == "gemini":
                    yield from self._stream_gemini(response)
                else:
                    yield from self._stream_openai(response, model, provider)

    def _stream_openai(
        self,
        response: httpx.Response,
        model: str,
        provider: str,
    ) -> Generator[Tuple[str, Optional[Dict[str, Any]]], None, None]:
        """Process a streaming response from OpenAI-compatible APIs.

        Parses SSE (Server-Sent Events) format line by line.

        Args:
            response: The streaming httpx response.
            model: The model identifier.
            provider: The provider name.

        Yields:
            Tuples of (content_chunk, optional_usage_dict).
        """
        buffer = ""
        for chunk in response.iter_text():
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()

                if not line or line.startswith(":"):
                    continue

                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        return

                    try:
                        data = json.loads(data_str)
                        choices = data.get("choices", [])
                        if choices:
                            delta = choices[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                usage = data.get("usage")
                                yield (content, usage)
                    except json.JSONDecodeError:
                        continue

    def _stream_claude(
        self,
        response: httpx.Response,
    ) -> Generator[Tuple[str, Optional[Dict[str, Any]]], None, None]:
        """Process a streaming response from Claude (Anthropic) API.

        Parses SSE format with Anthropic-specific event types.

        Args:
            response: The streaming httpx response.

        Yields:
            Tuples of (content_chunk, optional_usage_dict).
        """
        buffer = ""
        for chunk in response.iter_text():
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()

                if not line or line.startswith(":"):
                    continue

                if line.startswith("data: "):
                    data_str = line[6:]
                    try:
                        data = json.loads(data_str)
                        event_type = data.get("type", "")

                        if event_type == "content_block_delta":
                            delta = data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                content = delta.get("text", "")
                                if content:
                                    yield (content, None)

                        elif event_type == "message_stop":
                            return

                        elif event_type == "message_delta":
                            usage = data.get("usage", {})
                            if usage:
                                yield ("", usage)

                    except json.JSONDecodeError:
                        continue

    def _stream_gemini(
        self,
        response: httpx.Response,
    ) -> Generator[Tuple[str, Optional[Dict[str, Any]]], None, None]:
        """Process a streaming response from Gemini (Google) API.

        Gemini streaming returns JSON array chunks.

        Args:
            response: The streaming httpx response.

        Yields:
            Tuples of (content_chunk, optional_usage_dict).
        """
        full_text = ""
        for chunk in response.iter_text():
            try:
                data = json.loads(chunk)
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    for part in parts:
                        text = part.get("text", "")
                        if text and text != full_text:
                            # Yield only the new portion
                            new_text = text[len(full_text):]
                            full_text = text
                            if new_text:
                                usage = data.get("usageMetadata")
                                yield (new_text, usage)
            except json.JSONDecodeError:
                continue

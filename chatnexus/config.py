"""
Configuration management module for ChatNexus.

Handles loading, saving, and validating the global configuration file
stored at ~/.chatnexus/config.json. Also manages the creation of required
directory structures.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


# Default configuration directory and file paths
DEFAULT_CONFIG_DIR = Path.home() / ".chatnexus"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"
DEFAULT_SESSIONS_DIR = DEFAULT_CONFIG_DIR / "sessions"
DEFAULT_TEMPLATES_DIR = DEFAULT_CONFIG_DIR / "templates"

# Default model pricing per 1K tokens (USD)
DEFAULT_PRICING: Dict[str, Dict[str, float]] = {
    "gpt-4o": {"input": 0.0025, "output": 0.01},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "claude-sonnet-4-20250514": {"input": 0.003, "output": 0.015},
    "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
    "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
    "glm-4": {"input": 0.001, "output": 0.001},
    "glm-4-flash": {"input": 0.0001, "output": 0.0001},
    "deepseek-chat": {"input": 0.00014, "output": 0.00028},
    "deepseek-reasoner": {"input": 0.00055, "output": 0.00219},
    "gemini-1.5-pro": {"input": 0.00125, "output": 0.005},
    "gemini-1.5-flash": {"input": 0.000075, "output": 0.0003},
    "gemini-2.0-flash": {"input": 0.0001, "output": 0.0004},
}

# Default API base URLs for each provider
DEFAULT_API_BASES: Dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "claude": "https://api.anthropic.com/v1",
    "glm": "https://open.bigmodel.cn/api/paas/v4",
    "deepseek": "https://api.deepseek.com/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}


class Config:
    """Manages ChatNexus configuration including model API keys and preferences.

    Attributes:
        config_dir: Path to the configuration directory (~/.chatnexus).
        config_file: Path to the configuration file.
        sessions_dir: Path to the sessions storage directory.
        data: The loaded configuration dictionary.
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """Initialize Config with optional custom config path.

        Args:
            config_path: Optional path to a custom configuration file.
                         Defaults to ~/.chatnexus/config.json.
        """
        self.config_dir: Path = DEFAULT_CONFIG_DIR
        self.config_file: Path = Path(config_path) if config_path else DEFAULT_CONFIG_FILE
        self.sessions_dir: Path = DEFAULT_SESSIONS_DIR
        self.templates_dir: Path = DEFAULT_TEMPLATES_DIR
        self.data: Dict[str, Any] = {}
        self._ensure_directories()
        self._load()

    def _ensure_directories(self) -> None:
        """Create required directories if they do not exist."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)

    def _load(self) -> None:
        """Load configuration from disk. Creates default config if file is missing."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                raise RuntimeError(f"Failed to load config from {self.config_file}: {e}")
        else:
            self.data = self._default_config()
            self.save()

    @staticmethod
    def _default_config() -> Dict[str, Any]:
        """Generate a default configuration dictionary.

        Returns:
            A dictionary containing default configuration values.
        """
        return {
            "default_model": "gpt-4o-mini",
            "default_provider": "openai",
            "providers": {
                "openai": {
                    "api_key": "",
                    "api_base": DEFAULT_API_BASES["openai"],
                    "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
                },
                "claude": {
                    "api_key": "",
                    "api_base": DEFAULT_API_BASES["claude"],
                    "models": [
                        "claude-sonnet-4-20250514",
                        "claude-3-5-sonnet-20241022",
                        "claude-3-haiku-20240307",
                    ],
                },
                "glm": {
                    "api_key": "",
                    "api_base": DEFAULT_API_BASES["glm"],
                    "models": ["glm-4", "glm-4-flash"],
                },
                "deepseek": {
                    "api_key": "",
                    "api_base": DEFAULT_API_BASES["deepseek"],
                    "models": ["deepseek-chat", "deepseek-reasoner"],
                },
                "gemini": {
                    "api_key": "",
                    "api_base": DEFAULT_API_BASES["gemini"],
                    "models": ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash"],
                },
            },
            "pricing": DEFAULT_PRICING,
            "routing": {
                "enabled": True,
                "rules": {
                    "code_generation": "gpt-4o",
                    "text_writing": "claude-sonnet-4-20250514",
                    "data_analysis": "claude-sonnet-4-20250514",
                    "translation": "deepseek-chat",
                    "conversation": "gpt-4o-mini",
                    "reasoning": "deepseek-reasoner",
                    "creative": "claude-sonnet-4-20250514",
                    "summary": "gpt-4o-mini",
                },
            },
            "display": {
                "theme": "dark",
                "max_stream_length": 4096,
            },
        }

    def save(self) -> None:
        """Save the current configuration to disk."""
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            raise RuntimeError(f"Failed to save config to {self.config_file}: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by dot-separated key path.

        Args:
            key: Dot-separated key path (e.g., 'providers.openai.api_key').
            default: Default value if key is not found.

        Returns:
            The configuration value or default.
        """
        keys = key.split(".")
        value: Any = self.data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value by dot-separated key path.

        Args:
            key: Dot-separated key path (e.g., 'providers.openai.api_key').
            value: The value to set.
        """
        keys = key.split(".")
        data = self.data
        for k in keys[:-1]:
            if k not in data or not isinstance(data[k], dict):
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value

    def get_api_key(self, provider: str) -> str:
        """Get the API key for a given provider.

        Args:
            provider: The provider name (e.g., 'openai', 'claude').

        Returns:
            The API key string, or empty string if not configured.
        """
        return self.get(f"providers.{provider}.api_key", "")

    def get_api_base(self, provider: str) -> str:
        """Get the API base URL for a given provider.

        Args:
            provider: The provider name.

        Returns:
            The API base URL string.
        """
        return self.get(f"providers.{provider}.api_base", DEFAULT_API_BASES.get(provider, ""))

    def get_models(self, provider: str) -> List[str]:
        """Get the list of available models for a given provider.

        Args:
            provider: The provider name.

        Returns:
            A list of model identifier strings.
        """
        return self.get(f"providers.{provider}.models", [])

    def get_pricing(self, model: str) -> Dict[str, float]:
        """Get the pricing information for a specific model.

        Args:
            model: The model identifier.

        Returns:
            A dictionary with 'input' and 'output' pricing per 1K tokens.
        """
        return self.get(f"pricing.{model}", {"input": 0.0, "output": 0.0})

    def get_routing_rule(self, task_type: str) -> Optional[str]:
        """Get the preferred model for a given task type.

        Args:
            task_type: The task type identifier (e.g., 'code_generation').

        Returns:
            The model identifier string, or None if no rule is configured.
        """
        return self.get(f"routing.rules.{task_type}")

    def is_routing_enabled(self) -> bool:
        """Check if intelligent routing is enabled.

        Returns:
            True if routing is enabled, False otherwise.
        """
        return self.get("routing.enabled", True)

    def list_providers(self) -> List[str]:
        """List all configured providers.

        Returns:
            A list of provider name strings.
        """
        providers = self.get("providers", {})
        return list(providers.keys())

    def list_all_models(self) -> Dict[str, List[str]]:
        """List all models grouped by provider.

        Returns:
            A dictionary mapping provider names to lists of model identifiers.
        """
        result: Dict[str, List[str]] = {}
        providers = self.get("providers", {})
        for provider_name, provider_data in providers.items():
            if isinstance(provider_data, dict):
                result[provider_name] = provider_data.get("models", [])
        return result

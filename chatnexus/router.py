"""
Intelligent routing engine for ChatNexus.

Analyzes user input to determine the task type and automatically selects
the optimal AI model based on configured routing rules. Uses keyword-based
classification with weighted scoring to identify the most likely task type.
"""

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from chatnexus.config import Config
from chatnexus.models import ModelRegistry


# Task type classification keywords with associated weights.
# Higher weight means stronger signal for that task type.
TASK_KEYWORDS: Dict[str, List[Tuple[str, float]]] = {
    "code_generation": [
        # Code-related keywords
        ("write a function", 3.0),
        ("implement", 2.5),
        ("code", 2.0),
        ("program", 2.0),
        ("script", 2.0),
        ("class", 1.5),
        ("method", 1.5),
        ("function", 1.5),
        ("algorithm", 2.0),
        ("debug", 2.0),
        ("fix the bug", 2.5),
        ("error", 1.0),
        ("compile", 2.0),
        ("syntax", 1.5),
        ("refactor", 2.0),
        ("api", 1.5),
        ("database", 1.5),
        ("sql", 2.0),
        ("html", 2.0),
        ("css", 2.0),
        ("javascript", 2.5),
        ("python", 2.5),
        ("java", 2.0),
        ("golang", 2.0),
        ("rust", 2.0),
        ("typescript", 2.5),
        ("react", 2.0),
        ("flask", 2.0),
        ("django", 2.0),
        ("fastapi", 2.0),
        ("git", 1.5),
        ("docker", 1.5),
        ("kubernetes", 1.5),
        ("unit test", 2.0),
        ("test case", 2.0),
        ("return", 1.0),
        ("import", 1.0),
        ("def ", 2.0),
        ("const ", 1.5),
        ("var ", 1.5),
        ("let ", 1.5),
        ("async", 1.5),
        ("await", 1.5),
        ("for loop", 1.5),
        ("while loop", 1.5),
        ("if else", 1.5),
        ("```", 3.0),
    ],
    "text_writing": [
        ("write", 1.5),
        ("essay", 3.0),
        ("article", 2.5),
        ("blog", 2.5),
        ("story", 2.5),
        ("novel", 2.0),
        ("poem", 2.5),
        ("letter", 2.0),
        ("email", 2.0),
        ("report", 2.0),
        ("document", 1.5),
        ("summary", 1.5),
        ("paragraph", 2.0),
        ("introduction", 1.5),
        ("conclusion", 1.5),
        ("outline", 2.0),
        ("draft", 2.0),
        ("compose", 2.5),
        ("narrative", 2.0),
        ("description", 1.5),
        ("creative", 2.0),
    ],
    "data_analysis": [
        ("analyze", 2.5),
        ("analysis", 2.5),
        ("data", 2.0),
        ("statistics", 2.5),
        ("statistical", 2.5),
        ("chart", 2.0),
        ("graph", 2.0),
        ("plot", 2.0),
        ("visualization", 2.5),
        ("csv", 2.0),
        ("excel", 2.0),
        ("pandas", 2.5),
        ("numpy", 2.5),
        ("matplotlib", 2.5),
        ("table", 1.5),
        ("aggregate", 2.0),
        ("average", 1.5),
        ("mean", 1.5),
        ("median", 1.5),
        ("correlation", 2.0),
        ("regression", 2.0),
        ("trend", 1.5),
        ("insight", 2.0),
        ("metric", 1.5),
        ("dashboard", 2.0),
    ],
    "translation": [
        ("translate", 3.5),
        ("translation", 3.5),
        ("in english", 2.5),
        ("in chinese", 2.5),
        ("in japanese", 2.5),
        ("in korean", 2.5),
        ("in french", 2.5),
        ("in spanish", 2.5),
        ("in german", 2.5),
        ("english to", 2.5),
        ("chinese to", 2.5),
        ("how to say", 2.0),
        ("what is", 1.0),
        ("means", 1.0),
        ("localize", 2.0),
        ("localization", 2.0),
        ("i18n", 2.0),
    ],
    "reasoning": [
        ("explain", 2.0),
        ("why", 1.5),
        ("how does", 2.0),
        ("how do", 1.5),
        ("what is the reason", 2.5),
        ("compare", 2.0),
        ("difference between", 2.5),
        ("pros and cons", 2.5),
        ("advantage", 2.0),
        ("disadvantage", 2.0),
        ("logic", 2.0),
        ("proof", 2.0),
        ("theorem", 2.0),
        ("math", 2.0),
        ("calculate", 2.0),
        ("derive", 2.0),
        ("step by step", 2.5),
        ("think", 1.5),
        ("reason", 1.5),
        ("evaluate", 2.0),
    ],
    "creative": [
        ("imagine", 2.5),
        ("create a story", 3.0),
        ("brainstorm", 2.5),
        ("idea", 1.5),
        ("ideas", 1.5),
        ("suggest", 1.5),
        ("creative", 2.5),
        ("design", 2.0),
        ("invent", 2.5),
        ("fictional", 2.0),
        ("fantasy", 2.0),
        ("sci-fi", 2.0),
        ("character", 2.0),
        ("plot", 2.0),
        ("scenario", 2.0),
        ("hypothetical", 2.0),
        ("what if", 2.0),
        ("roleplay", 2.5),
        ("persona", 2.0),
    ],
    "summary": [
        ("summarize", 3.5),
        ("summary", 3.0),
        ("summarise", 3.5),
        ("brief", 2.0),
        ("tldr", 3.0),
        ("tl;dr", 3.0),
        ("key points", 2.5),
        ("main points", 2.5),
        ("in short", 2.5),
        ("condense", 2.5),
        ("overview", 2.0),
        ("recap", 2.5),
        ("gist", 2.5),
        ("abstract", 2.0),
        ("extract key", 2.5),
    ],
    "conversation": [
        # This is the fallback category, so lower weights
        ("hello", 1.0),
        ("hi", 1.0),
        ("hey", 1.0),
        ("thanks", 1.0),
        ("thank you", 1.0),
        ("ok", 0.5),
        ("okay", 0.5),
        ("sure", 0.5),
        ("help", 1.0),
        ("?", 0.5),
    ],
}


@dataclass
class RoutingDecision:
    """Represents the result of a routing decision.

    Attributes:
        task_type: The classified task type (e.g., 'code_generation').
        model: The selected model identifier.
        provider: The provider of the selected model.
        confidence: Confidence score from 0.0 to 1.0.
        scores: All task type scores for transparency.
    """

    task_type: str
    model: str
    provider: str
    confidence: float
    scores: Dict[str, float]


class SmartRouter:
    """Intelligent routing engine that classifies user input and selects optimal models.

    Uses keyword-based weighted scoring to classify the task type of user input,
    then maps the task type to the best available model based on configuration
    rules and model availability.

    Attributes:
        config: The ChatNexus configuration instance.
        registry: The model registry for model lookups.
    """

    def __init__(self, config: Config, registry: ModelRegistry) -> None:
        """Initialize the SmartRouter.

        Args:
            config: A Config instance with routing rules.
            registry: A ModelRegistry instance for model lookups.
        """
        self.config = config
        self.registry = registry
        self._keyword_cache: Dict[str, Dict[str, List[Tuple[str, float]]]] = {}
        self._build_keyword_cache()

    def _build_keyword_cache(self) -> None:
        """Pre-compile keyword patterns for faster matching.

        Builds a cache mapping each task type to a list of (compiled_regex, weight)
        tuples for efficient pattern matching during classification.
        """
        for task_type, keywords in TASK_KEYWORDS.items():
            compiled: List[Tuple[str, float]] = []
            for kw in keywords:
                if isinstance(kw, tuple):
                    pattern, weight = kw
                else:
                    pattern = kw
                    weight = 1.0
                compiled.append((pattern.lower(), weight))
            self._keyword_cache[task_type] = compiled

    def classify(self, text: str) -> Dict[str, float]:
        """Classify the input text into task types with confidence scores.

        Uses weighted keyword matching to score each task type. The text is
        normalized to lowercase before matching.

        Args:
            text: The user input text to classify.

        Returns:
            A dictionary mapping task type names to confidence scores.
        """
        normalized = text.lower()
        scores: Dict[str, float] = {}

        for task_type, patterns in self._keyword_cache.items():
            score = 0.0
            for pattern, weight in patterns:
                if pattern in normalized:
                    score += weight
            scores[task_type] = score

        return scores

    def route(self, text: str, preferred_model: Optional[str] = None) -> RoutingDecision:
        """Route user input to the optimal model.

        If a preferred_model is specified and is available, it is used directly
        without classification. Otherwise, the input is classified and the
        best available model for the detected task type is selected.

        Args:
            text: The user input text.
            preferred_model: Optional model override. If provided, routing is skipped.

        Returns:
            A RoutingDecision with the selected model and classification details.
        """
        # If a specific model is requested, use it directly
        if preferred_model:
            provider = self.registry.get_provider(preferred_model)
            if provider and self.config.get_api_key(provider):
                return RoutingDecision(
                    task_type="manual",
                    model=preferred_model,
                    provider=provider,
                    confidence=1.0,
                    scores={},
                )

        # Check if routing is enabled
        if not self.config.is_routing_enabled():
            default_model = self.config.get("default_model", "gpt-4o-mini")
            provider = self.registry.get_provider(default_model) or "openai"
            return RoutingDecision(
                task_type="default",
                model=default_model,
                provider=provider,
                confidence=1.0,
                scores={},
            )

        # Classify the input
        scores = self.classify(text)

        # Find the task type with the highest score
        if not scores or max(scores.values()) == 0:
            # No task type detected, use default model
            default_model = self.config.get("default_model", "gpt-4o-mini")
            provider = self.registry.get_provider(default_model) or "openai"
            return RoutingDecision(
                task_type="conversation",
                model=default_model,
                provider=provider,
                confidence=0.0,
                scores=scores,
            )

        best_task = max(scores, key=scores.get)  # type: ignore[arg-type]
        best_score = scores[best_task]

        # Normalize confidence to 0-1 range (using a sigmoid-like function)
        confidence = min(best_score / 10.0, 1.0)

        # Look up the routing rule for this task type
        routed_model = self.config.get_routing_rule(best_task)

        if routed_model:
            # Verify the model is available and configured
            provider = self.registry.get_provider(routed_model)
            if provider and self.config.get_api_key(provider):
                return RoutingDecision(
                    task_type=best_task,
                    model=routed_model,
                    provider=provider,
                    confidence=confidence,
                    scores=scores,
                )

        # Fallback to default model if routing rule's model is unavailable
        default_model = self.config.get("default_model", "gpt-4o-mini")
        provider = self.registry.get_provider(default_model) or "openai"
        return RoutingDecision(
            task_type=best_task,
            model=default_model,
            provider=provider,
            confidence=confidence * 0.5,  # Reduce confidence for fallback
            scores=scores,
        )

    def get_task_description(self, task_type: str) -> str:
        """Get a human-readable description for a task type.

        Args:
            task_type: The task type identifier.

        Returns:
            A human-readable description string.
        """
        descriptions = {
            "code_generation": "Code Generation",
            "text_writing": "Text Writing",
            "data_analysis": "Data Analysis",
            "translation": "Translation",
            "conversation": "General Conversation",
            "reasoning": "Reasoning & Explanation",
            "creative": "Creative Writing",
            "summary": "Summarization",
            "manual": "Manual Selection",
            "default": "Default Model",
        }
        return descriptions.get(task_type, task_type.replace("_", " ").title())

    def list_routing_rules(self) -> Dict[str, str]:
        """List all configured routing rules.

        Returns:
            A dictionary mapping task types to model identifiers.
        """
        rules: Dict[str, str] = {}
        routing_config = self.config.get("routing.rules", {})
        for task_type, model in routing_config.items():
            rules[task_type] = model
        return rules

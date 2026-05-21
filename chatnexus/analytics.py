"""
Token usage statistics and cost analysis module for ChatNexus.

Tracks token consumption across sessions, calculates costs based on
model pricing, and provides usage summaries and projections.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from chatnexus.config import Config


@dataclass
class UsageRecord:
    """Represents a single API usage record.

    Attributes:
        timestamp: Unix timestamp when the usage occurred.
        model: The model identifier used.
        provider: The provider name.
        input_tokens: Number of input tokens consumed.
        output_tokens: Number of output tokens generated.
        total_tokens: Total tokens consumed.
        cost: Estimated cost in USD.
        session_id: The session identifier.
        task_type: The classified task type.
        response_time: Response time in seconds.
    """

    timestamp: float
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float
    session_id: str = ""
    task_type: str = ""
    response_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the usage record to a dictionary.

        Returns:
            A dictionary representation of the usage record.
        """
        return {
            "timestamp": self.timestamp,
            "model": self.model,
            "provider": self.provider,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "cost": self.cost,
            "session_id": self.session_id,
            "task_type": self.task_type,
            "response_time": self.response_time,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UsageRecord":
        """Create a UsageRecord from a dictionary.

        Args:
            data: A dictionary containing usage data.

        Returns:
            A UsageRecord instance.
        """
        return cls(
            timestamp=data.get("timestamp", time.time()),
            model=data.get("model", ""),
            provider=data.get("provider", ""),
            input_tokens=data.get("input_tokens", 0),
            output_tokens=data.get("output_tokens", 0),
            total_tokens=data.get("total_tokens", 0),
            cost=data.get("cost", 0.0),
            session_id=data.get("session_id", ""),
            task_type=data.get("task_type", ""),
            response_time=data.get("response_time", 0.0),
        )


@dataclass
class UsageSummary:
    """Aggregated usage statistics summary.

    Attributes:
        total_requests: Total number of API requests.
        total_input_tokens: Total input tokens consumed.
        total_output_tokens: Total output tokens generated.
        total_tokens: Total tokens consumed.
        total_cost: Total estimated cost in USD.
        average_response_time: Average response time in seconds.
        model_breakdown: Per-model usage statistics.
        provider_breakdown: Per-provider usage statistics.
        task_breakdown: Per-task-type usage statistics.
        daily_breakdown: Per-day usage statistics.
    """

    total_requests: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    average_response_time: float = 0.0
    model_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    provider_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    task_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    daily_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class Analytics:
    """Token usage tracking and cost analysis engine.

    Records API usage, calculates costs based on model pricing,
    and generates usage summaries and cost projections.

    Attributes:
        config: The ChatNexus configuration instance.
        records: List of all recorded usage entries.
    """

    def __init__(self, config: Config) -> None:
        """Initialize the Analytics engine.

        Args:
            config: A Config instance with pricing information.
        """
        self.config = config
        self.records: List[UsageRecord] = []

    def calculate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Calculate the estimated cost for a given model and token usage.

        Args:
            model: The model identifier.
            input_tokens: Number of input tokens.
            output_tokens: Number of output tokens.

        Returns:
            The estimated cost in USD.
        """
        pricing = self.config.get_pricing(model)
        input_cost = (input_tokens / 1000.0) * pricing.get("input", 0.0)
        output_cost = (output_tokens / 1000.0) * pricing.get("output", 0.0)
        return input_cost + output_cost

    def record_usage(
        self,
        model: str,
        provider: str,
        input_tokens: int,
        output_tokens: int,
        session_id: str = "",
        task_type: str = "",
        response_time: float = 0.0,
    ) -> UsageRecord:
        """Record a single API usage event.

        Calculates the cost and stores the usage record.

        Args:
            model: The model identifier.
            provider: The provider name.
            input_tokens: Number of input tokens.
            output_tokens: Number of output tokens.
            session_id: Optional session identifier.
            task_type: Optional task type classification.
            response_time: Response time in seconds.

        Returns:
            The created UsageRecord instance.
        """
        total_tokens = input_tokens + output_tokens
        cost = self.calculate_cost(model, input_tokens, output_tokens)

        record = UsageRecord(
            timestamp=time.time(),
            model=model,
            provider=provider,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            cost=cost,
            session_id=session_id,
            task_type=task_type,
            response_time=response_time,
        )

        self.records.append(record)
        return record

    def get_summary(
        self,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        session_id: Optional[str] = None,
    ) -> UsageSummary:
        """Generate an aggregated usage summary.

        Can be filtered by time range and/or session ID.

        Args:
            start_time: Optional start timestamp for filtering.
            end_time: Optional end timestamp for filtering.
            session_id: Optional session ID for filtering.

        Returns:
            A UsageSummary instance with aggregated statistics.
        """
        summary = UsageSummary()

        # Filter records
        filtered = self.records
        if start_time is not None:
            filtered = [r for r in filtered if r.timestamp >= start_time]
        if end_time is not None:
            filtered = [r for r in filtered if r.timestamp <= end_time]
        if session_id is not None:
            filtered = [r for r in filtered if r.session_id == session_id]

        if not filtered:
            return summary

        # Aggregate totals
        total_response_time = 0.0
        for record in filtered:
            summary.total_requests += 1
            summary.total_input_tokens += record.input_tokens
            summary.total_output_tokens += record.output_tokens
            summary.total_tokens += record.total_tokens
            summary.total_cost += record.cost
            total_response_time += record.response_time

        summary.average_response_time = total_response_time / len(filtered)

        # Model breakdown
        for record in filtered:
            if record.model not in summary.model_breakdown:
                summary.model_breakdown[record.model] = {
                    "requests": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                }
            breakdown = summary.model_breakdown[record.model]
            breakdown["requests"] += 1
            breakdown["input_tokens"] += record.input_tokens
            breakdown["output_tokens"] += record.output_tokens
            breakdown["total_tokens"] += record.total_tokens
            breakdown["cost"] += record.cost

        # Provider breakdown
        for record in filtered:
            if record.provider not in summary.provider_breakdown:
                summary.provider_breakdown[record.provider] = {
                    "requests": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                }
            breakdown = summary.provider_breakdown[record.provider]
            breakdown["requests"] += 1
            breakdown["input_tokens"] += record.input_tokens
            breakdown["output_tokens"] += record.output_tokens
            breakdown["total_tokens"] += record.total_tokens
            breakdown["cost"] += record.cost

        # Task type breakdown
        for record in filtered:
            task = record.task_type or "unknown"
            if task not in summary.task_breakdown:
                summary.task_breakdown[task] = {
                    "requests": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                }
            breakdown = summary.task_breakdown[task]
            breakdown["requests"] += 1
            breakdown["total_tokens"] += record.total_tokens
            breakdown["cost"] += record.cost

        # Daily breakdown
        for record in filtered:
            day_key = time.strftime("%Y-%m-%d", time.localtime(record.timestamp))
            if day_key not in summary.daily_breakdown:
                summary.daily_breakdown[day_key] = {
                    "requests": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                }
            breakdown = summary.daily_breakdown[day_key]
            breakdown["requests"] += 1
            breakdown["total_tokens"] += record.total_tokens
            breakdown["cost"] += record.cost

        return summary

    def estimate_cost(
        self,
        model: str,
        estimated_input_tokens: int,
        estimated_output_tokens: int,
    ) -> float:
        """Estimate the cost for a hypothetical API call.

        Useful for cost preview before making a request.

        Args:
            model: The model identifier.
            estimated_input_tokens: Estimated number of input tokens.
            estimated_output_tokens: Estimated number of output tokens.

        Returns:
            The estimated cost in USD.
        """
        return self.calculate_cost(model, estimated_input_tokens, estimated_output_tokens)

    def get_model_cost_comparison(self) -> Dict[str, Dict[str, float]]:
        """Get a cost comparison across all configured models.

        Returns estimated costs for a standard request (1K input + 500 output tokens).

        Returns:
            A dictionary mapping model IDs to cost dictionaries.
        """
        comparison: Dict[str, Dict[str, float]] = {}
        all_models = self.config.list_all_models()

        for provider, models in all_models.items():
            for model in models:
                pricing = self.config.get_pricing(model)
                input_cost = (1000 / 1000.0) * pricing.get("input", 0.0)
                output_cost = (500 / 1000.0) * pricing.get("output", 0.0)
                comparison[model] = {
                    "input_1k": input_cost,
                    "output_500": output_cost,
                    "total": input_cost + output_cost,
                }

        return comparison

    def format_cost(self, cost: float) -> str:
        """Format a cost value as a human-readable string.

        Args:
            cost: The cost in USD.

        Returns:
            A formatted cost string (e.g., "$0.0123" or "$1.23").
        """
        if cost < 0.01:
            return f"${cost:.4f}"
        elif cost < 1.0:
            return f"${cost:.3f}"
        else:
            return f"${cost:.2f}"

    def format_tokens(self, count: int) -> str:
        """Format a token count as a human-readable string.

        Args:
            count: The number of tokens.

        Returns:
            A formatted token string (e.g., "1.2K" or "15.3K").
        """
        if count >= 1_000_000:
            return f"{count / 1_000_000:.1f}M"
        elif count >= 1_000:
            return f"{count / 1_000:.1f}K"
        return str(count)

    def get_total_records(self) -> int:
        """Get the total number of recorded usage entries.

        Returns:
            The count of usage records.
        """
        return len(self.records)

    def clear_records(self) -> None:
        """Remove all usage records."""
        self.records.clear()

"""
CLI entry point and interactive REPL for ChatNexus.

Provides the command-line interface with argparse for argument parsing,
an interactive REPL loop with rich-based colored output, and commands
for managing sessions, templates, models, and configuration.
"""

import argparse
import json
import sys
import time
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme
from rich import box

from chatnexus import __version__
from chatnexus.analytics import Analytics
from chatnexus.config import Config
from chatnexus.models import Message, MessageRole, ModelClient, ModelResponse
from chatnexus.router import SmartRouter
from chatnexus.session import SessionManager
from chatnexus.templates import TemplateManager

# Custom color theme for terminal output
CUSTOM_THEME = Theme({
    "title": "bold cyan",
    "subtitle": "dim cyan",
    "prompt": "bold green",
    "user": "bold yellow",
    "assistant": "bold blue",
    "system": "bold magenta",
    "error": "bold red",
    "warning": "bold yellow",
    "info": "bold green",
    "success": "bold green",
    "muted": "dim",
    "highlight": "bold white on blue",
    "border": "cyan",
    "cost": "bold magenta",
    "token": "bold green",
    "model": "bold cyan",
    "routing": "bold yellow",
})

# Welcome banner
BANNER = r"""
[title]╔══════════════════════════════════════════════════════╗
║                                                          ║
║   [bold cyan]C[/bold cyan][bold green]h[/bold green][bold yellow]a[/bold yellow][bold red]t[/bold red][bold magenta]N[/bold magenta][bold blue]e[/bold blue][bold cyan]x[/bold cyan][bold green]u[/bold green][bold yellow]s[/bold yellow] [subtitle]v{version}[/subtitle]                    ║
║                                                          ║
║   [dim]Lightweight AI Multi-Model Conversation Manager[/dim]     ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
"""


class ChatNexusREPL:
    """Interactive REPL (Read-Eval-Print Loop) for ChatNexus.

    Provides a rich terminal interface for interacting with AI models,
    managing sessions, using templates, and viewing analytics.

    Attributes:
        console: The Rich console instance for colored output.
        config: The ChatNexus configuration.
        client: The model client for API calls.
        router: The smart routing engine.
        session_manager: The session manager.
        template_manager: The template manager.
        analytics: The analytics engine.
        current_model: The currently selected model override.
        streaming: Whether streaming output is enabled.
        running: Whether the REPL is active.
    """

    # REPL command prefixes
    COMMAND_PREFIX = "/"

    def __init__(
        self,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        session_id: Optional[str] = None,
        streaming: bool = True,
    ) -> None:
        """Initialize the ChatNexus REPL.

        Args:
            model: Optional model override for all requests.
            system_prompt: Optional custom system prompt.
            session_id: Optional session ID to resume.
            streaming: Whether to enable streaming output.
        """
        self.console = Console(theme=CUSTOM_THEME)
        self.config = Config()
        self.client = ModelClient(self.config)
        self.router = SmartRouter(self.config, self.client.registry)
        self.session_manager = SessionManager(self.config)
        self.template_manager = TemplateManager(self.config)
        self.analytics = Analytics(self.config)

        self.current_model: Optional[str] = model
        self.streaming = streaming
        self.running = True

        # Resume session if specified
        if session_id:
            try:
                self.session_manager.load_session(session_id)
                self.console.print(f"[success]Resumed session: {session_id}[/success]")
            except (FileNotFoundError, RuntimeError) as e:
                self.console.print(f"[warning]Could not load session: {e}[/warning]")

        # Set system prompt if specified
        if system_prompt:
            session = self.session_manager.ensure_session(model=model or "")
            session.system_prompt = system_prompt

    def start(self) -> None:
        """Start the interactive REPL loop."""
        self.console.print(BANNER.format(version=__version__))
        self._print_help()

        # Ensure there is an active session
        self.session_manager.ensure_session(model=self.current_model or self.config.get("default_model", "gpt-4o-mini"))

        while self.running:
            try:
                self._read_eval_print()
            except KeyboardInterrupt:
                self.console.print("\n[dim]Use /quit or /exit to exit.[/dim]")
            except EOFError:
                self.console.print("\n[info]Goodbye![/info]")
                break

    def _read_eval_print(self) -> None:
        """Read user input, process it, and print the result."""
        session = self.session_manager.get_current_session()
        session_id = session.session_id if session else ""
        model_display = self.current_model or self.config.get("default_model", "gpt-4o-mini")

        # Show prompt with session info
        prompt_text = Text()
        prompt_text.append(f"[{session_id}] ", style="muted")
        prompt_text.append(f"({model_display}) ", style="model")
        prompt_text.append("> ", style="prompt")

        user_input = self.console.input(prompt_text).strip()

        if not user_input:
            return

        # Handle REPL commands
        if user_input.startswith(self.COMMAND_PREFIX):
            self._handle_command(user_input)
            return

        # Send message to AI
        self._send_message(user_input)

    def _send_message(self, user_input: str) -> None:
        """Send a user message to the AI model and display the response.

        Handles routing, API calls, streaming output, and session persistence.

        Args:
            user_input: The user's message text.
        """
        session = self.session_manager.ensure_session(
            model=self.current_model or self.config.get("default_model", "gpt-4o-mini")
        )

        # Add user message to session
        session.add_user_message(user_input)

        # Route to optimal model
        decision = self.router.route(user_input, preferred_model=self.current_model)

        # Display routing info if not manual
        if decision.task_type != "manual" and self.config.is_routing_enabled():
            task_desc = self.router.get_task_description(decision.task_type)
            self.console.print(
                f"  [dim][routing]Route: {task_desc} -> {decision.model} "
                f"(confidence: {decision.confidence:.0%})[/routing][/dim]"
            )

        # Get context messages
        context = session.get_context_messages()

        try:
            if self.streaming:
                self._stream_response(context, decision, session)
            else:
                self._sync_response(context, decision, session)
        except ValueError as e:
            self.console.print(f"[error]Error: {e}[/error]")
        except Exception as e:
            self.console.print(f"[error]Request failed: {e}[/error]")

        # Save session
        try:
            self.session_manager.save_session(session)
        except RuntimeError as e:
            self.console.print(f"[warning]Failed to save session: {e}[/warning]")

    def _stream_response(
        self,
        messages: List[Message],
        decision: Any,
        session: Any,
    ) -> None:
        """Handle streaming response from the AI model.

        Args:
            messages: The conversation context messages.
            decision: The routing decision.
            session: The current session.
        """
        start_time = time.time()
        full_response = ""
        last_usage: Optional[Dict[str, Any]] = None

        self.console.print()  # Empty line before response

        try:
            for chunk, usage in self.client.chat_stream(
                messages=messages,
                model=decision.model,
            ):
                if chunk:
                    self.console.print(chunk, end="", style="assistant")
                    full_response += chunk
                if usage:
                    last_usage = usage
        except Exception as e:
            self.console.print(f"\n[error]Stream error: {e}[/error]")
            return

        self.console.print()  # Newline after response

        elapsed = time.time() - start_time

        # Add assistant message to session
        session.add_assistant_message(
            content=full_response,
            model=decision.model,
        )

        # Record usage
        input_tokens = 0
        output_tokens = 0
        if last_usage:
            input_tokens = last_usage.get("prompt_tokens", 0) or last_usage.get("input_tokens", 0)
            output_tokens = last_usage.get("completion_tokens", 0) or last_usage.get("output_tokens", 0)

        self.analytics.record_usage(
            model=decision.model,
            provider=decision.provider,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            session_id=session.session_id,
            task_type=decision.task_type,
            response_time=elapsed,
        )

        # Display usage stats
        self._display_usage_stats(decision.model, input_tokens, output_tokens, elapsed)

    def _sync_response(
        self,
        messages: List[Message],
        decision: Any,
        session: Any,
    ) -> None:
        """Handle synchronous (non-streaming) response from the AI model.

        Args:
            messages: The conversation context messages.
            decision: The routing decision.
            session: The current session.
        """
        start_time = time.time()

        response: ModelResponse = self.client.chat(
            messages=messages,
            model=decision.model,
        )

        elapsed = time.time() - start_time

        # Display response with markdown rendering
        self.console.print()
        self.console.print(Panel(
            Markdown(response.content),
            border_style="border",
            title=f"[model]{response.model}[/model]",
            subtitle=f"[dim]{elapsed:.2f}s[/dim]",
        ))

        # Add assistant message to session
        session.add_assistant_message(
            content=response.content,
            model=response.model,
            token_count=response.total_tokens,
        )

        # Record usage
        self.analytics.record_usage(
            model=response.model,
            provider=response.provider,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            session_id=session.session_id,
            task_type=decision.task_type,
            response_time=elapsed,
        )

        # Display usage stats
        self._display_usage_stats(
            response.model, response.input_tokens, response.output_tokens, elapsed
        )

    def _display_usage_stats(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        elapsed: float,
    ) -> None:
        """Display token usage and cost statistics after a response.

        Args:
            model: The model identifier.
            input_tokens: Number of input tokens.
            output_tokens: Number of output tokens.
            elapsed: Response time in seconds.
        """
        cost = self.analytics.calculate_cost(model, input_tokens, output_tokens)
        total_tokens = input_tokens + output_tokens

        stats_text = (
            f"  [dim]|[/dim] "
            f"[token]Tokens:[/token] {self.analytics.format_tokens(total_tokens)} "
            f"({self.analytics.format_tokens(input_tokens)}in/{self.analytics.format_tokens(output_tokens)}out) "
            f"[dim]|[/dim] "
            f"[cost]Cost:[/cost] {self.analytics.format_cost(cost)} "
            f"[dim]|[/dim] "
            f"[dim]Time: {elapsed:.2f}s[/dim] "
            f"[dim]|[/dim]"
        )
        self.console.print(stats_text)

    def _handle_command(self, command: str) -> None:
        """Handle REPL slash commands.

        Args:
            command: The command string including the / prefix.
        """
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        commands = {
            "/help": self._cmd_help,
            "/quit": self._cmd_quit,
            "/exit": self._cmd_quit,
            "/clear": self._cmd_clear,
            "/model": self._cmd_model,
            "/session": self._cmd_session,
            "/new": self._cmd_new_session,
            "/save": self._cmd_save,
            "/sessions": self._cmd_list_sessions,
            "/templates": self._cmd_templates,
            "/use": self._cmd_use_template,
            "/models": self._cmd_models,
            "/stats": self._cmd_stats,
            "/cost": self._cmd_cost,
            "/config": self._cmd_config,
            "/system": self._cmd_system,
            "/history": self._cmd_history,
            "/title": self._cmd_title,
            "/stream": self._cmd_stream,
            "/route": self._cmd_route,
            "/info": self._cmd_info,
        }

        handler = commands.get(cmd)
        if handler:
            handler(args)
        else:
            self.console.print(f"[error]Unknown command: {cmd}. Type /help for available commands.[/error]")

    def _cmd_help(self, args: str) -> None:
        """Display help information for all available commands."""
        help_table = Table(
            title="[title]Available Commands[/title]",
            box=box.ROUNDED,
            border_style="border",
            show_header=True,
            header_style="bold cyan",
        )
        help_table.add_column("Command", style="prompt", min_width=15)
        help_table.add_column("Description", style="white", min_width=50)
        help_table.add_column("Usage", style="muted", min_width=30)

        commands = [
            ("/help", "Show this help message", "/help"),
            ("/quit, /exit", "Exit ChatNexus", "/quit"),
            ("/clear", "Clear the terminal screen", "/clear"),
            ("/model", "Switch or view current model", "/model [model_id]"),
            ("/models", "List all available models", "/models"),
            ("/new", "Create a new session", "/new [title]"),
            ("/session", "Show current session info", "/session"),
            ("/sessions", "List all saved sessions", "/sessions"),
            ("/save", "Save current session", "/save"),
            ("/title", "Set session title", "/title <title>"),
            ("/history", "Show conversation history", "/history [count]"),
            ("/templates", "List available templates", "/templates [category]"),
            ("/use", "Use a prompt template", "/use <template_key>"),
            ("/stats", "Show usage statistics", "/stats"),
            ("/cost", "Show cost comparison", "/cost"),
            ("/config", "View or set configuration", "/config [key] [value]"),
            ("/system", "Set system prompt", "/system <prompt>"),
            ("/stream", "Toggle streaming mode", "/stream [on|off]"),
            ("/route", "Show routing rules", "/route"),
            ("/info", "Show system information", "/info"),
        ]

        for cmd, desc, usage in commands:
            help_table.add_row(cmd, desc, usage)

        self.console.print(help_table)

    def _print_help(self) -> None:
        """Print a brief welcome help message."""
        self.console.print(
            "[dim]Type /help for available commands. "
            "Just type your message to start chatting.[/dim]\n"
        )

    def _cmd_quit(self, args: str) -> None:
        """Exit the REPL."""
        # Save current session before quitting
        session = self.session_manager.get_current_session()
        if session:
            try:
                self.session_manager.save_session(session)
            except RuntimeError:
                pass
        self.console.print("[info]Goodbye! Session saved.[/info]")
        self.running = False

    def _cmd_clear(self, args: str) -> None:
        """Clear the terminal screen."""
        self.console.clear()
        self.console.print(BANNER.format(version=__version__))

    def _cmd_model(self, args: str) -> None:
        """Switch the current model or display the current one.

        Args:
            args: Optional model ID to switch to.
        """
        if not args:
            current = self.current_model or self.config.get("default_model", "gpt-4o-mini")
            info = self.client.registry.get(current)
            provider = self.client.registry.get_provider(current) or "unknown"
            self.console.print(
                f"  [model]Current model:[/model] {current}\n"
                f"  [dim]Provider:[/dim] {provider}\n"
                f"  [dim]Display name:[/dim] {info.display_name if info else 'Unknown'}"
            )
            return

        model_id = args.strip()
        if not self.client.registry.has_model(model_id):
            self.console.print(f"[error]Unknown model: '{model_id}'[/error]")
            self.console.print("[dim]Use /models to see available models.[/dim]")
            return

        provider = self.client.registry.get_provider(model_id)
        if provider and not self.config.get_api_key(provider):
            self.console.print(
                f"[warning]Model '{model_id}' is available but no API key is configured "
                f"for provider '{provider}'.[/warning]"
            )
            self.console.print(
                f"[dim]Set it with: chatnexus config set providers.{provider}.api_key YOUR_KEY[/dim]"
            )
            return

        self.current_model = model_id
        session = self.session_manager.get_current_session()
        if session:
            session.model = model_id

        info = self.client.registry.get(model_id)
        self.console.print(f"[success]Switched to model: {model_id} ({info.display_name if info else ''})[/success]")

    def _cmd_models(self, args: str) -> None:
        """List all available models grouped by provider."""
        table = Table(
            title="[title]Available Models[/title]",
            box=box.ROUNDED,
            border_style="border",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Model ID", style="model", min_width=30)
        table.add_column("Provider", style="white", min_width=12)
        table.add_column("Display Name", style="white", min_width=20)
        table.add_column("Context", style="muted", min_width=10)
        table.add_column("Streaming", style="muted", min_width=10)
        table.add_column("API Key", style="muted", min_width=10)

        for model_info in self.client.registry.list_models():
            provider = model_info.provider
            has_key = bool(self.config.get_api_key(provider))
            key_status = "[green]Yes[/green]" if has_key else "[red]No[/red]"
            streaming = "[green]Yes[/green]" if model_info.supports_streaming else "[red]No[/red]"
            context = f"{model_info.max_context // 1000}K"

            table.add_row(
                model_info.model_id,
                provider,
                model_info.display_name,
                context,
                streaming,
                key_status,
            )

        self.console.print(table)

    def _cmd_new_session(self, args: str) -> None:
        """Create a new session.

        Args:
            args: Optional title for the new session.
        """
        title = args.strip() if args.strip() else "New Session"
        model = self.current_model or self.config.get("default_model", "gpt-4o-mini")
        session = self.session_manager.create_session(title=title, model=model)
        self.console.print(f"[success]New session created: {session.session_id} - {title}[/success]")

    def _cmd_session(self, args: str) -> None:
        """Display information about the current session."""
        session = self.session_manager.get_current_session()
        if not session:
            self.console.print("[warning]No active session.[/warning]")
            return

        created = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(session.created_at))
        updated = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(session.updated_at))

        self.console.print(Panel(
            f"  [model]Session ID:[/model]     {session.session_id}\n"
            f"  [title]Title:[/title]          {session.title}\n"
            f"  [model]Model:[/model]          {session.model or 'Default'}\n"
            f"  [info]Messages:[/info]        {session.get_message_count()}\n"
            f"  [dim]Created:[/dim]         {created}\n"
            f"  [dim]Updated:[/dim]         {updated}\n"
            f"  [dim]System Prompt:[/dim]   {session.system_prompt[:80]}{'...' if len(session.system_prompt) > 80 else ''}",
            title="[title]Current Session[/title]",
            border_style="border",
        ))

    def _cmd_save(self, args: str) -> None:
        """Save the current session to disk."""
        session = self.session_manager.get_current_session()
        if not session:
            self.console.print("[warning]No active session to save.[/warning]")
            return
        try:
            self.session_manager.save_session(session)
            self.console.print(f"[success]Session saved: {session.session_id}[/success]")
        except RuntimeError as e:
            self.console.print(f"[error]Failed to save session: {e}[/error]")

    def _cmd_list_sessions(self, args: str) -> None:
        """List all saved sessions."""
        sessions = self.session_manager.list_sessions()

        if not sessions:
            self.console.print("[muted]No saved sessions found.[/muted]")
            return

        table = Table(
            title="[title]Saved Sessions[/title]",
            box=box.ROUNDED,
            border_style="border",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("ID", style="model", min_width=10)
        table.add_column("Title", style="white", min_width=25)
        table.add_column("Model", style="muted", min_width=20)
        table.add_column("Messages", style="muted", min_width=10)
        table.add_column("Last Updated", style="muted", min_width=20)

        for s in sessions:
            updated = time.strftime("%Y-%m-%d %H:%M", time.localtime(s.get("updated_at", 0)))
            table.add_row(
                s["session_id"],
                s["title"],
                s.get("model", ""),
                str(s.get("message_count", 0)),
                updated,
            )

        self.console.print(table)

    def _cmd_templates(self, args: str) -> None:
        """List available prompt templates.

        Args:
            args: Optional category filter.
        """
        category = args.strip() if args.strip() else None
        templates = self.template_manager.list_templates(category=category)

        if not templates:
            self.console.print("[muted]No templates found.[/muted]")
            return

        table = Table(
            title="[title]Prompt Templates[/title]",
            box=box.ROUNDED,
            border_style="border",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Key", style="prompt", min_width=20)
        table.add_column("Name", style="white", min_width=20)
        table.add_column("Category", style="muted", min_width=12)
        table.add_column("Variables", style="muted", min_width=30)
        table.add_column("Description", style="muted", min_width=40)

        # Get the key for each template by searching the registry
        for key, tmpl in self.template_manager._templates.items():
            if category and tmpl.category != category:
                continue
            vars_str = ", ".join(f"{{{{{v}}}}}" for v in tmpl.variables) if tmpl.variables else "-"
            table.add_row(
                key,
                tmpl.name,
                tmpl.category,
                vars_str,
                tmpl.description,
            )

        self.console.print(table)

    def _cmd_use_template(self, args: str) -> None:
        """Use a prompt template.

        Args:
            args: The template key.
        """
        if not args.strip():
            self.console.print("[error]Usage: /use <template_key>[/error]")
            self.console.print("[dim]Use /templates to see available templates.[/dim]")
            return

        key = args.strip().split()[0]
        template = self.template_manager.get(key)

        if not template:
            self.console.print(f"[error]Template '{key}' not found.[/error]")
            return

        # Display template info
        self.console.print(f"\n[title]Template: {template.name}[/title]")
        self.console.print(f"[dim]{template.description}[/dim]\n")

        # Collect variable values
        variables: Dict[str, str] = {}
        for var in template.variables:
            value = self.console.input(f"  [prompt]{var}[/prompt]: ").strip()
            variables[var] = value

        # Render and send
        try:
            prompt = self.template_manager.use(key, variables)
            self.console.print(f"\n[dim]--- Rendered Prompt ---[/dim]")
            self.console.print(f"[white]{prompt}[/white]")
            self.console.print(f"[dim]--- End Prompt ---[/dim]\n")
            self._send_message(prompt)
        except ValueError as e:
            self.console.print(f"[error]{e}[/error]")

    def _cmd_stats(self, args: str) -> None:
        """Display usage statistics."""
        summary = self.analytics.get_summary()

        if summary.total_requests == 0:
            self.console.print("[muted]No usage data yet. Start chatting to see statistics.[/muted]")
            return

        self.console.print(Panel(
            f"  [info]Total Requests:[/info]     {summary.total_requests}\n"
            f"  [token]Total Tokens:[/token]     {self.analytics.format_tokens(summary.total_tokens)}\n"
            f"  [dim]  Input:[/dim]            {self.analytics.format_tokens(summary.total_input_tokens)}\n"
            f"  [dim]  Output:[/dim]           {self.analytics.format_tokens(summary.total_output_tokens)}\n"
            f"  [cost]Total Cost:[/cost]       {self.analytics.format_cost(summary.total_cost)}\n"
            f"  [dim]Avg Response Time:[/dim]  {summary.average_response_time:.2f}s",
            title="[title]Usage Statistics[/title]",
            border_style="border",
        ))

        # Model breakdown table
        if summary.model_breakdown:
            table = Table(
                title="[subtitle]Model Breakdown[/subtitle]",
                box=box.SIMPLE,
                border_style="border",
            )
            table.add_column("Model", style="model", min_width=25)
            table.add_column("Requests", style="white", min_width=10)
            table.add_column("Tokens", style="token", min_width=12)
            table.add_column("Cost", style="cost", min_width=10)

            for model, data in sorted(summary.model_breakdown.items(), key=lambda x: x[1]["cost"], reverse=True):
                table.add_row(
                    model,
                    str(data["requests"]),
                    self.analytics.format_tokens(data["total_tokens"]),
                    self.analytics.format_cost(data["cost"]),
                )

            self.console.print(table)

    def _cmd_cost(self, args: str) -> None:
        """Display cost comparison across models."""
        comparison = self.analytics.get_model_cost_comparison()

        if not comparison:
            self.console.print("[muted]No models configured.[/muted]")
            return

        table = Table(
            title="[title]Cost Comparison (1K input + 500 output tokens)[/title]",
            box=box.ROUNDED,
            border_style="border",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Model", style="model", min_width=30)
        table.add_column("Input Cost", style="white", min_width=12)
        table.add_column("Output Cost", style="white", min_width=12)
        table.add_column("Total", style="cost", min_width=12)

        for model, costs in sorted(comparison.items(), key=lambda x: x[1]["total"]):
            table.add_row(
                model,
                self.analytics.format_cost(costs["input_1k"]),
                self.analytics.format_cost(costs["output_500"]),
                self.analytics.format_cost(costs["total"]),
            )

        self.console.print(table)

    def _cmd_config(self, args: str) -> None:
        """View or set configuration values.

        Args:
            args: Either empty (show all), a key (show value), or key + value (set value).
        """
        parts = args.strip().split(maxsplit=1) if args.strip() else []

        if not parts:
            # Show all configuration
            config_str = json.dumps(self.config.data, indent=2, ensure_ascii=False)
            self.console.print(Panel(
                config_str,
                title="[title]Configuration[/title]",
                border_style="border",
            ))
        elif len(parts) == 1:
            # Show specific key
            key = parts[0]
            value = self.config.get(key)
            if value is None:
                self.console.print(f"[warning]Key '{key}' not found.[/warning]")
            else:
                if isinstance(value, (dict, list)):
                    value_str = json.dumps(value, indent=2, ensure_ascii=False)
                else:
                    value_str = str(value)
                self.console.print(f"  [model]{key}[/model] = {value_str}")
        elif len(parts) == 2:
            # Set value
            key = parts[0]
            value = parts[1]

            # Try to parse as JSON for complex types
            try:
                parsed_value = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                parsed_value = value

            self.config.set(key, parsed_value)
            self.config.save()
            self.console.print(f"[success]Set {key} = {parsed_value}[/success]")

    def _cmd_system(self, args: str) -> None:
        """Set the system prompt for the current session.

        Args:
            args: The new system prompt text.
        """
        if not args.strip():
            session = self.session_manager.get_current_session()
            if session:
                self.console.print(f"  [system]Current system prompt:[/system] {session.system_prompt}")
            else:
                self.console.print("[warning]No active session.[/warning]")
            return

        session = self.session_manager.ensure_session()
        session.system_prompt = args.strip()
        self.console.print("[success]System prompt updated.[/success]")

    def _cmd_history(self, args: str) -> None:
        """Display conversation history.

        Args:
            args: Optional number of recent messages to show.
        """
        session = self.session_manager.get_current_session()
        if not session or not session.messages:
            self.console.print("[muted]No conversation history.[/muted]")
            return

        count = int(args.strip()) if args.strip().isdigit() else 20
        messages = session.messages[-count:]

        for msg in messages:
            role_style = {
                "user": "user",
                "assistant": "assistant",
                "system": "system",
            }.get(msg.role, "white")

            prefix = {
                "user": "You",
                "assistant": "AI",
                "system": "System",
            }.get(msg.role, msg.role)

            content_preview = msg.content[:200] + ("..." if len(msg.content) > 200 else "")
            self.console.print(f"  [{role_style}]{prefix}:[/{role_style}] {content_preview}")

    def _cmd_title(self, args: str) -> None:
        """Set the title of the current session.

        Args:
            args: The new session title.
        """
        if not args.strip():
            self.console.print("[error]Usage: /title <new_title>[/error]")
            return

        session = self.session_manager.get_current_session()
        if not session:
            self.console.print("[warning]No active session.[/warning]")
            return

        session.set_title(args.strip())
        self.console.print(f"[success]Session title set to: {args.strip()}[/success]")

    def _cmd_stream(self, args: str) -> None:
        """Toggle streaming mode.

        Args:
            args: Optional 'on' or 'off' to explicitly set.
        """
        if args.strip().lower() in ("on", "true", "1"):
            self.streaming = True
        elif args.strip().lower() in ("off", "false", "0"):
            self.streaming = False
        else:
            self.streaming = not self.streaming

        status = "[green]ON[/green]" if self.streaming else "[red]OFF[/red]"
        self.console.print(f"  Streaming mode: {status}")

    def _cmd_route(self, args: str) -> None:
        """Display current routing rules."""
        rules = self.router.list_routing_rules()
        enabled = self.config.is_routing_enabled()
        status = "[green]Enabled[/green]" if enabled else "[red]Disabled[/red]"

        self.console.print(f"  Intelligent Routing: {status}\n")

        table = Table(
            box=box.SIMPLE,
            border_style="border",
        )
        table.add_column("Task Type", style="routing", min_width=20)
        table.add_column("Description", style="white", min_width=25)
        table.add_column("Model", style="model", min_width=30)

        for task_type, model in rules.items():
            description = self.router.get_task_description(task_type)
            table.add_row(task_type, description, model)

        self.console.print(table)

    def _cmd_info(self, args: str) -> None:
        """Display system information."""
        config_path = str(self.config.config_file)
        sessions_path = str(self.config.sessions_dir)
        session_count = self.session_manager.get_total_session_count()
        providers = self.config.list_providers()

        # Count configured providers (those with API keys)
        configured_providers = [p for p in providers if self.config.get_api_key(p)]

        self.console.print(Panel(
            f"  [title]ChatNexus[/title] [subtitle]v{__version__}[/subtitle]\n"
            f"  [dim]Config:[/dim]           {config_path}\n"
            f"  [dim]Sessions dir:[/dim]     {sessions_path}\n"
            f"  [dim]Saved sessions:[/dim]   {session_count}\n"
            f"  [dim]Providers:[/dim]        {', '.join(providers)}\n"
            f"  [dim]Configured:[/dim]       {', '.join(configured_providers) or 'None'}\n"
            f"  [dim]Default model:[/dim]    {self.config.get('default_model', 'N/A')}\n"
            f"  [dim]Streaming:[/dim]        {'ON' if self.streaming else 'OFF'}\n"
            f"  [dim]Routing:[/dim]          {'ON' if self.config.is_routing_enabled() else 'OFF'}",
            title="[title]System Information[/title]",
            border_style="border",
        ))


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser with all supported commands and options.

    Returns:
        A configured argparse.ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="chatnexus",
        description="ChatNexus - Lightweight Terminal AI Multi-Model Conversation Manager & Smart Routing Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  chatnexus                          Start interactive REPL
  chatnexus -m gpt-4o               Start with specific model
  chatnexus -s abc123                Resume a specific session
  chatnexus ask "Hello, how are you?"  Send a single message
  chatnexus models                   List available models
  chatnexus config set providers.openai.api_key sk-xxx  Set config
  chatnexus sessions                 List saved sessions
  chatnexus stats                    Show usage statistics
        """,
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"ChatNexus v{__version__}",
    )

    parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="Specify the AI model to use (e.g., gpt-4o, claude-sonnet-4-20250514)",
    )

    parser.add_argument(
        "-s", "--session",
        type=str,
        default=None,
        help="Resume a specific session by ID",
    )

    parser.add_argument(
        "--system-prompt",
        type=str,
        default=None,
        help="Set a custom system prompt",
    )

    parser.add_argument(
        "--no-stream",
        action="store_true",
        default=False,
        help="Disable streaming output",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # 'ask' command - send a single message
    ask_parser = subparsers.add_parser("ask", help="Send a single message and get a response")
    ask_parser.add_argument("message", type=str, help="The message to send")

    # 'models' command - list available models
    subparsers.add_parser("models", help="List all available AI models")

    # 'sessions' command - manage sessions
    sessions_parser = subparsers.add_parser("sessions", help="Manage conversation sessions")
    sessions_parser.add_argument(
        "--list", "-l",
        action="store_true",
        default=True,
        help="List all sessions",
    )
    sessions_parser.add_argument(
        "--delete", "-d",
        type=str,
        default=None,
        help="Delete a session by ID",
    )
    sessions_parser.add_argument(
        "--search",
        type=str,
        default=None,
        help="Search sessions by keyword",
    )

    # 'templates' command - manage templates
    templates_parser = subparsers.add_parser("templates", help="Manage prompt templates")
    templates_parser.add_argument(
        "--list", "-l",
        action="store_true",
        default=True,
        help="List all templates",
    )
    templates_parser.add_argument(
        "--category", "-c",
        type=str,
        default=None,
        help="Filter by category",
    )

    # 'config' command - manage configuration
    config_parser = subparsers.add_parser("config", help="Manage configuration")
    config_parser.add_argument(
        "action",
        type=str,
        nargs="?",
        default="show",
        choices=["show", "set", "get", "path"],
        help="Config action: show, set, get, path",
    )
    config_parser.add_argument(
        "key",
        type=str,
        nargs="?",
        default=None,
        help="Configuration key (e.g., providers.openai.api_key)",
    )
    config_parser.add_argument(
        "value",
        type=str,
        nargs="?",
        default=None,
        help="Configuration value to set",
    )

    # 'stats' command - show usage statistics
    subparsers.add_parser("stats", help="Show token usage and cost statistics")

    # 'cost' command - show cost comparison
    subparsers.add_parser("cost", help="Show cost comparison across models")

    # 'route' command - show routing rules
    subparsers.add_parser("route", help="Show intelligent routing rules")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point for the ChatNexus CLI.

    Parses command-line arguments and dispatches to the appropriate handler.

    Args:
        argv: Optional list of command-line arguments. Defaults to sys.argv[1:].

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    console = Console(theme=CUSTOM_THEME)

    try:
        if args.command == "models":
            _cmd_models(console)

        elif args.command == "sessions":
            _cmd_sessions(console, args)

        elif args.command == "templates":
            _cmd_templates(console, args)

        elif args.command == "config":
            _cmd_config(console, args)

        elif args.command == "stats":
            _cmd_stats(console)

        elif args.command == "cost":
            _cmd_cost(console)

        elif args.command == "route":
            _cmd_route(console)

        elif args.command == "ask":
            _cmd_ask(console, args)

        else:
            # Start interactive REPL
            repl = ChatNexusREPL(
                model=args.model,
                system_prompt=args.system_prompt,
                session_id=args.session,
                streaming=not args.no_stream,
            )
            repl.start()

    except KeyboardInterrupt:
        console.print("\n[info]Interrupted. Goodbye![/info]")
        return 0
    except Exception as e:
        console.print(f"[error]Fatal error: {e}[/error]")
        return 1

    return 0


# --- Non-REPL command handlers ---

def _cmd_models(console: Console) -> None:
    """Handle the 'models' CLI command.

    Args:
        console: The Rich console instance.
    """
    config = Config()
    client = ModelClient(config)

    table = Table(
        title="[title]Available Models[/title]",
        box=box.ROUNDED,
        border_style="border",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Model ID", style="model", min_width=30)
    table.add_column("Provider", min_width=12)
    table.add_column("Display Name", min_width=20)
    table.add_column("Context", min_width=10)
    table.add_column("API Key", min_width=10)

    for model_info in client.registry.list_models():
        provider = model_info.provider
        has_key = bool(config.get_api_key(provider))
        key_status = "[green]Configured[/green]" if has_key else "[red]Missing[/red]"
        context = f"{model_info.max_context // 1000}K"

        table.add_row(
            model_info.model_id,
            provider,
            model_info.display_name,
            context,
            key_status,
        )

    console.print(table)


def _cmd_sessions(console: Console, args: argparse.Namespace) -> None:
    """Handle the 'sessions' CLI command.

    Args:
        console: The Rich console instance.
        args: Parsed command-line arguments.
    """
    config = Config()
    manager = SessionManager(config)

    if args.delete:
        success = manager.delete_session(args.delete)
        if success:
            console.print(f"[success]Session '{args.delete}' deleted.[/success]")
        else:
            console.print(f"[error]Session '{args.delete}' not found.[/error]")
        return

    if args.search:
        sessions = manager.search_sessions(args.search)
        if not sessions:
            console.print(f"[muted]No sessions matching '{args.search}'.[/muted]")
            return
    else:
        sessions = manager.list_sessions()

    if not sessions:
        console.print("[muted]No saved sessions.[/muted]")
        return

    table = Table(
        title="[title]Saved Sessions[/title]",
        box=box.ROUNDED,
        border_style="border",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("ID", style="model", min_width=10)
    table.add_column("Title", min_width=25)
    table.add_column("Model", min_width=20)
    table.add_column("Messages", min_width=10)
    table.add_column("Last Updated", min_width=20)

    for s in sessions:
        updated = time.strftime("%Y-%m-%d %H:%M", time.localtime(s.get("updated_at", 0)))
        table.add_row(
            s["session_id"],
            s["title"],
            s.get("model", ""),
            str(s.get("message_count", 0)),
            updated,
        )

    console.print(table)


def _cmd_templates(console: Console, args: argparse.Namespace) -> None:
    """Handle the 'templates' CLI command.

    Args:
        console: The Rich console instance.
        args: Parsed command-line arguments.
    """
    config = Config()
    manager = TemplateManager(config)
    templates = manager.list_templates(category=args.category)

    if not templates:
        console.print("[muted]No templates found.[/muted]")
        return

    table = Table(
        title="[title]Prompt Templates[/title]",
        box=box.ROUNDED,
        border_style="border",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Key", style="prompt", min_width=20)
    table.add_column("Name", min_width=20)
    table.add_column("Category", min_width=12)
    table.add_column("Variables", min_width=30)
    table.add_column("Description", min_width=40)

    for key, tmpl in manager._templates.items():
        if args.category and tmpl.category != args.category:
            continue
        vars_str = ", ".join(f"{{{{{v}}}}}" for v in tmpl.variables) if tmpl.variables else "-"
        table.add_row(key, tmpl.name, tmpl.category, vars_str, tmpl.description)

    console.print(table)


def _cmd_config(console: Console, args: argparse.Namespace) -> None:
    """Handle the 'config' CLI command.

    Args:
        console: The Rich console instance.
        args: Parsed command-line arguments.
    """
    config = Config()

    if args.action == "path":
        console.print(str(config.config_file))
        return

    if args.action == "show":
        config_str = json.dumps(config.data, indent=2, ensure_ascii=False)
        console.print(Panel(config_str, title="[title]Configuration[/title]", border_style="border"))
        return

    if args.action == "get":
        if not args.key:
            console.print("[error]Please specify a configuration key.[/error]")
            return
        value = config.get(args.key)
        if value is None:
            console.print(f"[warning]Key '{args.key}' not found.[/warning]")
        else:
            if isinstance(value, (dict, list)):
                console.print(json.dumps(value, indent=2, ensure_ascii=False))
            else:
                console.print(str(value))
        return

    if args.action == "set":
        if not args.key or args.value is None:
            console.print("[error]Usage: chatnexus config set <key> <value>[/error]")
            return

        # Try to parse value as JSON
        try:
            parsed_value = json.loads(args.value)
        except (json.JSONDecodeError, ValueError):
            parsed_value = args.value

        config.set(args.key, parsed_value)
        config.save()
        console.print(f"[success]Set {args.key} = {parsed_value}[/success]")
        return


def _cmd_stats(console: Console) -> None:
    """Handle the 'stats' CLI command.

    Args:
        console: The Rich console instance.
    """
    console.print("[muted]Usage statistics are available within the interactive REPL.[/muted]")
    console.print("[dim]Start ChatNexus without a subcommand to enter the REPL, then use /stats.[/dim]")


def _cmd_cost(console: Console) -> None:
    """Handle the 'cost' CLI command.

    Args:
        console: The Rich console instance.
    """
    config = Config()
    analytics = Analytics(config)
    comparison = analytics.get_model_cost_comparison()

    if not comparison:
        console.print("[muted]No models configured.[/muted]")
        return

    table = Table(
        title="[title]Cost Comparison (1K input + 500 output tokens)[/title]",
        box=box.ROUNDED,
        border_style="border",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Model", style="model", min_width=30)
    table.add_column("Input Cost", min_width=12)
    table.add_column("Output Cost", min_width=12)
    table.add_column("Total", style="cost", min_width=12)

    for model, costs in sorted(comparison.items(), key=lambda x: x[1]["total"]):
        table.add_row(
            model,
            analytics.format_cost(costs["input_1k"]),
            analytics.format_cost(costs["output_500"]),
            analytics.format_cost(costs["total"]),
        )

    console.print(table)


def _cmd_route(console: Console) -> None:
    """Handle the 'route' CLI command.

    Args:
        console: The Rich console instance.
    """
    config = Config()
    client = ModelClient(config)
    router = SmartRouter(config, client.registry)

    enabled = config.is_routing_enabled()
    status = "[green]Enabled[/green]" if enabled else "[red]Disabled[/red]"
    console.print(f"  Intelligent Routing: {status}\n")

    rules = router.list_routing_rules()
    table = Table(box=box.SIMPLE, border_style="border")
    table.add_column("Task Type", style="routing", min_width=20)
    table.add_column("Description", min_width=25)
    table.add_column("Model", style="model", min_width=30)

    for task_type, model in rules.items():
        description = router.get_task_description(task_type)
        table.add_row(task_type, description, model)

    console.print(table)


def _cmd_ask(console: Console, args: argparse.Namespace) -> None:
    """Handle the 'ask' CLI command - send a single message.

    Args:
        console: The Rich console instance.
        args: Parsed command-line arguments.
    """
    config = Config()
    client = ModelClient(config)
    router = SmartRouter(config, client.registry)
    analytics = Analytics(config)

    # Route the message
    decision = router.route(args.message, preferred_model=args.model)

    task_desc = router.get_task_description(decision.task_type)
    console.print(f"  [dim]Route: {task_desc} -> {decision.model}[/dim]")

    # Build messages
    messages = [Message(role=MessageRole.USER.value, content=args.message)]

    try:
        start_time = time.time()
        response = client.chat(messages=messages, model=decision.model)
        elapsed = time.time() - start_time

        console.print()
        console.print(Markdown(response.content))
        console.print()

        # Show usage
        cost = analytics.calculate_cost(
            decision.model, response.input_tokens, response.output_tokens
        )
        console.print(
            f"  [dim]|[/dim] "
            f"[token]Tokens:[/token] {analytics.format_tokens(response.total_tokens)} "
            f"[dim]|[/dim] "
            f"[cost]Cost:[/cost] {analytics.format_cost(cost)} "
            f"[dim]|[/dim] "
            f"[dim]Time: {elapsed:.2f}s[/dim] "
            f"[dim]|[/dim]"
        )

    except ValueError as e:
        console.print(f"[error]{e}[/error]")
        return 1
    except Exception as e:
        console.print(f"[error]Request failed: {e}[/error]")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

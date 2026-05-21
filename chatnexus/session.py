"""
Session management module for ChatNexus.

Handles conversation context persistence, session creation/loading/saving,
and cross-session memory. Sessions are stored as JSON files in
~/.chatnexus/sessions/ directory.
"""

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from chatnexus.config import Config
from chatnexus.models import Message, MessageRole


class Session:
    """Represents a single conversation session with persistence support.

    Manages the message history, metadata, and file-based storage for a
    conversation session. Each session is stored as a JSON file.

    Attributes:
        session_id: Unique identifier for the session.
        title: Human-readable session title.
        messages: List of messages in the conversation.
        metadata: Additional session metadata.
        created_at: Unix timestamp of session creation.
        updated_at: Unix timestamp of last update.
        model: The model used for this session.
        system_prompt: The system prompt for this session.
    """

    def __init__(
        self,
        session_id: Optional[str] = None,
        title: str = "New Session",
        model: str = "",
        system_prompt: str = "You are a helpful AI assistant.",
    ) -> None:
        """Initialize a new or existing session.

        Args:
            session_id: Optional existing session ID. If None, a new UUID is generated.
            title: The session title.
            model: The model identifier used in this session.
            system_prompt: The system prompt for the conversation.
        """
        self.session_id: str = session_id or str(uuid.uuid4())[:8]
        self.title: str = title
        self.messages: List[Message] = []
        self.metadata: Dict[str, Any] = {
            "version": "1.0",
            "tags": [],
        }
        self.created_at: float = time.time()
        self.updated_at: float = time.time()
        self.model: str = model
        self.system_prompt: str = system_prompt

    def add_message(self, message: Message) -> None:
        """Add a message to the session history.

        Args:
            message: The Message instance to add.
        """
        self.messages.append(message)
        self.updated_at = time.time()

    def add_user_message(self, content: str) -> Message:
        """Create and add a user message to the session.

        Args:
            content: The text content of the user message.

        Returns:
            The created Message instance.
        """
        message = Message(role=MessageRole.USER.value, content=content)
        self.add_message(message)
        return message

    def add_assistant_message(self, content: str, model: str = "", token_count: Optional[int] = None) -> Message:
        """Create and add an assistant message to the session.

        Args:
            content: The text content of the assistant response.
            model: The model that generated the response.
            token_count: Optional token count for the response.

        Returns:
            The created Message instance.
        """
        message = Message(
            role=MessageRole.ASSISTANT.value,
            content=content,
            model=model or self.model,
            token_count=token_count,
        )
        self.add_message(message)
        return message

    def add_system_message(self, content: str) -> Message:
        """Create and add a system message to the session.

        Args:
            content: The text content of the system message.

        Returns:
            The created Message instance.
        """
        message = Message(role=MessageRole.SYSTEM.value, content=content)
        self.add_message(message)
        return message

    def get_context_messages(self, max_messages: int = 50) -> List[Message]:
        """Get the recent message history for API context.

        Returns the most recent messages up to max_messages, always including
        the system prompt as the first message if set.

        Args:
            max_messages: Maximum number of messages to include.

        Returns:
            A list of Message instances for the conversation context.
        """
        context: List[Message] = []

        # Add system prompt if configured
        if self.system_prompt:
            context.append(Message(role=MessageRole.SYSTEM.value, content=self.system_prompt))

        # Add recent messages (up to max_messages)
        recent = self.messages[-max_messages:]
        context.extend(recent)

        return context

    def get_message_count(self) -> int:
        """Get the total number of messages in the session.

        Returns:
            The count of messages.
        """
        return len(self.messages)

    def clear_messages(self) -> None:
        """Remove all messages from the session while preserving metadata."""
        self.messages.clear()
        self.updated_at = time.time()

    def set_title(self, title: str) -> None:
        """Update the session title.

        Args:
            title: The new title string.
        """
        self.title = title
        self.updated_at = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the session to a dictionary for JSON storage.

        Returns:
            A dictionary containing all session data.
        """
        return {
            "session_id": self.session_id,
            "title": self.title,
            "messages": [msg.to_dict() for msg in self.messages],
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "model": self.model,
            "system_prompt": self.system_prompt,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        """Create a Session instance from a dictionary.

        Args:
            data: A dictionary containing session data.

        Returns:
            A Session instance.
        """
        session = cls(
            session_id=data.get("session_id", ""),
            title=data.get("title", "New Session"),
            model=data.get("model", ""),
            system_prompt=data.get("system_prompt", ""),
        )
        session.metadata = data.get("metadata", {})
        session.created_at = data.get("created_at", time.time())
        session.updated_at = data.get("updated_at", time.time())

        for msg_data in data.get("messages", []):
            session.messages.append(Message.from_dict(msg_data))

        return session


class SessionManager:
    """Manages multiple conversation sessions with file-based persistence.

    Handles creating, loading, saving, listing, and deleting sessions.
    All session files are stored as JSON in the configured sessions directory.

    Attributes:
        config: The ChatNexus configuration instance.
        sessions_dir: Path to the sessions storage directory.
        current_session: The currently active session, if any.
    """

    def __init__(self, config: Config) -> None:
        """Initialize the SessionManager.

        Args:
            config: A Config instance for directory paths.
        """
        self.config = config
        self.sessions_dir: Path = config.sessions_dir
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.current_session: Optional[Session] = None

    def _session_path(self, session_id: str) -> Path:
        """Get the file path for a session.

        Args:
            session_id: The session identifier.

        Returns:
            Path to the session JSON file.
        """
        return self.sessions_dir / f"{session_id}.json"

    def create_session(
        self,
        title: str = "New Session",
        model: str = "",
        system_prompt: str = "You are a helpful AI assistant.",
    ) -> Session:
        """Create a new session and set it as current.

        Args:
            title: The session title.
            model: The model to use.
            system_prompt: The system prompt.

        Returns:
            The newly created Session instance.
        """
        session = Session(title=title, model=model, system_prompt=system_prompt)
        self.current_session = session
        self.save_session(session)
        return session

    def save_session(self, session: Optional[Session] = None) -> None:
        """Save a session to disk.

        Args:
            session: The session to save. If None, saves the current session.

        Raises:
            RuntimeError: If there is no session to save.
        """
        session = session or self.current_session
        if not session:
            raise RuntimeError("No session to save.")

        file_path = self._session_path(session.session_id)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(session.to_dict(), f, indent=2, ensure_ascii=False)
        except IOError as e:
            raise RuntimeError(f"Failed to save session {session.session_id}: {e}")

    def load_session(self, session_id: str) -> Session:
        """Load a session from disk and set it as current.

        Args:
            session_id: The session identifier to load.

        Returns:
            The loaded Session instance.

        Raises:
            FileNotFoundError: If the session file does not exist.
            RuntimeError: If the session file cannot be parsed.
        """
        file_path = self._session_path(session_id)
        if not file_path.exists():
            raise FileNotFoundError(f"Session '{session_id}' not found.")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            raise RuntimeError(f"Failed to load session {session_id}: {e}")

        session = Session.from_dict(data)
        self.current_session = session
        return session

    def delete_session(self, session_id: str) -> bool:
        """Delete a session file from disk.

        Args:
            session_id: The session identifier to delete.

        Returns:
            True if the session was deleted, False if it was not found.
        """
        file_path = self._session_path(session_id)
        if file_path.exists():
            try:
                file_path.unlink()
                if self.current_session and self.current_session.session_id == session_id:
                    self.current_session = None
                return True
            except IOError:
                return False
        return False

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all available sessions with summary information.

        Returns:
            A list of dictionaries containing session summaries, sorted
            by most recently updated.
        """
        sessions: List[Dict[str, Any]] = []

        if not self.sessions_dir.exists():
            return sessions

        for file_path in self.sessions_dir.glob("*.json"):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                sessions.append({
                    "session_id": data.get("session_id", file_path.stem),
                    "title": data.get("title", "Untitled"),
                    "model": data.get("model", ""),
                    "message_count": len(data.get("messages", [])),
                    "created_at": data.get("created_at", 0),
                    "updated_at": data.get("updated_at", 0),
                })
            except (json.JSONDecodeError, IOError):
                continue

        # Sort by most recently updated
        sessions.sort(key=lambda s: s.get("updated_at", 0), reverse=True)
        return sessions

    def get_current_session(self) -> Optional[Session]:
        """Get the current active session.

        Returns:
            The current Session instance, or None if no session is active.
        """
        return self.current_session

    def ensure_session(
        self,
        model: str = "",
        system_prompt: str = "You are a helpful AI assistant.",
    ) -> Session:
        """Ensure there is an active session, creating one if necessary.

        Args:
            model: The model to use if a new session is created.
            system_prompt: The system prompt if a new session is created.

        Returns:
            The current or newly created Session instance.
        """
        if not self.current_session:
            self.create_session(model=model, system_prompt=system_prompt)
        return self.current_session

    def search_sessions(self, query: str) -> List[Dict[str, Any]]:
        """Search sessions by title or message content.

        Args:
            query: The search query string.

        Returns:
            A list of matching session summaries.
        """
        all_sessions = self.list_sessions()
        query_lower = query.lower()
        results: List[Dict[str, Any]] = []

        for session_summary in all_sessions:
            # Search in title
            if query_lower in session_summary.get("title", "").lower():
                results.append(session_summary)
                continue

            # Search in message content
            session_id = session_summary["session_id"]
            file_path = self._session_path(session_id)
            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    messages = data.get("messages", [])
                    for msg in messages:
                        if query_lower in msg.get("content", "").lower():
                            results.append(session_summary)
                            break
                except (json.JSONDecodeError, IOError):
                    continue

        return results

    def get_total_session_count(self) -> int:
        """Get the total number of stored sessions.

        Returns:
            The count of session files.
        """
        if not self.sessions_dir.exists():
            return 0
        return len(list(self.sessions_dir.glob("*.json")))

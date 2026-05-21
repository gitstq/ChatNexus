"""
Prompt template system for ChatNexus.

Provides a built-in template library and custom template management.
Templates support variable substitution using {{variable}} syntax
and can be stored as JSON files for persistence.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from chatnexus.config import Config


# Built-in prompt templates
BUILTIN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "code_review": {
        "name": "Code Review",
        "description": "Review code for quality, bugs, and improvements",
        "category": "code",
        "template": (
            "Please review the following code and provide feedback on:\n"
            "1. Code quality and readability\n"
            "2. Potential bugs or issues\n"
            "3. Performance improvements\n"
            "4. Best practices compliance\n\n"
            "```\n{{code}}\n```\n\n"
            "Please be specific and provide code examples for any suggested improvements."
        ),
        "variables": ["code"],
    },
    "code_explain": {
        "name": "Code Explanation",
        "description": "Explain what a piece of code does step by step",
        "category": "code",
        "template": (
            "Please explain the following code step by step in a clear and concise manner:\n\n"
            "```\n{{code}}\n```\n\n"
            "Include:\n"
            "- Overall purpose of the code\n"
            "- Line-by-line explanation\n"
            "- Key concepts used\n"
            "- Any potential issues or edge cases"
        ),
        "variables": ["code"],
    },
    "translate": {
        "name": "Translation",
        "description": "Translate text between languages",
        "category": "translation",
        "template": (
            "Please translate the following text from {{source_lang}} to {{target_lang}}.\n\n"
            "Requirements:\n"
            "- Maintain the original tone and style\n"
            "- Preserve any technical terms appropriately\n"
            "- Ensure natural and fluent output\n\n"
            "Text to translate:\n{{text}}"
        ),
        "variables": ["source_lang", "target_lang", "text"],
    },
    "summarize": {
        "name": "Text Summarization",
        "description": "Summarize a long text into key points",
        "category": "summary",
        "template": (
            "Please summarize the following text concisely.\n\n"
            "Requirements:\n"
            "- Capture the main ideas and key points\n"
            "- Keep the summary under {{max_words}} words\n"
            "- Use bullet points for clarity\n"
            "- Maintain factual accuracy\n\n"
            "Text:\n{{text}}"
        ),
        "variables": ["text", "max_words"],
    },
    "email": {
        "name": "Email Writing",
        "description": "Write a professional email",
        "category": "writing",
        "template": (
            "Please write a professional email with the following details:\n\n"
            "- Purpose: {{purpose}}\n"
            "- Recipient: {{recipient}}\n"
            "- Tone: {{tone}}\n"
            "- Key points to include: {{key_points}}\n\n"
            "The email should be concise, professional, and well-structured."
        ),
        "variables": ["purpose", "recipient", "tone", "key_points"],
    },
    "debug": {
        "name": "Debug Assistant",
        "description": "Help debug code issues and errors",
        "category": "code",
        "template": (
            "I'm encountering the following issue:\n\n"
            "Error message:\n```\n{{error}}\n```\n\n"
            "Code:\n```\n{{code}}\n```\n\n"
            "Expected behavior: {{expected}}\n"
            "Actual behavior: {{actual}}\n\n"
            "Please help me identify the root cause and provide a fix."
        ),
        "variables": ["error", "code", "expected", "actual"],
    },
    "sql_query": {
        "name": "SQL Query Writer",
        "description": "Generate SQL queries from natural language",
        "category": "code",
        "template": (
            "Please write a SQL query based on the following requirements:\n\n"
            "Database schema:\n{{schema}}\n\n"
            "Query requirement: {{requirement}}\n\n"
            "Please provide:\n"
            "1. The SQL query\n"
            "2. Explanation of how it works\n"
            "3. Any assumptions made"
        ),
        "variables": ["schema", "requirement"],
    },
    "api_doc": {
        "name": "API Documentation",
        "description": "Generate API documentation",
        "category": "writing",
        "template": (
            "Please generate API documentation for the following endpoint:\n\n"
            "Endpoint: {{endpoint}}\n"
            "Method: {{method}}\n"
            "Description: {{description}}\n\n"
            "Request body:\n```json\n{{request_body}}\n```\n\n"
            "Response:\n```json\n{{response}}\n```\n\n"
            "Include: description, parameters, request/response examples, and error codes."
        ),
        "variables": ["endpoint", "method", "description", "request_body", "response"],
    },
    "unit_test": {
        "name": "Unit Test Generator",
        "description": "Generate unit tests for code",
        "category": "code",
        "template": (
            "Please generate comprehensive unit tests for the following code:\n\n"
            "```\n{{code}}\n```\n\n"
            "Language/Framework: {{framework}}\n\n"
            "Requirements:\n"
            "- Cover all public methods and edge cases\n"
            "- Include both positive and negative test cases\n"
            "- Use descriptive test names\n"
            "- Follow the framework's best practices"
        ),
        "variables": ["code", "framework"],
    },
    "refactor": {
        "name": "Code Refactoring",
        "description": "Refactor code for better quality",
        "category": "code",
        "template": (
            "Please refactor the following code to improve its quality:\n\n"
            "```\n{{code}}\n```\n\n"
            "Focus areas: {{focus_areas}}\n\n"
            "Please provide:\n"
            "1. The refactored code\n"
            "2. A summary of changes made\n"
            "3. Explanation of why each change improves the code"
        ),
        "variables": ["code", "focus_areas"],
    },
    "data_analysis_plan": {
        "name": "Data Analysis Plan",
        "description": "Create a data analysis plan",
        "category": "analysis",
        "template": (
            "Please create a data analysis plan for the following:\n\n"
            "Dataset description: {{dataset}}\n"
            "Analysis goal: {{goal}}\n\n"
            "Please provide:\n"
            "1. Data understanding and exploration steps\n"
            "2. Data cleaning recommendations\n"
            "3. Analysis methodology\n"
            "4. Visualization suggestions\n"
            "5. Expected insights"
        ),
        "variables": ["dataset", "goal"],
    },
    "meeting_notes": {
        "name": "Meeting Notes Formatter",
        "description": "Format raw meeting notes into structured document",
        "category": "writing",
        "template": (
            "Please format the following raw meeting notes into a structured document:\n\n"
            "{{notes}}\n\n"
            "Please organize into:\n"
            "1. Meeting summary\n"
            "2. Key discussion points\n"
            "3. Decisions made\n"
            "4. Action items (with owners and deadlines)\n"
            "5. Next steps"
        ),
        "variables": ["notes"],
    },
}


class PromptTemplate:
    """Represents a single prompt template with variable substitution support.

    Attributes:
        name: Human-readable template name.
        description: Brief description of what the template does.
        category: Template category (code, writing, translation, etc.).
        template: The template string with {{variable}} placeholders.
        variables: List of variable names used in the template.
    """

    def __init__(
        self,
        name: str,
        template: str,
        description: str = "",
        category: str = "general",
        variables: Optional[List[str]] = None,
    ) -> None:
        """Initialize a PromptTemplate.

        Args:
            name: Human-readable template name.
            template: The template string with {{variable}} placeholders.
            description: Brief description of the template.
            category: Template category for organization.
            variables: Optional list of variable names. If None, auto-detected.
        """
        self.name = name
        self.description = description
        self.category = category
        self.template = template
        self.variables = variables or self._extract_variables(template)

    @staticmethod
    def _extract_variables(template: str) -> List[str]:
        """Extract variable names from a template string.

        Finds all {{variable_name}} patterns in the template.

        Args:
            template: The template string to parse.

        Returns:
            A list of unique variable name strings.
        """
        pattern = r"\{\{(\w+)\}\}"
        matches = re.findall(pattern, template)
        # Return unique variables in order of first appearance
        seen = set()
        result: List[str] = []
        for var in matches:
            if var not in seen:
                seen.add(var)
                result.append(var)
        return result

    def render(self, variables: Dict[str, str]) -> str:
        """Render the template by substituting variables.

        Replaces all {{variable}} placeholders with their corresponding
        values from the variables dictionary. Unresolved variables are
        left as-is.

        Args:
            variables: A dictionary mapping variable names to values.

        Returns:
            The rendered template string.
        """
        result = self.template
        for var_name, var_value in variables.items():
            result = result.replace(f"{{{{{var_name}}}}}", var_value)
        return result

    def validate(self, variables: Dict[str, str]) -> List[str]:
        """Validate that all required variables are provided.

        Args:
            variables: A dictionary of provided variable values.

        Returns:
            A list of missing variable names. Empty if all are provided.
        """
        missing: List[str] = []
        for var in self.variables:
            if var not in variables:
                missing.append(var)
        return missing

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the template to a dictionary.

        Returns:
            A dictionary representation of the template.
        """
        return {
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "template": self.template,
            "variables": self.variables,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptTemplate":
        """Create a PromptTemplate from a dictionary.

        Args:
            data: A dictionary containing template data.

        Returns:
            A PromptTemplate instance.
        """
        return cls(
            name=data.get("name", ""),
            template=data.get("template", ""),
            description=data.get("description", ""),
            category=data.get("category", "general"),
            variables=data.get("variables"),
        )


class TemplateManager:
    """Manages built-in and custom prompt templates.

    Provides methods to list, search, create, and use templates.
    Custom templates can be saved to and loaded from JSON files.

    Attributes:
        config: The ChatNexus configuration instance.
        templates_dir: Path to the templates storage directory.
    """

    def __init__(self, config: Config) -> None:
        """Initialize the TemplateManager with built-in templates.

        Args:
            config: A Config instance for directory paths.
        """
        self.config = config
        self.templates_dir: Path = config.templates_dir
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self._templates: Dict[str, PromptTemplate] = {}
        self._load_builtin_templates()
        self._load_custom_templates()

    def _load_builtin_templates(self) -> None:
        """Load all built-in templates into the template registry."""
        for key, data in BUILTIN_TEMPLATES.items():
            self._templates[key] = PromptTemplate(
                name=data["name"],
                template=data["template"],
                description=data["description"],
                category=data.get("category", "general"),
                variables=data.get("variables"),
            )

    def _load_custom_templates(self) -> None:
        """Load custom templates from the templates directory."""
        if not self.templates_dir.exists():
            return

        for file_path in self.templates_dir.glob("*.json"):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                template = PromptTemplate.from_dict(data)
                # Use filename (without extension) as key to avoid conflicts
                key = file_path.stem
                self._templates[key] = template
            except (json.JSONDecodeError, IOError):
                continue

    def get(self, key: str) -> Optional[PromptTemplate]:
        """Get a template by its key.

        Args:
            key: The template identifier.

        Returns:
            A PromptTemplate instance if found, None otherwise.
        """
        return self._templates.get(key)

    def list_templates(self, category: Optional[str] = None) -> List[PromptTemplate]:
        """List all available templates, optionally filtered by category.

        Args:
            category: Optional category to filter by.

        Returns:
            A list of PromptTemplate instances.
        """
        templates = list(self._templates.values())
        if category:
            templates = [t for t in templates if t.category == category]
        return templates

    def list_categories(self) -> List[str]:
        """List all unique template categories.

        Returns:
            A sorted list of category strings.
        """
        categories = set(t.category for t in self._templates.values())
        return sorted(categories)

    def search(self, query: str) -> List[PromptTemplate]:
        """Search templates by name, description, or category.

        Args:
            query: The search query string.

        Returns:
            A list of matching PromptTemplate instances.
        """
        query_lower = query.lower()
        results: List[PromptTemplate] = []
        for template in self._templates.values():
            if (query_lower in template.name.lower()
                    or query_lower in template.description.lower()
                    or query_lower in template.category.lower()):
                results.append(template)
        return results

    def use(self, key: str, variables: Dict[str, str]) -> str:
        """Use a template to generate a prompt.

        Args:
            key: The template identifier.
            variables: A dictionary of variable values for substitution.

        Returns:
            The rendered prompt string.

        Raises:
            ValueError: If the template is not found or required variables are missing.
        """
        template = self.get(key)
        if not template:
            raise ValueError(f"Template '{key}' not found. Use 'chatnexus templates' to list available templates.")

        missing = template.validate(variables)
        if missing:
            raise ValueError(
                f"Missing required variables for template '{key}': {', '.join(missing)}. "
                f"Required variables: {', '.join(template.variables)}"
            )

        return template.render(variables)

    def create_template(
        self,
        key: str,
        name: str,
        template: str,
        description: str = "",
        category: str = "custom",
    ) -> PromptTemplate:
        """Create and save a new custom template.

        Args:
            key: The template identifier.
            name: Human-readable template name.
            template: The template string with {{variable}} placeholders.
            description: Brief description.
            category: Template category.

        Returns:
            The created PromptTemplate instance.

        Raises:
            ValueError: If a template with the same key already exists.
        """
        if key in self._templates:
            raise ValueError(f"Template '{key}' already exists. Use a different key.")

        prompt_template = PromptTemplate(
            name=name,
            template=template,
            description=description,
            category=category,
        )

        self._templates[key] = prompt_template
        self._save_custom_template(key, prompt_template)
        return prompt_template

    def _save_custom_template(self, key: str, template: PromptTemplate) -> None:
        """Save a custom template to a JSON file.

        Args:
            key: The template identifier (used as filename).
            template: The PromptTemplate to save.
        """
        file_path = self.templates_dir / f"{key}.json"
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(template.to_dict(), f, indent=2, ensure_ascii=False)
        except IOError as e:
            raise RuntimeError(f"Failed to save template '{key}': {e}")

    def delete_template(self, key: str) -> bool:
        """Delete a custom template.

        Built-in templates cannot be deleted.

        Args:
            key: The template identifier.

        Returns:
            True if the template was deleted, False otherwise.
        """
        if key in BUILTIN_TEMPLATES:
            return False

        if key in self._templates:
            del self._templates[key]
            file_path = self.templates_dir / f"{key}.json"
            if file_path.exists():
                try:
                    file_path.unlink()
                except IOError:
                    pass
            return True

        return False

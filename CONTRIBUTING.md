# 🤝 Contributing to ChatNexus

Thank you for your interest in contributing to ChatNexus! This document provides guidelines for contributing to the project.

## 📋 How to Contribute

### 🐛 Reporting Bugs

1. Check if the issue already exists in the [Issues](https://github.com/gitstq/ChatNexus/issues) section
2. If not, create a new issue with the following information:
   - **Description**: Clear description of the bug
   - **Steps to Reproduce**: Detailed steps to reproduce the issue
   - **Expected Behavior**: What you expected to happen
   - **Actual Behavior**: What actually happened
   - **Environment**: OS, Python version, ChatNexus version

### 💡 Feature Requests

1. Open an issue with the `[Feature Request]` label
2. Describe the feature in detail
3. Explain the use case and why it would be useful

### 🔧 Submitting Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature-name`
3. Make your changes
4. Write tests for your changes
5. Ensure all tests pass: `python -m pytest tests/`
6. Commit with conventional commit messages:
   - `feat: add new feature`
   - `fix: fix a bug`
   - `docs: update documentation`
   - `refactor: code refactoring`
   - `test: add/update tests`
   - `chore: maintenance tasks`
7. Push to your fork: `git push origin feat/your-feature-name`
8. Open a Pull Request

## 📐 Code Style

- Follow PEP 8 guidelines
- Use type hints for all function signatures
- Write docstrings for all public classes and methods
- Keep functions focused and small
- Use meaningful variable names

## 🧪 Testing

- Write unit tests for new functionality
- Ensure all existing tests pass before submitting
- Test edge cases and error conditions

## 📄 License

By contributing to ChatNexus, you agree that your contributions will be licensed under the MIT License.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Version-1.0.0-orange.svg" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/Models-14+-purple.svg" alt="14+ Models">
</p>

<h1 align="center">🧠 ChatNexus</h1>

<p align="center">
  <strong>Lightweight Terminal AI Multi-Model Dialog Management & Intelligent Routing Engine</strong>
</p>

<p align="center">
  <a href="#-project-introduction">English</a> •
  <a href="README_zh-CN.md">简体中文</a> •
  <a href="README_zh-TW.md">繁體中文</a>
</p>

---

## 🎉 Project Introduction

**ChatNexus** is a lightweight, zero-heavy-dependency terminal AI multi-model dialog management and intelligent routing engine. It provides a unified interface for managing multiple AI models (OpenAI, Claude, GLM, DeepSeek, Gemini, etc.), automatically selects the optimal model based on task type, and offers features like session persistence, token usage analytics, and a built-in prompt template system.

### ✨ Why ChatNexus?

- 🔀 **Intelligent Routing** — Automatically selects the best AI model based on your task type
- 💬 **Multi-Model Support** — Unified interface for 14+ AI models across 5 providers
- 📊 **Cost Analytics** — Real-time token usage tracking and cost estimation
- 📝 **Prompt Templates** — 12+ built-in templates for common tasks
- 💾 **Session Persistence** — Cross-session conversation history management
- 🚀 **Lightweight** — Only 2 pip dependencies (httpx + rich)
- 🎨 **Beautiful Terminal UI** — Rich-powered colorful interactive REPL

---

## ✨ Core Features

### 🔀 Intelligent Routing Engine
- **8 task type classifications**: Code Generation, Text Writing, Data Analysis, Translation, Reasoning, Creative Writing, Summarization, General Chat
- Keyword-based weighted scoring algorithm for accurate task classification
- Configurable routing rules to map task types to optimal models
- Manual model override support

### 🤖 Multi-Model Unified Management
| Provider | Supported Models |
|----------|-----------------|
| **OpenAI** | GPT-4o, GPT-4o Mini, GPT-4 Turbo, GPT-3.5 Turbo |
| **Claude** | Claude Sonnet 4, Claude 3.5 Sonnet, Claude 3 Haiku |
| **GLM** | GLM-4, GLM-4 Flash |
| **DeepSeek** | DeepSeek Chat, DeepSeek Reasoner |
| **Gemini** | Gemini 1.5 Pro, Gemini 1.5 Flash, Gemini 2.0 Flash |

### 📊 Token Analytics & Cost Estimation
- Real-time token consumption tracking per request
- Multi-dimensional cost analysis (by model, provider, task type, date)
- Cost comparison across different models
- Smart token/cost formatting (K/M tokens, adaptive precision)

### 📝 Prompt Template System
- **12 built-in templates**: Code Review, Code Explanation, Translation, Summarization, Email Writing, Debugging, SQL Generation, API Documentation, Unit Testing, Refactoring, Data Analysis Planning, Meeting Notes
- `{{variable}}` syntax for dynamic variable substitution
- Custom template creation, saving, and management
- Category filtering and keyword search

### 💾 Session Management
- JSON-based persistent session storage
- Create, load, save, delete, and search sessions
- Automatic context window management
- Cross-session recovery support

---

## 🚀 Quick Start

### 📋 Prerequisites

- **Python 3.8+**
- **pip** (Python package manager)

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/ChatNexus.git
cd ChatNexus

# Install dependencies
pip install -r requirements.txt

# Or install in development mode
pip install -e .
```

### ⚙️ Configuration

```bash
# Set your API keys
chatnexus config set providers.openai.api_key sk-your-openai-key
chatnexus config set providers.claude.api_key sk-ant-your-claude-key
chatnexus config set providers.glm.api_key your-glm-key
chatnexus config set providers.deepseek.api_key your-deepseek-key
chatnexus config set providers.gemini.api_key your-gemini-key

# Or edit the config file directly
# ~/.chatnexus/config.json
```

### 🎮 Usage

```bash
# Start interactive REPL
chatnexus

# Start with a specific model
chatnexus -m gpt-4o

# Resume a previous session
chatnexus -s <session_id>

# One-shot query
chatnexus ask "Explain quantum computing in simple terms"

# List available models
chatnexus models

# View cost comparison
chatnexus cost

# Manage sessions
chatnexus sessions list
chatnexus sessions delete <session_id>

# Use a prompt template
chatnexus ask --template code_review --var code "def add(a,b): return a+b"
```

### 🎮 Interactive REPL Commands

| Command | Description |
|---------|-------------|
| `/help` | Show all available commands |
| `/model <name>` | Switch to a specific model |
| `/models` | List all available models |
| `/session` | Show current session info |
| `/sessions` | List all sessions |
| `/new` | Create a new session |
| `/save` | Save current session |
| `/load <id>` | Load a session |
| `/templates` | List available templates |
| `/use <template>` | Use a prompt template |
| `/stats` | Show usage statistics |
| `/cost` | Show cost comparison |
| `/config` | Show current configuration |
| `/set <key> <value>` | Set a configuration value |
| `/history` | Show conversation history |
| `/clear` | Clear conversation history |
| `/export` | Export current session |
| `/stream` | Toggle streaming mode |
| `/quit` | Exit ChatNexus |

---

## 📖 Advanced Usage

### 🔀 Custom Routing Rules

Edit `~/.chatnexus/config.json` to customize routing rules:

```json
{
  "routing": {
    "rules": {
      "code_generation": "gpt-4o",
      "translation": "claude-3-haiku-20240307",
      "data_analysis": "gemini-1.5-pro",
      "creative_writing": "claude-sonnet-4-20250514"
    }
  }
}
```

### 📝 Custom Prompt Templates

```bash
# Create a custom template
chatnexus templates create my_template \
  --name "My Custom Template" \
  --category "custom" \
  --template "Analyze the following: {{input}}"
```

### 📊 Cost Monitoring

```bash
# View cost comparison across models
chatnexus cost

# View detailed usage statistics
chatnexus stats

# Filter by date range
chatnexus stats --from 2026-01-01 --to 2026-05-21
```

---

## 💡 Design Philosophy & Roadmap

### 🎯 Design Philosophy
- **Simplicity First**: Minimal dependencies, maximum functionality
- **Extensibility**: Easy to add new models, templates, and routing rules
- **Privacy**: All data stored locally, no cloud dependencies
- **Developer Experience**: Beautiful terminal UI with rich formatting

### 🗺️ Roadmap

- [ ] **v1.1**: Add Ollama/local model support
- [ ] **v1.2**: Plugin system for custom providers
- [ ] **v1.3**: Web dashboard for analytics
- [ ] **v1.4**: Team collaboration features
- [ ] **v2.0**: MCP (Model Context Protocol) integration

---

## 📦 Technical Architecture

```
chatnexus/
├── __init__.py      # Package initialization, version info
├── cli.py           # CLI entry point, REPL interface
├── config.py        # Configuration management
├── models.py        # AI model definitions & API client
├── router.py        # Intelligent routing engine
├── session.py       # Session management & persistence
├── templates.py     # Prompt template system
└── analytics.py     # Token analytics & cost estimation
```

---

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create your feature branch (`git checkout -b feat/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feat/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

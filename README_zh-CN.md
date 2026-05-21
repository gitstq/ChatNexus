<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Version-1.0.0-orange.svg" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/Models-14+-purple.svg" alt="14+ Models">
</p>

<h1 align="center">🧠 ChatNexus</h1>

<p align="center">
  <strong>轻量级终端AI多模型对话管理与智能路由引擎</strong>
</p>

<p align="center">
  <a href="README.md">English</a> •
  <a href="#-项目介绍">简体中文</a> •
  <a href="README_zh-TW.md">繁體中文</a>
</p>

---

## 🎉 项目介绍

**ChatNexus** 是一款轻量级、零重度依赖的终端AI多模型对话管理与智能路由引擎。它提供了统一的多AI模型管理接口（支持OpenAI、Claude、GLM、DeepSeek、Gemini等），能够根据任务类型自动选择最优模型，并具备会话持久化、Token用量分析、内置Prompt模板系统等丰富功能。

### ✨ 为什么选择 ChatNexus？

- 🔀 **智能路由** — 根据任务类型自动选择最佳AI模型
- 💬 **多模型支持** — 统一管理5大厂商14+款AI模型
- 📊 **成本分析** — 实时Token用量追踪与成本预估
- 📝 **Prompt模板** — 12+个内置常用任务模板
- 💾 **会话持久化** — 跨会话对话历史管理
- 🚀 **轻量级** — 仅需2个pip依赖（httpx + rich）
- 🎨 **精美终端界面** — Rich驱动的彩色交互式REPL

---

## ✨ 核心特性

### 🔀 智能路由引擎
- **8种任务类型分类**：代码生成、文本写作、数据分析、翻译、推理、创意写作、摘要、通用对话
- 基于关键词加权评分的精准任务分类算法
- 可配置的路由规则，将任务类型映射到最优模型
- 支持手动指定模型覆盖路由决策

### 🤖 多模型统一管理
| 厂商 | 支持模型 |
|------|---------|
| **OpenAI** | GPT-4o、GPT-4o Mini、GPT-4 Turbo、GPT-3.5 Turbo |
| **Claude** | Claude Sonnet 4、Claude 3.5 Sonnet、Claude 3 Haiku |
| **GLM** | GLM-4、GLM-4 Flash |
| **DeepSeek** | DeepSeek Chat、DeepSeek Reasoner |
| **Gemini** | Gemini 1.5 Pro、Gemini 1.5 Flash、Gemini 2.0 Flash |

### 📊 Token统计与成本预估
- 每次请求实时追踪Token消耗量
- 多维度成本分析（按模型、厂商、任务类型、日期）
- 不同模型的成本对比
- 智能格式化显示（K/M Token、自适应精度）

### 📝 Prompt模板系统
- **12个内置模板**：代码审查、代码解释、翻译、摘要、邮件撰写、调试、SQL生成、API文档、单元测试、重构、数据分析计划、会议纪要
- `{{variable}}` 语法支持动态变量替换
- 自定义模板的创建、保存和管理
- 分类过滤和关键词搜索

### 💾 会话管理
- 基于JSON的持久化会话存储
- 创建、加载、保存、删除、搜索会话
- 自动上下文窗口管理
- 跨会话恢复支持

---

## 🚀 快速开始

### 📋 环境要求

- **Python 3.8+**
- **pip**（Python包管理器）

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/ChatNexus.git
cd ChatNexus

# 安装依赖
pip install -r requirements.txt

# 或以开发模式安装
pip install -e .
```

### ⚙️ 配置

```bash
# 设置API密钥
chatnexus config set providers.openai.api_key sk-your-openai-key
chatnexus config set providers.claude.api_key sk-ant-your-claude-key
chatnexus config set providers.glm.api_key your-glm-key
chatnexus config set providers.deepseek.api_key your-deepseek-key
chatnexus config set providers.gemini.api_key your-gemini-key

# 或直接编辑配置文件
# ~/.chatnexus/config.json
```

### 🎮 使用方式

```bash
# 启动交互式REPL
chatnexus

# 指定模型启动
chatnexus -m gpt-4o

# 恢复历史会话
chatnexus -s <session_id>

# 单次提问
chatnexus ask "用简单的语言解释量子计算"

# 查看可用模型
chatnexus models

# 查看成本对比
chatnexus cost

# 管理会话
chatnexus sessions list
chatnexus sessions delete <session_id>

# 使用Prompt模板
chatnexus ask --template code_review --var code "def add(a,b): return a+b"
```

### 🎮 交互式REPL命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示所有可用命令 |
| `/model <名称>` | 切换到指定模型 |
| `/models` | 列出所有可用模型 |
| `/session` | 显示当前会话信息 |
| `/sessions` | 列出所有会话 |
| `/new` | 创建新会话 |
| `/save` | 保存当前会话 |
| `/load <id>` | 加载指定会话 |
| `/templates` | 列出可用模板 |
| `/use <模板>` | 使用Prompt模板 |
| `/stats` | 显示使用统计 |
| `/cost` | 显示成本对比 |
| `/config` | 显示当前配置 |
| `/set <键> <值>` | 设置配置项 |
| `/history` | 显示对话历史 |
| `/clear` | 清空对话历史 |
| `/export` | 导出当前会话 |
| `/stream` | 切换流式输出模式 |
| `/quit` | 退出ChatNexus |

---

## 📖 进阶使用

### 🔀 自定义路由规则

编辑 `~/.chatnexus/config.json` 自定义路由规则：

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

### 📝 自定义Prompt模板

```bash
# 创建自定义模板
chatnexus templates create my_template \
  --name "我的自定义模板" \
  --category "custom" \
  --template "分析以下内容: {{input}}"
```

### 📊 成本监控

```bash
# 查看各模型成本对比
chatnexus cost

# 查看详细使用统计
chatnexus stats

# 按日期范围筛选
chatnexus stats --from 2026-01-01 --to 2026-05-21
```

---

## 💡 设计思路与迭代规划

### 🎯 设计理念
- **简洁优先**：最少依赖，最大功能
- **可扩展性**：轻松添加新模型、模板和路由规则
- **隐私至上**：所有数据本地存储，无云端依赖
- **开发者体验**：精美的终端UI与丰富的格式化输出

### 🗺️ 迭代规划

- [ ] **v1.1**：新增Ollama/本地模型支持
- [ ] **v1.2**：插件系统，支持自定义Provider
- [ ] **v1.3**：Web数据看板，可视化分析
- [ ] **v1.4**：团队协作功能
- [ ] **v2.0**：MCP（模型上下文协议）集成

---

## 📦 技术架构

```
chatnexus/
├── __init__.py      # 包初始化，版本信息
├── cli.py           # CLI入口，REPL交互界面
├── config.py        # 配置管理
├── models.py        # AI模型定义与API客户端
├── router.py        # 智能路由引擎
├── session.py       # 会话管理与持久化
├── templates.py     # Prompt模板系统
└── analytics.py     # Token统计与成本预估
```

---

## 🤝 贡献指南

欢迎贡献代码！请阅读 [贡献指南](CONTRIBUTING.md) 了解详情。

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feat/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: 新增超棒功能'`)
4. 推送分支 (`git push origin feat/amazing-feature`)
5. 发起Pull Request

---

## 📄 开源协议

本项目基于 MIT 协议开源。详见 [LICENSE](LICENSE) 文件。

---

<p align="center">
  由 <a href="https://github.com/gitstq">gitstq</a> 用 ❤️ 打造
</p>

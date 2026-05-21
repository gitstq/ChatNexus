<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Version-1.0.0-orange.svg" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/Models-14+-purple.svg" alt="14+ Models">
</p>

<h1 align="center">🧠 ChatNexus</h1>

<p align="center">
  <strong>輕量級終端AI多模型對話管理與智慧路由引擎</strong>
</p>

<p align="center">
  <a href="README.md">English</a> •
  <a href="README_zh-CN.md">简体中文</a> •
  <a href="#-專案介紹">繁體中文</a>
</p>

---

## 🎉 專案介紹

**ChatNexus** 是一款輕量級、零重度依賴的終端AI多模型對話管理與智慧路由引擎。它提供了統一的多AI模型管理介面（支援OpenAI、Claude、GLM、DeepSeek、Gemini等），能夠根據任務類型自動選擇最優模型，並具備會話持久化、Token用量分析、內建Prompt模板系統等豐富功能。

### ✨ 為什麼選擇 ChatNexus？

- 🔀 **智慧路由** — 根據任務類型自動選擇最佳AI模型
- 💬 **多模型支援** — 統一管理5大廠商14+款AI模型
- 📊 **成本分析** — 即時Token用量追蹤與成本預估
- 📝 **Prompt模板** — 12+個內建常用任務模板
- 💾 **會話持久化** — 跨會話對話歷史管理
- 🚀 **輕量級** — 僅需2個pip依賴（httpx + rich）
- 🎨 **精美終端介面** — Rich驅動的彩色互動式REPL

---

## ✨ 核心特性

### 🔀 智慧路由引擎
- **8種任務類型分類**：程式碼生成、文字寫作、資料分析、翻譯、推理、創意寫作、摘要、通用對話
- 基於關鍵詞加權評分的精準任務分類演算法
- 可配置的路由規則，將任務類型映射到最優模型
- 支援手動指定模型覆蓋路由決策

### 🤖 多模型統一管理
| 廠商 | 支援模型 |
|------|---------|
| **OpenAI** | GPT-4o、GPT-4o Mini、GPT-4 Turbo、GPT-3.5 Turbo |
| **Claude** | Claude Sonnet 4、Claude 3.5 Sonnet、Claude 3 Haiku |
| **GLM** | GLM-4、GLM-4 Flash |
| **DeepSeek** | DeepSeek Chat、DeepSeek Reasoner |
| **Gemini** | Gemini 1.5 Pro、Gemini 1.5 Flash、Gemini 2.0 Flash |

### 📊 Token統計與成本預估
- 每次請求即時追蹤Token消耗量
- 多維度成本分析（按模型、廠商、任務類型、日期）
- 不同模型的成本對比
- 智慧格式化顯示（K/M Token、自適應精度）

### 📝 Prompt模板系統
- **12個內建模板**：程式碼審查、程式碼解釋、翻譯、摘要、郵件撰寫、除錯、SQL生成、API文件、單元測試、重構、資料分析計畫、會議紀要
- `{{variable}}` 語法支援動態變數替換
- 自訂模板的建立、儲存和管理
- 分類過濾和關鍵詞搜尋

### 💾 會話管理
- 基於JSON的持久化會話儲存
- 建立、載入、儲存、刪除、搜尋會話
- 自動上下文視窗管理
- 跨會話恢復支援

---

## 🚀 快速開始

### 📋 環境要求

- **Python 3.8+**
- **pip**（Python套件管理器）

### 📦 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/ChatNexus.git
cd ChatNexus

# 安裝依賴
pip install -r requirements.txt

# 或以開發模式安裝
pip install -e .
```

### ⚙️ 配置

```bash
# 設定API金鑰
chatnexus config set providers.openai.api_key sk-your-openai-key
chatnexus config set providers.claude.api_key sk-ant-your-claude-key
chatnexus config set providers.glm.api_key your-glm-key
chatnexus config set providers.deepseek.api_key your-deepseek-key
chatnexus config set providers.gemini.api_key your-gemini-key

# 或直接編輯配置檔案
# ~/.chatnexus/config.json
```

### 🎮 使用方式

```bash
# 啟動互動式REPL
chatnexus

# 指定模型啟動
chatnexus -m gpt-4o

# 恢復歷史會話
chatnexus -s <session_id>

# 單次提問
chatnexus ask "用簡單的語言解釋量子運算"

# 查看可用模型
chatnexus models

# 查看成本對比
chatnexus cost

# 管理會話
chatnexus sessions list
chatnexus sessions delete <session_id>

# 使用Prompt模板
chatnexus ask --template code_review --var code "def add(a,b): return a+b"
```

### 🎮 互動式REPL命令

| 命令 | 說明 |
|------|------|
| `/help` | 顯示所有可用命令 |
| `/model <名稱>` | 切換到指定模型 |
| `/models` | 列出所有可用模型 |
| `/session` | 顯示當前會話資訊 |
| `/sessions` | 列出所有會話 |
| `/new` | 建立新會話 |
| `/save` | 儲存當前會話 |
| `/load <id>` | 載入指定會話 |
| `/templates` | 列出可用模板 |
| `/use <模板>` | 使用Prompt模板 |
| `/stats` | 顯示使用統計 |
| `/cost` | 顯示成本對比 |
| `/config` | 顯示當前配置 |
| `/set <鍵> <值>` | 設定配置項 |
| `/history` | 顯示對話歷史 |
| `/clear` | 清空對話歷史 |
| `/export` | 匯出當前會話 |
| `/stream` | 切換串流輸出模式 |
| `/quit` | 退出ChatNexus |

---

## 📖 進階使用

### 🔀 自訂路由規則

編輯 `~/.chatnexus/config.json` 自訂路由規則：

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

### 📝 自訂Prompt模板

```bash
# 建立自訂模板
chatnexus templates create my_template \
  --name "我的自訂模板" \
  --category "custom" \
  --template "分析以下內容: {{input}}"
```

### 📊 成本監控

```bash
# 查看各模型成本對比
chatnexus cost

# 查看詳細使用統計
chatnexus stats

# 按日期範圍篩選
chatnexus stats --from 2026-01-01 --to 2026-05-21
```

---

## 💡 設計思路與迭代規劃

### 🎯 設計理念
- **簡潔優先**：最少依賴，最大功能
- **可擴展性**：輕鬆新增模型、模板和路由規則
- **隱私至上**：所有資料本地儲存，無雲端依賴
- **開發者體驗**：精美的終端UI與豐富的格式化輸出

### 🗺️ 迭代規劃

- [ ] **v1.1**：新增Ollama/本地模型支援
- [ ] **v1.2**：外掛系統，支援自訂Provider
- [ ] **v1.3**：Web資料看板，視覺化分析
- [ ] **v1.4**：團隊協作功能
- [ ] **v2.0**：MCP（模型上下文協議）整合

---

## 📦 技術架構

```
chatnexus/
├── __init__.py      # 套件初始化，版本資訊
├── cli.py           # CLI入口，REPL互動介面
├── config.py        # 配置管理
├── models.py        # AI模型定義與API客戶端
├── router.py        # 智慧路由引擎
├── session.py       # 會話管理與持久化
├── templates.py     # Prompt模板系統
└── analytics.py     # Token統計與成本預估
```

---

## 🤝 貢獻指南

歡迎貢獻程式碼！請閱讀 [貢獻指南](CONTRIBUTING.md) 了解詳情。

1. Fork本倉庫
2. 建立功能分支 (`git checkout -b feat/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: 新增超棒功能'`)
4. 推送分支 (`git push origin feat/amazing-feature`)
5. 發起Pull Request

---

## 📄 開源協議

本專案基於 MIT 協議開源。詳見 [LICENSE](LICENSE) 檔案。

---

<p align="center">
  由 <a href="https://github.com/gitstq">gitstq</a> 用 ❤️ 打造
</p>

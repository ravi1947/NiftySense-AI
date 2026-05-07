# 🎯 NiftySense AI

An intelligent, multi-agent AI system for analyzing NIFTY 50 market movements, generating multi-timeframe predictions, and learning from outcomes — powered by LangChain, LangGraph, and agentic AI.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Configuration](#%EF%B8%8F-configuration)
- [Running the Application](#-running-the-application)
- [Project Structure](#-project-structure)
- [API Documentation](#-api-documentation)
- [Usage Examples](#-usage-examples)
- [Testing](#-testing)
- [Agentic Features](#-agentic-ai-features)
- [Disclaimer](#%EF%B8%8F-disclaimer)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🌟 Overview

This project implements a **multi-agent AI system** that analyzes the Indian NIFTY 50 stock index using a combination of technical analysis, pattern recognition, sentiment analysis, and LLM-powered reasoning. The system features **two frontends** — a Streamlit dashboard and a standalone HTML/JS + FastAPI frontend — and supports three analysis modes: Rule-Based, LLM-Powered, and Hybrid.

**What makes this different?** The agents don't just run in sequence — they *debate*, *self-critique*, *use tools autonomously*, and *learn from their mistakes* through a feedback loop.

---

## ✨ Key Features

### Multi-Agent System
| Agent | Role |
|-------|------|
| 📋 **Planner Agent** | Multi-timeframe predictions (1-day, 1-week, 1-month) |
| ✅ **Validator Agent** | Critiques predictions, assigns confidence, counter-arguments |
| 🔬 **Backtesting Agent** | Tests predictions against historical patterns |
| 🔄 **Feedback Agent** | Tracks outcomes, generates learnings, improves accuracy |
| 👔 **Supervisor Agent** | Meta-agent for goal-oriented orchestration |

### Analysis Capabilities
- **Technical Analysis** — RSI, MACD, Bollinger Bands, Moving Averages, ATR, ADX
- **Pattern Recognition** — Double Top/Bottom, Head & Shoulders, Candlestick patterns
- **Key Levels** — Support/Resistance via Pivot Points, Fibonacci, ATR-based calculations
- **Sentiment Analysis** — News headline analysis, global market correlation
- **Market Regime Detection** — Trending / Ranging / Volatile / Transitioning classification
- **Mean Reversion** — S/R-based signals for ranging markets
- **Pullback Detection** — Fibonacci-based entry zone identification
- **Gap Analysis** — Gap up/down pattern detection and fill probability
- **FII/DII Flow** — Institutional investor flow tracking
- **Index Correlation** — NIFTY vs Bank NIFTY divergence signals

### Trading Intelligence
- **Trade Quality Scoring** — Score (0–100) gating trade execution
- **Position Sizing** — Regime-aware dynamic position sizing
- **Confluence Analysis** — Multi-timeframe alignment scoring
- **Strategy Mode** — Automatic switching between Momentum and Mean Reversion

### Agentic AI
- **Conditional Routing** — Quick vs Deep validation based on confidence
- **Self-Critique** — Agents reflect on and revise their own analysis
- **Agent Debate** — Multi-round debate when agents strongly disagree
- **Tool-Enabled Agents** — Autonomous data gathering via ReAct reasoning
- **LangGraph Workflow** — Iterative state-machine analysis with conditional edges
- **Supervisor Agent** — Interprets natural language goals, creates dynamic plans

### Enterprise
- **Authentication** — User signup/login with bcrypt password hashing
- **Role-Based Access** — Super Admin, Admin, User, Guest roles
- **API Key Management** — Per-user encrypted API key storage
- **Trade Journal** — SQLite-backed trade logging and P&L tracking
- **Trading Education** — Interactive learning modules with live market interpretation
- **RAG Memory** — ChromaDB vector store for historical pattern similarity

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTENDS                                │
│  ┌──────────────────┐         ┌────────────────────────────┐   │
│  │  Streamlit App   │         │   HTML/JS + FastAPI        │   │
│  │  (dashboard/)    │         │   (frontend/ + src/api/)   │   │
│  └────────┬─────────┘         └──────────┬─────────────────┘   │
└───────────┼──────────────────────────────┼──────────────────────┘
            │                              │
            ▼                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR (src/agents/)                    │
│  ┌──────────┐  ┌───────────┐  ┌────────────┐  ┌──────────┐    │
│  │ Planner  │─▸│ Validator │─▸│ Backtester │─▸│ Feedback │    │
│  └──────────┘  └───────────┘  └────────────┘  └──────────┘    │
│       │              │                                          │
│       ▼              ▼                                          │
│  ┌──────────┐  ┌───────────┐  ┌────────────────────────────┐   │
│  │  Debate  │  │   Tools   │  │   Supervisor (LangGraph)   │   │
│  └──────────┘  └───────────┘  └────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA & ANALYSIS LAYER                         │
│  ┌──────────┐  ┌───────────┐  ┌──────────┐  ┌─────────────┐   │
│  │ NIFTY    │  │ Technical │  │ Pattern  │  │  Sentiment  │   │
│  │ Fetcher  │  │ Analyzer  │  │ Detector │  │  Analyzer   │   │
│  └──────────┘  └───────────┘  └──────────┘  └─────────────┘   │
│  ┌──────────┐  ┌───────────┐  ┌──────────┐  ┌─────────────┐   │
│  │ Market   │  │ Key       │  │ Gap      │  │  FII/DII    │   │
│  │ Regime   │  │ Levels    │  │ Detector │  │  Analyzer   │   │
│  └──────────┘  └───────────┘  └──────────┘  └─────────────┘   │
└─────────────────────────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STORAGE & MEMORY                              │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────────┐   │
│  │ ChromaDB     │  │ SQLite       │  │ JSON File Store     │   │
│  │ (RAG Memory) │  │ (Journal)    │  │ (Predictions, Rules)│   │
│  └──────────────┘  └──────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠 Tech Stack

### Language
| Component | Technology |
|-----------|-----------|
| Backend | **Python 3.9+** |
| Frontend (Streamlit) | **Python** (Streamlit framework) |
| Frontend (Standalone) | **HTML5, CSS3, JavaScript (Vanilla)** |

### Core Libraries

| Category | Library | Purpose |
|----------|---------|---------|
| **Data** | `yfinance` | NIFTY 50 historical & live data from Yahoo Finance |
| | `pandas`, `numpy` | Data manipulation and numerical computation |
| | `ta` | Technical analysis indicators (RSI, MACD, BB, etc.) |
| | `feedparser` | RSS feed parsing for news sentiment |
| | `jugaad-data` | Real NSE data (FII/DII flows, Bank NIFTY) |
| **AI/ML** | `langchain` | LLM orchestration framework |
| | `langchain-google-genai` | Google Gemini integration |
| | `langchain-openai` | OpenAI GPT integration |
| | `langchain-groq` | Groq (Llama/Mixtral) integration |
| | `langgraph` | State-machine agentic workflows |
| | `chromadb` | Vector database for RAG memory |
| | `sentence-transformers` | Text embeddings for similarity search |
| **Web** | `streamlit` | Dashboard UI framework |
| | `fastapi` | REST API backend |
| | `uvicorn` | ASGI server for FastAPI |
| | `plotly` | Interactive charts and visualizations |
| **Auth** | `bcrypt` | Password hashing |
| | `pydantic` | Data validation and settings management |
| **Config** | `python-dotenv` | Environment variable management |

---

## 📋 Prerequisites

- **Python 3.9+** (tested with 3.9, 3.10, 3.11)
- **pip** (Python package manager)
- **Git** (for cloning the repository)
- **Internet connection** (for fetching live market data)

### Optional
- **LLM API Key** (for AI-powered analysis):
  - Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey)), OR
  - OpenAI API key ([Get one here](https://platform.openai.com/api-keys)), OR
  - Groq API key ([Get one here](https://console.groq.com/keys))

> **Note:** The application works without an API key in **Rule-Based mode**. LLM keys are only required for LLM or Hybrid analysis modes.

---

## 🚀 Installation

### Option 1: Quick Start (Automated)

```bash
# Clone the repository
git clone https://github.com/ravi1947/niftysense-ai.git
cd niftysense-ai

# Run the setup script (creates venv, installs deps, starts app)
chmod +x run_app.sh
./run_app.sh
```

### Option 2: Manual Setup

```bash
# 1. Clone the repository
git clone https://github.com/ravi1947/niftysense-ai.git
cd niftysense-ai

# 2. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Create environment configuration
cp .env.example .env
# Edit .env with your settings (see Configuration section below)

# 5. Start the application
streamlit run dashboard/app.py
```

Open **http://localhost:8501** in your browser.

---

## ⚙️ Configuration

### Environment Variables (`.env`)

Copy `.env.example` to `.env` and configure:

```bash
# ─── LLM API Keys (choose one or more) ───
GOOGLE_API_KEY=your_google_api_key_here      # For Google Gemini
OPENAI_API_KEY=your_openai_api_key_here      # For OpenAI GPT
GROQ_API_KEY=your_groq_api_key_here          # For Groq (Llama/Mixtral)

# ─── Default LLM Provider ───
LLM_PROVIDER=google                          # Options: google, openai, groq

# ─── Analysis Mode ───
ANALYSIS_MODE=rule_based                     # Options: rule_based, llm, hybrid

# ─── Authentication (Super Admin) ───
SUPER_ADMIN_USERNAME=your_admin_username
SUPER_ADMIN_PASSWORD=your_secure_password
SUPER_ADMIN_EMAIL=admin@example.com

# ─── Optional: News API ───
NEWS_API_KEY=your_news_api_key_here

# ─── Logging ───
LOG_LEVEL=INFO
```

### Analysis Modes

| Mode | Description | Requires API Key? |
|------|-------------|-------------------|
| `rule_based` | Deterministic trading rules (RSI, MACD thresholds, etc.) | ❌ No |
| `llm` | LLM-powered agents with natural language reasoning | ✅ Yes |
| `hybrid` | LLM analysis with rule-based fallback | ✅ Recommended |

### Application Settings (`src/config.py`)

Key configurable settings:

| Setting | Default | Description |
|---------|---------|-------------|
| `nifty_symbol` | `^NSEI` | Yahoo Finance symbol for NIFTY 50 |
| `lookback_days` | `365` | Historical data period (days) |
| `cache_hours` | `1` | Data cache duration |
| `prediction_horizon_days` | `30` | Prediction lookahead |
| `min_confidence_threshold` | `0.3` | Minimum confidence to display |
| `temperature` | `0.3` | LLM temperature (lower = more deterministic) |
| `model_name` | `gemini-1.5-flash` | Default LLM model |

### Confidence Score Weights

Adjust in `src/config.py` → `ConfidenceConfig`:

```python
technical_weight         = 0.25   # Technical indicator signals
agent_agreement_weight   = 0.25   # Multi-agent consensus
historical_pattern_weight = 0.20  # Historical pattern similarity
sentiment_weight         = 0.15   # News & sentiment
historical_accuracy_weight = 0.15 # Past prediction accuracy
```

---

## 🏃 Running the Application

### Option 1 — One-command startup (easiest)

```bash
cd "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI"
chmod +x run_app.sh
./run_app.sh
```

This script automatically creates the virtual environment, installs dependencies, and starts the dashboard.

---

### Option 2 — Manual startup (Streamlit Dashboard)

```bash
# Step 1: Navigate to project folder
cd "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI"

# Step 2: Activate the virtual environment
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# Step 3: Start the dashboard
streamlit run dashboard/app.py --server.port 8501
```

Open **http://localhost:8501** in your browser.

---

### Option 3 — Run Dashboard + API Backend together

**Terminal 1 — Streamlit Dashboard:**
```bash
cd "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI"
source .venv/bin/activate
streamlit run dashboard/app.py --server.port 8501
```

**Terminal 2 — FastAPI Backend:**
```bash
cd "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI"
source .venv/bin/activate
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 3 — HTML Frontend (optional):**
```bash
cd "/Users/ravishankar/AI/Stock Analysis & Trading - Powered By AI/frontend"
python -m http.server 3000
```

---

### 📋 Quick Reference — URLs

| Interface | URL | Description |
|-----------|-----|-------------|
| 🎯 Streamlit Dashboard | http://localhost:8501 | Main AI-powered dashboard |
| ⚡ FastAPI Backend | http://localhost:8000 | REST API server |
| 📄 Swagger API Docs | http://localhost:8000/docs | Interactive API documentation |
| 🌐 HTML Frontend | http://localhost:3000 | Standalone web frontend |

### 🛑 To Stop the Application

Press `Ctrl + C` in the terminal where the app is running.

---


## 📁 Project Structure

```
niftysense-ai/
│
├── 📄 .env.example              # Environment variable template
├── 📄 .gitignore                # Git ignore rules
├── 📄 requirements.txt          # Python dependencies
├── 📄 run_app.sh               # One-click setup & start script
├── 📄 README.md                # This file
│
├── 📂 src/                      # Source code (Python backend)
│   ├── 📄 config.py            # Centralized configuration (Pydantic)
│   ├── 📄 __init__.py
│   │
│   ├── 📂 agents/              # Multi-Agent System
│   │   ├── 📄 base_agent.py            # Base class + self-critique + debate
│   │   ├── 📄 planner_agent.py         # Single-timeframe prediction agent
│   │   ├── 📄 multi_timeframe_planner.py  # 1D/1W/1M prediction agent
│   │   ├── 📄 validator_agent.py       # Validation + quick/deep modes
│   │   ├── 📄 backtesting_agent.py     # Historical pattern testing
│   │   ├── 📄 feedback_agent.py        # Learning loop & accuracy tracking
│   │   ├── 📄 orchestrator.py          # Agent coordination + debate trigger
│   │   ├── 📄 supervisor_agent.py      # Goal-oriented meta-agent
│   │   ├── 📄 agent_debate.py          # Multi-round debate mechanism
│   │   ├── 📄 agent_tools.py           # Autonomous tool definitions
│   │   ├── 📄 tool_enabled_agent.py    # ReAct-style tool-using agent
│   │   ├── 📄 agentic_workflow.py      # LangGraph state machine
│   │   ├── 📄 agentic_demo.py          # Verification demo script
│   │   └── 📄 test_agentic_features.py # Unit tests
│   │
│   ├── 📂 analysis/            # Market Analysis Engines
│   │   ├── 📄 technical.py             # RSI, MACD, BB, SMA, ADX, ATR
│   │   ├── 📄 patterns.py             # Candlestick & chart patterns
│   │   ├── 📄 sentiment.py            # News sentiment analysis
│   │   ├── 📄 key_levels.py           # Support/Resistance (Pivot, Fib, ATR)
│   │   ├── 📄 market_regime.py        # Trending/Ranging/Volatile detection
│   │   ├── 📄 mean_reversion.py       # S/R-based mean reversion signals
│   │   ├── 📄 pullback_detector.py    # Fibonacci pullback entry zones
│   │   ├── 📄 gap_detector.py         # Gap up/down pattern analysis
│   │   └── 📄 index_correlation.py    # NIFTY vs Bank NIFTY divergence
│   │
│   ├── 📂 data/                # Data Fetchers
│   │   ├── 📄 nifty_fetcher.py        # NIFTY 50 data (Yahoo Finance)
│   │   ├── 📄 global_markets.py       # S&P 500, Oil, Gold, USD/INR
│   │   ├── 📄 news_fetcher.py         # RSS news feed aggregator
│   │   ├── 📄 nifty_calendar.py       # India VIX, expiry dates, RBI events
│   │   └── 📄 fii_dii_fetcher.py      # FII/DII institutional flow data
│   │
│   ├── 📂 llm/                 # LLM Integration
│   │   ├── 📄 llm_factory.py          # Multi-provider LLM factory
│   │   ├── 📄 agent_personas.py       # Agent personality prompts
│   │   └── 📄 llm_logger.py           # Request/response logging
│   │
│   ├── 📂 trading/             # Trading Intelligence
│   │   ├── 📄 trade_quality.py        # Trade quality scoring (0-100)
│   │   ├── 📄 position_sizing.py      # Dynamic position sizing
│   │   ├── 📄 trade_management.py     # Stop loss & target management
│   │   └── 📄 trade_journal_db.py     # SQLite trade journal
│   │
│   ├── 📂 auth/                # Authentication
│   │   ├── 📄 manager.py             # Auth manager (signup, login, roles)
│   │   └── 📄 models.py              # User model with role-based access
│   │
│   ├── 📂 memory/              # RAG Memory
│   │   └── 📄 memory.py              # ChromaDB vector store
│   │
│   ├── 📂 confidence/          # Confidence Scoring
│   ├── 📂 feedback/            # Feedback Loop
│   ├── 📂 rules/               # Trading Rules Engine
│   ├── 📂 utils/               # Helper Utilities
│   │
│   └── 📂 api/                 # FastAPI Backend
│       ├── 📄 main.py                 # FastAPI app entry point
│       └── 📂 routers/
│           ├── 📄 market.py           # /api/v1/market endpoints
│           ├── 📄 analysis.py         # /api/v1/analysis endpoints
│           ├── 📄 auth.py             # /api/v1/auth endpoints
│           ├── 📄 rules.py            # /api/v1/rules endpoints
│           ├── 📄 journal.py          # /api/v1/journal endpoints
│           └── 📄 learning.py         # /api/v1/learning endpoints
│
├── 📂 dashboard/               # Streamlit Dashboard
│   ├── 📄 app.py                      # Main Streamlit application
│   ├── 📄 styles.py                   # Custom CSS styles
│   └── 📂 components/
│       ├── 📄 landing.py              # Public landing page
│       ├── 📄 auth_ui.py             # Login/signup UI
│       ├── 📄 analysis_ui.py         # Multi-timeframe results display
│       ├── 📄 agentic_status_ui.py   # Agentic event log & status
│       ├── 📄 llm_debug_ui.py        # LLM request/response debug (Admin)
│       ├── 📄 education_ui.py        # Trading education UI
│       ├── 📄 trading_education.py   # Education content engine
│       └── 📄 trade_journal_ui.py    # Trade journal interface
│
├── 📂 frontend/                # Standalone HTML/JS Frontend
│   ├── 📄 index.html                 # Main HTML page
│   ├── 📂 css/
│   │   └── 📄 style.css              # Styles (dark theme, glassmorphism)
│   └── 📂 js/
│       ├── 📄 app.js                  # Main application logic
│       ├── 📄 api.js                  # API client
│       ├── 📄 charts.js              # Chart rendering (Plotly)
│       ├── 📄 agentic.js             # Agentic features UI
│       ├── 📄 journal.js             # Trade journal UI
│       ├── 📄 rules.js               # Trading rules UI
│       └── 📄 learning.js            # Learning insights UI
│
├── 📂 data/                    # Runtime Data (auto-generated)
│   ├── 📄 predictions.json           # Stored predictions
│   ├── 📄 trading_rules.json         # Custom trading rules
│   ├── 📄 users.json                 # User accounts
│   ├── 📄 trade_journal.db           # SQLite trade journal
│   ├── 📄 nifty_cache.json           # Cached market data
│   └── 📂 memory_db/                 # ChromaDB vector store
│
└── 📂 docs/                    # Documentation
    ├── 📄 FEATURE_TRACKER.md         # Feature status tracker
    ├── 📄 FUNCTIONAL.md              # Functional specification
    ├── 📄 FUNCTIONAL_SPEC.md         # Detailed functional spec
    ├── 📄 TECHNICAL.md               # Technical documentation
    └── 📄 TECHNICAL_SPEC.md          # Detailed technical spec
```

---

## 📡 API Documentation

The FastAPI backend exposes RESTful endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/market/overview` | GET | Current NIFTY price, change, volume |
| `/api/v1/market/chart-data` | GET | OHLCV chart data |
| `/api/v1/analysis/run` | POST | Run full multi-agent analysis |
| `/api/v1/analysis/status` | GET | Get last analysis result |
| `/api/v1/auth/login` | POST | User login |
| `/api/v1/auth/signup` | POST | User registration |
| `/api/v1/rules/` | GET/POST | CRUD trading rules |
| `/api/v1/journal/` | GET/POST | CRUD trade journal entries |
| `/api/v1/learning/insights` | GET | Get learning insights |

**Interactive API docs:** http://localhost:8000/docs (Swagger UI)

---

## 🔧 Usage Examples

### Programmatic Usage

```python
from src.data import NiftyFetcher, GlobalMarketsFetcher
from src.analysis import TechnicalAnalyzer
from src.agents import AgentOrchestrator
from src.agents.base_agent import MarketContext

# Fetch data
nifty = NiftyFetcher()
df = nifty.fetch()
current = nifty.get_current_price()

# Run technical analysis
tech = TechnicalAnalyzer(df)
summary = tech.get_summary()

# Create context
context = MarketContext(
    nifty_price=current['current_price'],
    nifty_change_percent=current['change_percent'],
    technical_summary=summary,
    pattern_summary={},
    sentiment_summary={},
    global_markets={},
    news_headlines=[]
)

# Run multi-agent analysis
orchestrator = AgentOrchestrator()
orchestrator.set_historical_data(df)
result = orchestrator.run_full_analysis(context)

# Access results
for tf_key, tf_data in result['timeframes'].items():
    pred = tf_data['final_prediction']
    print(f"[{tf_key}] {pred['direction'].upper()} | "
          f"Confidence: {tf_data['final_confidence']*100:.0f}%")
```

### Verify Agentic Features

```bash
# Run the built-in agentic verification demo
source venv/bin/activate
python -m src.agents.agentic_demo
```

This validates all 8 agentic capabilities and prints pass/fail results.

---

## 🧪 Testing

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
python -m pytest src/agents/test_agentic_features.py -v

# Run the agentic demo (integration test)
python -m src.agents.agentic_demo
```

---

## 🤖 Agentic AI Features

The system goes beyond a simple pipeline with true agentic behaviors:

### 1. Conditional Routing
High-confidence predictions (≥75%) get **quick validation** (lightweight checks). Lower-confidence predictions get **deep validation** with counter-arguments and failure scenarios.

### 2. Self-Critique
Agents can reflect on their own output, identify blind spots, and revise their analysis before submitting — all without human intervention.

### 3. Agent Debate
When the Validator **strongly disagrees** with the Planner, a multi-round structured debate is triggered. Arguments are weighed, and a consensus (or conservative fallback) is reached.

### 4. Tool-Enabled Agents
Agents can autonomously decide to fetch live prices, search news, query memory, or calculate key levels using a **ReAct (Reason + Act)** loop.

### 5. LangGraph Workflow
A state-machine workflow with conditional edges:
- `plan → validate → finalize` (happy path)
- `plan → validate → reanalyze → validate → finalize` (disagreement path)
- Automatic finalization after max iterations or high confidence

### 6. Supervisor Agent
A meta-agent that:
- Interprets natural language queries into analysis goals
- Creates dynamic execution plans
- Assigns tasks to specialist agents
- Performs quality control on outputs

---

## ⚠️ Disclaimer

> **This tool is for educational and analytical purposes only.** It does not constitute financial advice. Stock market predictions are inherently uncertain. Always do your own research and consult with qualified financial advisors before making investment decisions. Past performance does not guarantee future results.

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Ravi Shankar**

---

Made with ❤️ for the Indian stock market community

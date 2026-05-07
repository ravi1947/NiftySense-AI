# NIFTY Multi-Agent Analysis System - Technical Documentation

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Module Specifications](#module-specifications)
3. [Data Flow](#data-flow)
4. [API Reference](#api-reference)
5. [Configuration](#configuration)
6. [Error Handling](#error-handling)

---

## System Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph UI["User Interface"]
        Dashboard["Streamlit Dashboard<br/>dashboard/app.py"]
    end
    
    subgraph Orchestration["Agent Orchestration Layer"]
        Orch["AgentOrchestrator"]
    end
    
    subgraph Agents["Multi-Agent System"]
        Planner["PlannerAgent"]
        Validator["ValidatorAgent"]
        Backtester["BacktestingAgent"]
        Feedback["FeedbackAgent"]
    end
    
    subgraph Analysis["Analysis Engine"]
        Technical["TechnicalAnalyzer"]
        Pattern["PatternRecognition"]
        Sentiment["SentimentAnalyzer"]
    end
    
    subgraph Data["Data Layer"]
        Nifty["NiftyFetcher"]
        Global["GlobalMarketsFetcher"]
        News["NewsFetcher"]
    end
    
    subgraph Confidence["Confidence System"]
        Scorer["ConfidenceScorer"]
        Consensus["ConsensusEngine"]
    end
    
    subgraph Storage["Persistence"]
        Cache["JSON Cache Files"]
        Predictions["predictions.json"]
        Learnings["learnings.json"]
    end
    
    Dashboard --> Orch
    Orch --> Planner --> Validator --> Backtester --> Feedback
    Orch --> Scorer
    Orch --> Consensus
    
    Planner --> Technical
    Planner --> Pattern
    Planner --> Sentiment
    
    Technical --> Nifty
    Pattern --> Nifty
    Sentiment --> News
    Backtester --> Nifty
    
    Nifty --> Cache
    Global --> Cache
    News --> Cache
    Feedback --> Predictions
    Feedback --> Learnings
```

### Technology Stack

| Layer | Technology | Version |
|-------|------------|---------|
| Runtime | Python | 3.9+ |
| Web Framework | Streamlit | 1.30+ |
| Data Fetching | yfinance | 0.2.37+ |
| Data Analysis | pandas, numpy | 2.0+ |
| Technical Indicators | Custom implementation | - |
| Visualization | Plotly | 5.18+ |
| Configuration | Pydantic | 2.0+ |
| LLM Integration | LangChain (optional) | 0.1+ |

---

## Module Specifications

### 1. Data Layer (`src/data/`)

#### NiftyFetcher
```python
class NiftyFetcher:
    """Fetches NIFTY 50 index data from Yahoo Finance."""
    
    def fetch(days: int = 365) -> pd.DataFrame
    def get_current_price() -> dict
    def get_summary(df: pd.DataFrame) -> dict
```

**Cache**: `data/nifty_cache.json` (1-hour expiry)

#### GlobalMarketsFetcher
```python
class GlobalMarketsFetcher:
    """Fetches correlated global market data."""
    
    def fetch(days: int = 90) -> dict[str, pd.DataFrame]
    def get_correlation_with_nifty(nifty_df: pd.DataFrame) -> dict
    def get_summary() -> dict
```

**Tracked Markets**: S&P 500, NASDAQ, Dow Jones, FTSE 100, Nikkei 225, Crude Oil, Gold, USD/INR

#### NewsFetcher
```python
class NewsFetcher:
    """Fetches financial news from RSS feeds."""
    
    def fetch(max_items: int = 50) -> list[NewsItem]
    def get_headlines(count: int = 10) -> list[str]
```

**Sources**: Economic Times, Moneycontrol, Business Standard

---

### 2. Analysis Engine (`src/analysis/`)

#### TechnicalAnalyzer
```python
class TechnicalAnalyzer:
    """Calculates technical indicators and generates signals."""
    
    def calculate_all() -> None
    def get_signals() -> dict
    def get_summary() -> dict
```

**Indicators Calculated**:
| Indicator | Parameters | Signal Logic |
|-----------|------------|--------------|
| SMA | 20, 50, 200 days | Price above = bullish |
| EMA | 12, 26 days | Similar to SMA |
| RSI | 14 periods | <30 oversold, >70 overbought |
| MACD | 12, 26, 9 | Signal line crossover |
| Bollinger Bands | 20, 2σ | Band breach signals |
| ATR | 14 periods | Volatility measure |
| OBV | - | Volume trend |

#### PatternRecognition
```python
class PatternRecognition:
    """Detects chart patterns in price data."""
    
    def detect_all_patterns() -> list[Pattern]
    def get_summary() -> dict
```

**Detected Patterns**:
- Double Top / Double Bottom
- Higher Highs / Higher Lows (Uptrend)
- Lower Highs / Lower Lows (Downtrend)
- Consolidation (Range-bound)
- Breakout / Breakdown

#### SentimentAnalyzer
```python
class SentimentAnalyzer:
    """Analyzes sentiment from news headlines."""
    
    def analyze_news_items(items: list[NewsItem]) -> dict
    def get_llm_prompt() -> str  # For optional LLM analysis
```

---

### 3. Agent System (`src/agents/`)

#### BaseAgent
```python
@dataclass
class AgentResponse:
    agent_name: str
    response_type: str
    content: dict
    confidence: float  # 0.0 to 1.0
    reasoning: str
    timestamp: str
    metadata: dict

@dataclass
class MarketContext:
    nifty_price: float
    nifty_change_percent: float
    technical_summary: dict
    pattern_summary: dict
    sentiment_summary: dict
    global_markets: dict
    news_headlines: list[str]
```

#### Agent Pipeline

```
PlannerAgent.analyze(context) 
    → AgentResponse(prediction)
        ↓
ValidatorAgent.analyze(context, prediction)
    → AgentResponse(validation)
        ↓
BacktestingAgent.analyze(context, prediction)
    → AgentResponse(historical_validation)
        ↓
FeedbackAgent.analyze(context)
    → AgentResponse(accuracy_metrics)
```

#### AgentOrchestrator
```python
class AgentOrchestrator:
    def run_full_analysis(context: MarketContext) -> dict
    def quick_prediction(context: MarketContext) -> dict
    def evaluate_past_predictions() -> dict
```

**Output Structure**:
```python
{
    "final_prediction": {
        "direction": "bullish|bearish|neutral",
        "current_price": float,
        "target_price_low": float,
        "target_price_high": float,
        "expected_change_percent": float,
        "supporting_factors": list[str],
        "risk_factors": list[str]
    },
    "final_confidence": float,  # 0.0-1.0
    "agent_responses": {
        "planner": {...},
        "validator": {...},
        "backtester": {...},
        "feedback": {...}
    },
    "summary": str
}
```

---

### 4. Confidence System (`src/confidence/`)

#### Confidence Scoring Formula

```
Final Score = Σ(weight × factor_score) + adjustments

Weights:
- Technical Consensus:    25%
- Agent Agreement:        25%
- Historical Patterns:    20%
- Sentiment Alignment:    15%
- Historical Accuracy:    15%

Adjustments:
- High Volatility:       -15% (if ATR% > 2)
- Counter-arguments:     -5% per argument
```

---

## Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant D as Dashboard
    participant O as Orchestrator
    participant P as Planner
    participant V as Validator
    participant B as Backtester
    participant F as Feedback
    
    U->>D: Click "Run Analysis"
    D->>O: run_full_analysis(context)
    
    O->>P: analyze(context)
    P-->>O: prediction
    
    O->>V: analyze(context, prediction)
    V-->>O: validation
    
    O->>B: analyze(context, prediction)
    B-->>O: historical_check
    
    O->>F: analyze(context)
    F-->>O: accuracy_metrics
    
    O->>F: store_prediction(final)
    O-->>D: complete_result
    D-->>U: Display prediction
```

---

## Configuration

### Environment Variables (`.env`)
```bash
LLM_PROVIDER=google          # or 'openai'
GOOGLE_API_KEY=your_key      # For Gemini
OPENAI_API_KEY=your_key      # For GPT-4
NEWS_API_KEY=optional_key    # Optional
```

### Settings (`src/config.py`)
```python
class Settings:
    prediction_horizon_days: int = 30
    min_confidence_threshold: float = 0.3
    
    # Data settings
    nifty_symbol: str = "^NSEI"
    lookback_days: int = 365
    cache_hours: int = 1
    
    # Confidence weights
    technical_weight: float = 0.25
    agent_agreement_weight: float = 0.25
    historical_pattern_weight: float = 0.20
    sentiment_weight: float = 0.15
    historical_accuracy_weight: float = 0.15
```

---

## Error Handling

| Error Type | Handling | Fallback |
|------------|----------|----------|
| API Failure (yfinance) | Retry 3x, use cache | Return cached data |
| LLM Timeout | 30s timeout | Rule-based analysis |
| Invalid Data | Validation via Pydantic | Skip indicator |
| No Historical Match | Log warning | Use 50% base confidence |

---

## File Structure

```
tachyon-supernova/
├── src/
│   ├── __init__.py
│   ├── config.py              # Pydantic settings
│   ├── data/
│   │   ├── nifty_fetcher.py   # NIFTY data
│   │   ├── global_markets.py  # Global indices
│   │   └── news_fetcher.py    # RSS news
│   ├── analysis/
│   │   ├── technical.py       # Indicators
│   │   ├── patterns.py        # Chart patterns
│   │   └── sentiment.py       # News sentiment
│   ├── agents/
│   │   ├── base_agent.py      # Abstract base
│   │   ├── planner_agent.py   # Predictions
│   │   ├── validator_agent.py # Critique
│   │   ├── backtesting_agent.py
│   │   ├── feedback_agent.py  # Learning
│   │   └── orchestrator.py    # Coordinator
│   ├── confidence/
│   │   ├── scorer.py          # Multi-factor
│   │   └── consensus.py       # Agent agreement
│   ├── feedback/
│   │   ├── tracker.py
│   │   ├── evaluator.py
│   │   └── learner.py
│   └── utils/
│       └── helpers.py
├── dashboard/
│   └── app.py                 # Streamlit UI
├── data/                      # Cache & storage
├── docs/
│   ├── TECHNICAL.md           # This file
│   └── FUNCTIONAL.md
└── tests/
```

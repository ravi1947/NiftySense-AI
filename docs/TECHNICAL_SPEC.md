# 🔧 Technical Specification

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           NIFTY ANALYZER ARCHITECTURE                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                  │
│  │   LANDING   │    │    USER     │    │   ADMIN     │                  │
│  │    PAGE     │    │  DASHBOARD  │    │  DASHBOARD  │                  │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘                  │
│         │                  │                  │                          │
│         └──────────────────┼──────────────────┘                          │
│                            │                                             │
│                            ▼                                             │
│               ┌────────────────────────┐                                 │
│               │   AUTHENTICATION       │                                 │
│               │   (Streamlit Auth)     │                                 │
│               └───────────┬────────────┘                                 │
│                           │                                              │
│                           ▼                                              │
│               ┌────────────────────────┐                                 │
│               │   AGENT ORCHESTRATOR   │                                 │
│               └───────────┬────────────┘                                 │
│                           │                                              │
│         ┌─────────────────┼─────────────────┐                           │
│         ▼                 ▼                 ▼                            │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐                    │
│  │  PLANNER    │   │  VALIDATOR  │   │  BACKTESTER │                    │
│  │   AGENT     │   │    AGENT    │   │    AGENT    │                    │
│  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘                    │
│         │                 │                 │                            │
│         └─────────────────┼─────────────────┘                           │
│                           │                                              │
│         ┌─────────────────┼─────────────────┐                           │
│         ▼                 ▼                 ▼                            │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐                    │
│  │   RULES     │   │    RAG      │   │    LLM      │                    │
│  │   ENGINE    │   │   MEMORY    │   │   FACTORY   │                    │
│  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘                    │
│         │                 │                 │                            │
│         ▼                 ▼                 ▼                            │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐                    │
│  │ rules.json  │   │  ChromaDB   │   │ Gemini/Groq │                    │
│  └─────────────┘   └─────────────┘   └─────────────┘                    │
│                                                                          │
│         ┌─────────────────────────────────────┐                         │
│         ▼                                     ▼                          │
│  ┌─────────────────────┐           ┌─────────────────────┐              │
│  │   DATA FETCHERS     │           │   ANALYSIS ENGINES  │              │
│  ├─────────────────────┤           ├─────────────────────┤              │
│  │ • NiftyFetcher      │           │ • TechnicalAnalyzer │              │
│  │ • GlobalMarkets     │           │ • PatternRecognition│              │
│  │ • NewsFetcher       │           │ • SentimentAnalyzer │              │
│  └─────────────────────┘           └─────────────────────┘              │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| **UI** | Streamlit | 1.28+ | Dashboard framework |
| **Backend** | Python | 3.9+ | Core logic |
| **Database** | JSON files | - | Predictions, rules |
| **Vector DB** | ChromaDB | 0.4+ | RAG memory |
| **LLM** | LangChain | 0.1+ | LLM abstraction |
| **Data** | yfinance | 0.2+ | Market data |
| **Charts** | Plotly | 5.0+ | Visualizations |
| **Auth** | streamlit-authenticator | 0.2+ | User auth |

---

## Directory Structure

```
tachyon-supernova/
├── dashboard/
│   ├── app.py              # Main Streamlit app
│   ├── pages/              # Multi-page support (future)
│   │   ├── landing.py
│   │   ├── user_dashboard.py
│   │   └── admin_dashboard.py
│   └── components/         # Reusable UI components
│       ├── auth.py
│       ├── prediction_card.py
│       └── charts.py
│
├── src/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py       # Base class + MarketContext
│   │   ├── planner_agent.py    # Makes predictions
│   │   ├── validator_agent.py  # Validates & scores
│   │   ├── backtesting_agent.py
│   │   ├── feedback_agent.py   # Tracks accuracy
│   │   └── orchestrator.py     # Coordinates agents
│   │
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── technical.py        # Indicators
│   │   ├── patterns.py         # Pattern recognition
│   │   └── sentiment.py        # News sentiment
│   │
│   ├── data/
│   │   ├── __init__.py
│   │   ├── nifty_fetcher.py
│   │   ├── global_markets.py
│   │   └── news_fetcher.py
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   └── memory.py           # RAG with ChromaDB
│   │
│   ├── rules/
│   │   ├── __init__.py
│   │   └── engine.py           # Rules engine
│   │
│   ├── auth/                   # NEW: Authentication
│   │   ├── __init__.py
│   │   ├── models.py           # User, Role models
│   │   └── manager.py          # Auth operations
│   │
│   ├── notifications/          # NEW: Alerts
│   │   ├── __init__.py
│   │   └── email.py            # Email sender
│   │
│   ├── llm_factory.py          # LLM provider abstraction
│   └── config.py               # Settings management
│
├── data/
│   ├── predictions.json        # Stored predictions
│   ├── learnings.json          # Learning insights
│   ├── rules.json              # Custom rules
│   ├── users.json              # User database (NEW)
│   └── memory_db/              # ChromaDB storage
│
├── docs/
│   ├── FEATURE_TRACKER.md
│   ├── FUNCTIONAL_SPEC.md
│   └── TECHNICAL_SPEC.md
│
├── tests/
│   └── ...
│
├── .env                        # Secrets (not in git)
├── .env.example
├── requirements.txt
└── README.md
```

---

## Data Models

### User Model
```python
@dataclass
class User:
    id: str                     # UUID
    username: str               # Unique
    email: str                  # For notifications
    password_hash: str          # bcrypt hash
    role: str                   # 'super_admin', 'admin', 'user'
    created_at: str             # ISO datetime
    last_login: Optional[str]
    alert_preferences: dict     # Email settings
    is_active: bool
```

### Prediction Model (Enhanced)
```python
@dataclass
class Prediction:
    id: str
    created_at: str
    asset: str                  # 'NIFTY', 'BANKNIFTY', 'RELIANCE'
    timeframe: str              # '1d', '1w', '1m'
    direction: str              # 'bullish', 'bearish', 'neutral'
    confidence: float           # 0.0 - 1.0
    quality_grade: str          # 'A+', 'A', 'B', 'C', 'F'
    quality_score: float        # 0-100
    current_price: float
    entry_low: float
    entry_high: float
    stop_loss: float
    target_1: float
    target_1_prob: float
    target_2: float
    target_2_prob: float
    target_3: float
    target_3_prob: float
    valid_until: str            # Expiry date
    supporting_factors: list[str]
    risk_factors: list[str]
    status: str                 # 'active', 'evaluated', 'expired'
    outcome: Optional[dict]     # Filled after evaluation
```

### Quality Score Components
```python
@dataclass
class QualityScore:
    technical_confluence: float  # 0-25
    pattern_strength: float      # 0-20
    volume_confirmation: float   # 0-15
    global_alignment: float      # 0-15
    sentiment_support: float     # 0-15
    rag_validation: float        # 0-10
    total: float                 # 0-100
    grade: str                   # A+, A, B, C, F
```

---

## API Design (Internal)

### AgentOrchestrator Methods

```python
class AgentOrchestrator:
    def run_full_analysis(
        self, 
        context: MarketContext,
        timeframes: list[str] = ['1d', '1w', '1m']
    ) -> dict:
        """Run analysis for multiple timeframes."""
        
    def run_single_analysis(
        self,
        context: MarketContext,
        timeframe: str
    ) -> Prediction:
        """Run analysis for single timeframe."""
```

### KeyLevelsEngine Methods

```python
class KeyLevelsEngine:
    def calculate_entry_zone(
        self, 
        current_price: float,
        direction: str,
        atr: float
    ) -> tuple[float, float]:
        """Calculate optimal entry range."""
        
    def calculate_stop_loss(
        self,
        entry_price: float,
        direction: str,
        atr: float,
        support_resistance: list[float]
    ) -> float:
        """Calculate stop-loss based on ATR and S/R."""
        
    def calculate_targets(
        self,
        entry_price: float,
        stop_loss: float,
        direction: str,
        resistance_levels: list[float]
    ) -> list[dict]:
        """Calculate T1, T2, T3 with probabilities."""
```

### QualityScorer Methods

```python
class QualityScorer:
    def score_setup(
        self,
        technical_signals: dict,
        pattern_signals: dict,
        sentiment: dict,
        global_context: dict,
        rag_matches: list[dict]
    ) -> QualityScore:
        """Calculate quality score for a setup."""
```

---

## Authentication Flow

```python
# .env file
SUPER_ADMIN_USERNAME=ravi1947
SUPER_ADMIN_PASSWORD_HASH=$2b$12$... (bcrypt hash)

# Startup: Create super admin if not exists
def initialize_auth():
    if not user_exists(os.getenv('SUPER_ADMIN_USERNAME')):
        create_super_admin(
            username=os.getenv('SUPER_ADMIN_USERNAME'),
            password_hash=os.getenv('SUPER_ADMIN_PASSWORD_HASH')
        )
```

### Session Management
```python
# Streamlit session state
st.session_state.user = None
st.session_state.role = 'guest'
st.session_state.view_mode = 'user'  # or 'admin' (for super admin toggle)
```

---

## Optimized Agent Flow

```python
def run_optimized_analysis(context: MarketContext) -> Prediction:
    # Step 1: Fast rule-based signals
    rule_signals = rules_engine.evaluate(context)
    # Output: {bullish: 5, bearish: 2, score: 0.71}
    
    # Step 2: RAG historical context
    similar_scenarios = memory.find_similar(context, limit=5)
    # Output: [{date, scenario, outcome, accuracy}]
    
    # Step 3: LLM synthesis
    llm_prompt = f"""
    Technical Signals: {rule_signals}
    Historical Similar Cases: {similar_scenarios}
    Current News: {context.news}
    
    Task: Review the rule-based signals. Identify any gaps.
    Provide final prediction with reasoning.
    """
    llm_response = llm.invoke(llm_prompt)
    
    # Step 4: Validate and score
    confidence = validator.score(llm_response, rule_signals)
    quality = quality_scorer.score(...)
    
    # Step 5: Calculate levels
    levels = levels_engine.calculate(context, llm_response.direction)
    
    return Prediction(...)
```

---

## Database Schema (JSON)

### users.json
```json
[
  {
    "id": "uuid-1",
    "username": "ravi1947",
    "email": "ravi@example.com",
    "password_hash": "$2b$12$...",
    "role": "super_admin",
    "created_at": "2026-02-05T00:00:00",
    "is_active": true
  }
]
```

### predictions.json (Enhanced)
```json
[
  {
    "id": "pred_20260205_0930",
    "asset": "NIFTY",
    "timeframe": "1w",
    "direction": "bullish",
    "confidence": 0.78,
    "quality_grade": "A",
    "quality_score": 82,
    "entry_low": 25650,
    "entry_high": 25700,
    "stop_loss": 25480,
    "targets": [
      {"level": 25950, "probability": 0.75},
      {"level": 26150, "probability": 0.55},
      {"level": 26400, "probability": 0.35}
    ],
    "valid_until": "2026-02-12",
    "status": "active"
  }
]
```

---

## Environment Variables

```bash
# .env

# Super Admin (Required)
SUPER_ADMIN_USERNAME=ravi1947
SUPER_ADMIN_PASSWORD_HASH=$2b$12$...

# LLM Providers (At least one required)
GOOGLE_API_KEY=
OPENAI_API_KEY=
GROQ_API_KEY=

# Email (Optional, for alerts)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=

# App Settings
DEBUG=false
LOG_LEVEL=INFO
```

---

## Security Considerations

1. **Password Storage**: bcrypt with salt (never plaintext)
2. **API Keys**: Only in `.env`, never in code or git
3. **Admin Signup**: Not public, only via Super Admin
4. **Session**: Streamlit session state (httponly cookies)
5. **CORS**: Not applicable (Streamlit handles)
6. **Rate Limiting**: Future consideration for API

---

## Performance Targets

| Operation | Target | Current |
|-----------|--------|---------|
| Page load | < 2s | ~3s |
| Full analysis | < 30s | ~15s |
| Single timeframe | < 10s | ~5s |
| RAG query | < 1s | ~0.5s |
| Rule evaluation | < 100ms | ~50ms |

---

*Last Updated: 2026-02-05*

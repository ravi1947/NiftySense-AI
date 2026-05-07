# 📖 Functional Specification

## Product Overview

**Name**: NIFTY Multi-Agent Market Analyzer  
**Purpose**: AI-powered market movement prediction system for swing/positional trading  
**Target User**: Part-time traders who trade on Kite, need accurate forecasts  
**Goal**: Enable steady income through high-confidence, actionable predictions

---

## User Roles

| Role | Description | Access Level |
|------|-------------|--------------|
| **Super Admin** | System owner (ravi1947) | Full access, can switch views |
| **Admin** | Team members | Admin dashboard, cannot create admins |
| **User** | Regular users | User dashboard, predictions |
| **Guest** | Not logged in | Landing page only |

---

## Page Descriptions

### 1. Landing Page (Public)

**Purpose**: Marketing page to showcase product value

**Sections**:
- Hero banner with tagline
- Key features list
- Sample prediction (demo/blurred)
- Accuracy statistics
- Testimonials (future)
- Login/Signup buttons

**No access to**: Actual predictions without login

---

### 2. User Dashboard

**Purpose**: View predictions and track accuracy

**Tabs**:

#### 2.1 Today's Analysis
- Current NIFTY price and change
- Multi-timeframe predictions:
  - **Intraday** (if strong signal)
  - **Swing** (3-7 days)
  - **Positional** (2-4 weeks)
- Each prediction shows:
  - Direction (Bullish/Bearish/Neutral)
  - Confidence score
  - Quality grade (A+, A, B, C, F)
  - Entry zone
  - Stop-loss level
  - Target 1/2/3 with probabilities
- "Refresh Analysis" button

#### 2.2 Historical Accuracy
- Win rate by timeframe
- Win rate by quality grade
- Monthly P&L (hypothetical)
- Accuracy trend chart

#### 2.3 My Alerts
- Alert preferences (email)
- Alert history
- Confidence threshold setting

#### 2.4 Learning Insights
- Recent prediction evaluations
- Pattern discoveries
- System improvement suggestions

---

### 3. Admin Dashboard

**Includes everything in User Dashboard, plus:**

#### 3.1 Agent Configuration
- LLM provider selection
- Model settings
- Agent persona weights

#### 3.2 Trading Rules Management
- View all rules
- Enable/disable rules
- Create custom rules
- Delete custom rules
- Import/export rules

#### 3.3 RAG Memory Management
- Memory count
- Clear memory
- View sample memories
- Trigger historical backfill

#### 3.4 User Management
- View registered users
- Promote to Admin
- Deactivate users

#### 3.5 System Settings
- Email configuration
- Logging level
- Cache management

---

## Core Workflows

### Workflow 1: User Views Prediction

```
User opens dashboard
    │
    ▼
System checks last analysis time
    │
    ├── Recent (< 4 hours) → Show cached
    └── Stale → Auto-refresh
                    │
                    ▼
            Fetch latest data
                    │
                    ▼
            Run agent analysis
                    │
                    ▼
            Display predictions
```

### Workflow 2: Generate Multi-Timeframe Prediction

```
Trigger: User clicks "Run Analysis" or scheduled job
    │
    ▼
For each timeframe (1d, 1w, 1m):
    │
    ├── 1. Rule Engine evaluates signals
    │
    ├── 2. RAG queries similar past scenarios
    │
    ├── 3. LLM synthesizes prediction
    │       └── Input: Rules + RAG + News + Technicals
    │
    ├── 4. Validator assigns confidence
    │
    ├── 5. Quality scorer grades setup (A+/A/B/C/F)
    │
    └── 6. Store prediction for future evaluation
                    │
                    ▼
            Display all timeframe results
                    │
                    ▼
            If any A+ setup → Queue email alert
```

### Workflow 3: Prediction Evaluation

```
Daily job (after market close):
    │
    ▼
Find predictions that reached expiry date
    │
    ▼
Fetch actual price at expiry
    │
    ▼
Compare prediction vs actual:
    ├── Direction correct? (Bullish/Bearish)
    ├── Target 1 reached?
    ├── Target 2 reached?
    └── Stop-loss hit?
            │
            ▼
    Store outcome in:
    ├── Accuracy tracker
    └── RAG memory (for future learning)
```

### Workflow 4: Email Alert

```
Prediction generated with quality A+
    │
    ▼
Check user alert preferences
    │
    ├── Alerts disabled → Skip
    └── Alerts enabled
            │
            ▼
        Format email:
        ├── Subject: "🚀 High-Confidence NIFTY Setup: [Direction]"
        ├── Body: Entry, SL, Targets
        └── Disclaimer
                │
                ▼
            Send via email service
                │
                ▼
            Log in alert history
```

---

## Prediction Output Format

### Single Timeframe Prediction

```
┌─────────────────────────────────────────────────────────────┐
│  NIFTY 50 SWING PREDICTION (3-7 Days)                       │
│  Generated: 05 Feb 2026, 09:30 AM                           │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Direction:    🚀 BULLISH                                    │
│  Confidence:   78%                                           │
│  Quality:      ⭐ A (Strong Setup)                           │
│                                                              │
│  Current:      ₹25,744                                       │
│                                                              │
│  📥 Entry Zone:    ₹25,650 - ₹25,700                        │
│  🛑 Stop Loss:     ₹25,480 (-1.0%)                          │
│                                                              │
│  🎯 Target 1:      ₹25,950 (+0.8%)  | Prob: 75%             │
│  🎯 Target 2:      ₹26,150 (+1.6%)  | Prob: 55%             │
│  🎯 Target 3:      ₹26,400 (+2.5%)  | Prob: 35%             │
│                                                              │
│  Valid Until: 12 Feb 2026                                    │
│                                                              │
│  📊 Supporting Factors:                                      │
│     • RSI showing bullish divergence                         │
│     • Price above 20 SMA                                     │
│     • FII net buyers last 3 sessions                        │
│                                                              │
│  ⚠️ Risk Factors:                                           │
│     • Global markets weak                                    │
│     • RBI policy meeting next week                          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Quality Grading Criteria

| Grade | Score | Meaning | Expected Win Rate |
|-------|-------|---------|-------------------|
| A+ | 90-100 | Exceptional setup | 80%+ |
| A | 80-89 | Strong setup | 70-80% |
| B | 70-79 | Decent setup | 60-70% |
| C | 60-69 | Weak setup | 50-60% |
| F | <60 | Skip | <50% |

**Scoring Factors**:
1. Technical confluence (25%)
2. Pattern strength (20%)
3. Volume confirmation (15%)
4. Global context alignment (15%)
5. Sentiment support (15%)
6. RAG validation (10%)

---

## Data Refresh Schedule

| Data | Frequency | Source |
|------|-----------|--------|
| NIFTY price | On-demand | Yahoo Finance |
| Global markets | On-demand | Yahoo Finance |
| News | Every 4 hours | RSS feeds |
| Analysis | On-demand + daily 9 AM | Internal |
| Prediction evaluation | Daily 4 PM | Internal |

---

## Constraints & Limitations

1. **No real-time streaming** — Swing trading doesn't need tick data
2. **No order execution** — User trades manually on Kite
3. **No F&O analytics** — Equity/Index focus only
4. **15-min data delay** — Yahoo Finance limitation
5. **Single market** — India (NIFTY) focus initially

---

*Last Updated: 2026-02-05*

# NIFTY Multi-Agent Analysis System - Functional Documentation

## Overview

The NIFTY Multi-Agent Analysis System is an AI-powered tool designed to analyze NIFTY 50 index movements and generate 1-month price predictions with confidence ratings. The system uses a multi-agent architecture where specialized agents collaborate to produce reliable forecasts.

---

## User Guide

### Getting Started

#### Prerequisites
- Python 3.9 or higher
- Internet connection (for data fetching)
- Optional: Google Gemini or OpenAI API key for enhanced AI analysis

#### Installation
```bash
cd tachyon-supernova
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### Running the Dashboard
```bash
streamlit run dashboard/app.py
```
Open http://localhost:8501 in your browser.

---

## Features

### 1. Market Overview
The dashboard displays real-time market data including:

| Metric | Description |
|--------|-------------|
| Current Price | Latest NIFTY 50 index value |
| Daily Change | Today's price movement (₹ and %) |
| Week/Month/YTD Change | Historical performance |
| 52-Week High/Low | Annual price range |
| Volatility | Average True Range percentage |

### 2. Price Charts
Interactive candlestick charts showing:
- Price action with volume
- Moving averages (20-day, 50-day)
- RSI indicator with overbought/oversold zones

### 3. AI-Powered Predictions

#### Prediction Output
When you run a full analysis, you receive:

```
Direction: BULLISH / BEARISH / NEUTRAL
Confidence: 0-100%
Target Range: ₹XX,XXX - ₹XX,XXX (1 month)
Expected Change: +X.X% / -X.X%
```

#### Supporting Information
- **Key Factors**: Reasons supporting the prediction
- **Risk Factors**: Potential threats to the forecast
- **Historical Success Rate**: How often similar predictions were correct

### 4. Agent Analysis Details
View the reasoning from each AI agent:

| Agent | Role |
|-------|------|
| 📋 Planner | Creates initial prediction based on all data |
| ✅ Validator | Critiques prediction, identifies weaknesses |
| 🔬 Backtester | Checks against historical patterns |
| 🔄 Feedback | Provides accuracy metrics from past predictions |

### 5. Learning Insights
The system tracks its prediction history and displays:
- Total predictions made
- Accuracy rate
- Recent successes and failures
- Improvement recommendations

---

## How the Analysis Works

### Step 1: Data Collection
The system fetches:
1. **NIFTY 50 Data**: 1 year of daily price data
2. **Global Markets**: S&P 500, NASDAQ, Crude Oil, Gold correlations
3. **News Headlines**: Latest financial news from Indian sources

### Step 2: Technical Analysis
Calculates indicators:
- **Trend Indicators**: Moving averages, MACD
- **Momentum**: RSI, rate of change
- **Volatility**: Bollinger Bands, ATR
- **Volume**: On-Balance Volume

### Step 3: Pattern Recognition
Detects chart patterns:
- Double tops/bottoms
- Trend continuation
- Breakout/breakdown signals
- Consolidation ranges

### Step 4: Multi-Agent Analysis

```
┌─────────────┐
│   Planner   │  ← Analyzes all data, creates prediction
└──────┬──────┘
       ↓
┌─────────────┐
│  Validator  │  ← Critiques, adjusts confidence
└──────┬──────┘
       ↓
┌─────────────┐
│ Backtester  │  ← Compares to historical patterns
└──────┬──────┘
       ↓
┌─────────────┐
│  Feedback   │  ← Adds accuracy context
└─────────────┘
```

### Step 5: Confidence Calculation
Final confidence is computed from:

| Factor | Weight | Description |
|--------|--------|-------------|
| Technical Signals | 25% | Alignment of indicators |
| Agent Agreement | 25% | Consensus between agents |
| Historical Patterns | 20% | Past performance of similar setups |
| Market Sentiment | 15% | News and global market mood |
| Track Record | 15% | System's historical accuracy |

---

## Use Cases

### 1. Daily Market Analysis
- Open dashboard each morning
- Review current technical signals
- Check global market sentiment
- Make informed trading decisions

### 2. Monthly Prediction Tracking
- Run full analysis at month start
- System stores prediction automatically
- Evaluate accuracy at month end
- System learns from outcomes

### 3. Technical Signal Monitoring
- View RSI for overbought/oversold
- Check support/resistance levels
- Monitor moving average crossovers
- Identify chart patterns

---

## Confidence Levels

| Level | Score | Meaning |
|-------|-------|---------|
| 🟢 High | 70-85% | Strong conviction, multiple confirmations |
| 🟡 Medium | 50-70% | Moderate conviction, some uncertainty |
| 🔴 Low | 30-50% | Weak conviction, conflicting signals |

> **Note**: Confidence above 85% or below 30% is rare by design.

---

## Understanding Predictions

### Direction
- **Bullish**: Expects price to increase
- **Bearish**: Expects price to decrease
- **Neutral**: Expects sideways movement (< 3% change)

### Target Range
The low-high range represents:
- **Low**: Conservative target if momentum weakens
- **High**: Optimistic target if momentum strengthens

### Risk Factors
Common risks flagged:
- High market volatility
- Major economic events pending
- Conflicting technical signals
- Global market uncertainty
- Low historical success rate for pattern

---

## Optional: LLM-Enhanced Analysis

### Setup
Add your API key to `.env`:
```
GOOGLE_API_KEY=your_key_here
```
or
```
OPENAI_API_KEY=your_key_here
```

### Benefits
With LLM enabled:
- More nuanced text analysis
- Better news sentiment interpretation
- Richer reasoning explanations
- Context-aware predictions

### Without LLM
System works fully without API keys using:
- Rule-based technical analysis
- Keyword-based sentiment scoring
- Pattern matching algorithms

---

## Limitations & Disclaimers

### What This System Does NOT Do
❌ Provide financial advice  
❌ Guarantee prediction accuracy  
❌ Account for breaking news in real-time  
❌ Consider fundamental analysis (earnings, valuations)  
❌ Factor in macroeconomic policy changes  

### Important Notes
- Past performance does not guarantee future results
- Market conditions can change rapidly
- Always use multiple sources for investment decisions
- This is an educational/research tool

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| "No data fetched" | Check internet connection |
| Dashboard not loading | Ensure port 8501 is free |
| Old data showing | Clear cache in `data/` folder |
| LLM not working | Verify API key in `.env` |

### Data Refresh
- Market data: Cached for 1 hour
- News: Cached for 30 minutes
- Click "Refresh Data" button to force update

---

## Glossary

| Term | Definition |
|------|------------|
| RSI | Relative Strength Index - momentum indicator (0-100) |
| MACD | Moving Average Convergence Divergence - trend indicator |
| Bollinger Bands | Volatility bands around moving average |
| ATR | Average True Range - volatility measure |
| OBV | On-Balance Volume - volume trend indicator |
| Support | Price level where buying pressure typically increases |
| Resistance | Price level where selling pressure typically increases |
| Backtesting | Testing strategy against historical data |

---

## Contact & Support

For issues or suggestions, please open an issue in the repository.

---

**Last Updated**: February 2026

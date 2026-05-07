from fastapi import APIRouter, HTTPException
from src.data import NiftyFetcher
from src.analysis import MarketRegimeDetector, TechnicalAnalyzer
from src.data.nifty_calendar import NiftyCalendar
from datetime import date
import pandas as pd

router = APIRouter()
nifty_fetcher = NiftyFetcher()

@router.get("/nifty")
async def get_nifty_data():
    """Get current NIFTY 50 data and summary."""
    try:
        df = nifty_fetcher.fetch()
        if df is None or df.empty:
            raise HTTPException(status_code=500, detail="Failed to fetch NIFTY data")
        
        current = nifty_fetcher.get_current_price()
        summary = nifty_fetcher.get_summary(df)
        
        # Volume analysis
        avg_vol = summary['avg_volume']
        today_vol = int(df['Volume'].iloc[-1]) if 'Volume' in df.columns else avg_vol
        rel_volume = today_vol / avg_vol if avg_vol > 0 else 1.0
        
        if rel_volume >= 1.5:
            vol_interpretation = "High conviction ✅"
        elif rel_volume >= 0.8:
            vol_interpretation = "Normal activity"
        else:
            vol_interpretation = "Low conviction ⚠️"
        
        return {
            "current": current,
            "summary": summary,
            "volume_analysis": {
                "today_volume": today_vol,
                "avg_volume": avg_vol,
                "relative_volume": round(rel_volume, 2),
                "interpretation": vol_interpretation
            },
            "timestamp": date.today().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/regime")
async def get_market_regime():
    """Get current market regime and warnings."""
    try:
        df = nifty_fetcher.fetch(days=180)
        detector = MarketRegimeDetector(df)
        regime = detector.detect_regime()
        
        today = date.today()
        warnings = NiftyCalendar.get_market_warnings(today)
        expiry_date, days_until = NiftyCalendar.get_monthly_expiry(today)
        
        return {
            "regime": {
                "regime": regime.regime,
                "regime_strength": regime.regime_strength,
                "adx": regime.adx,
                "adx_trend": regime.adx_trend,
                "trend_direction": regime.trend_direction,
                "recommended_strategy": regime.recommended_strategy,
                "position_size_multiplier": regime.position_size_multiplier,
                "description": regime.description,
                "warnings": regime.warnings
            },
            "calendar_warnings": [w.to_dict() for w in warnings],
            "expiry": {
                "date": expiry_date.isoformat(),
                "days_until": days_until
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/chart")
async def get_chart_data():
    """Get OHLCV chart data with technical indicators for Plotly."""
    try:
        df = nifty_fetcher.fetch()
        analyzer = TechnicalAnalyzer(df)
        analyzed = analyzer.df.tail(90)
        
        # Build chart data
        records = []
        for idx, row in analyzed.iterrows():
            record = {
                "date": idx.strftime("%Y-%m-%d"),
                "open": round(float(row['Open']), 2),
                "high": round(float(row['High']), 2),
                "low": round(float(row['Low']), 2),
                "close": round(float(row['Close']), 2),
                "volume": int(row['Volume']) if pd.notna(row.get('Volume', None)) else 0,
            }
            # Add indicators if available
            for col in ['SMA_20', 'SMA_50', 'RSI', 'MACD', 'MACD_Signal', 'BB_Upper', 'BB_Lower', 'BB_Middle']:
                if col in analyzed.columns and pd.notna(row.get(col, None)):
                    record[col.lower()] = round(float(row[col]), 2)
            records.append(record)
        
        # Get technical summary
        tech_summary = analyzer.get_summary()
        
        return {
            "chart_data": records,
            "technical_summary": tech_summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

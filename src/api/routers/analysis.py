from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import date
import json
import numpy as np

def sanitize(obj):
    """Recursively convert numpy types to Python types for JSON serialization."""
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [sanitize(v) for v in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif hasattr(obj, 'isoformat'):
        return obj.isoformat()
    return obj

router = APIRouter()

class AnalysisRequest(BaseModel):
    mode: str = "rule_based"
    provider: Optional[str] = None
    api_key: Optional[str] = None

@router.post("/run")
async def run_analysis(request: AnalysisRequest):
    """Run multi-agent analysis matching the Streamlit dashboard workflow."""
    try:
        from src.data import NiftyFetcher, GlobalMarketsFetcher, NewsFetcher
        from src.analysis import TechnicalAnalyzer, PatternRecognition, SentimentAnalyzer
        from src.agents import AgentOrchestrator, MarketContext
        
        # Fetch all data
        nifty_fetcher = NiftyFetcher()
        global_fetcher = GlobalMarketsFetcher()
        news_fetcher = NewsFetcher()
        
        nifty_df = nifty_fetcher.fetch()
        nifty_current = nifty_fetcher.get_current_price()
        global_markets = global_fetcher.get_summary()
        news = news_fetcher.fetch()
        
        # Run analysis
        tech_analyzer = TechnicalAnalyzer(nifty_df)
        pattern_analyzer = PatternRecognition(nifty_df)
        sentiment_analyzer = SentimentAnalyzer()
        
        # Create market context
        context = MarketContext(
            nifty_price=nifty_current['current_price'],
            nifty_change_percent=nifty_current['change_percent'],
            technical_summary=tech_analyzer.get_summary(),
            pattern_summary=pattern_analyzer.get_summary(),
            sentiment_summary=sentiment_analyzer.analyze_news_items(news),
            global_markets=global_markets,
            news_headlines=[item.title for item in news[:10]]
        )
        
        # Set up LLM client if needed
        llm_client = None
        if request.mode in ["llm", "hybrid"] and request.api_key:
            if request.provider == "google_gemini":
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm_client = ChatGoogleGenerativeAI(
                    model="gemini-1.5-flash",
                    google_api_key=request.api_key
                )
            elif request.provider == "openai":
                from langchain_openai import ChatOpenAI
                llm_client = ChatOpenAI(
                    model="gpt-4-turbo-preview",
                    openai_api_key=request.api_key
                )
            elif request.provider == "groq":
                from langchain_groq import ChatGroq
                llm_client = ChatGroq(
                    model_name="llama-3.3-70b-versatile",
                    groq_api_key=request.api_key,
                    temperature=0.3
                )
        
        # Run orchestrator
        orchestrator = AgentOrchestrator(llm_client, mode=request.mode)
        orchestrator.set_historical_data(nifty_df)
        result = orchestrator.run_full_analysis(context)
        
        return JSONResponse(content=sanitize({
            "status": "success",
            "result": result
        }))
        
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{traceback.format_exc()}")

@router.get("/history")
async def get_analysis_history():
    """Get historical analysis results."""
    return {"history": []}

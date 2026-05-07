"""Configuration management for the NIFTY Analysis System."""

import os
from pathlib import Path
from typing import Literal, Optional, Dict
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)


class LLMConfig(BaseModel):
    """LLM configuration."""
    provider: Literal["google", "openai", "groq"] = Field(
        default_factory=lambda: os.getenv("LLM_PROVIDER", "google")
    )
    google_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("GOOGLE_API_KEY")
    )
    openai_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY")
    )
    groq_api_key: Optional[str] = Field(
        default_factory=lambda: os.getenv("GROQ_API_KEY")
    )
    model_name: str = Field(default="gemini-1.5-flash")
    temperature: float = Field(default=0.3)
    
    def get_api_key(self) -> str:
        """Get the appropriate API key based on provider."""
        if self.provider == "google":
            if not self.google_api_key:
                raise ValueError("GOOGLE_API_KEY not set in environment")
            return self.google_api_key
        elif self.provider == "openai":
            if not self.openai_api_key:
                raise ValueError("OPENAI_API_KEY not set in environment")
            return self.openai_api_key
        elif self.provider == "groq":
            if not self.groq_api_key:
                raise ValueError("GROQ_API_KEY not set in environment")
            return self.groq_api_key
        return ""


class DataConfig(BaseModel):
    """Data fetching configuration."""
    nifty_symbol: str = "^NSEI"  # NIFTY 50 Yahoo Finance symbol
    lookback_days: int = 365  # How much historical data to fetch
    cache_hours: int = 1  # How long to cache data
    
    # Global market symbols to track
    global_symbols: Dict[str, str] = Field(default_factory=lambda: {
        "S&P 500": "^GSPC",
        "NASDAQ": "^IXIC",
        "Dow Jones": "^DJI",
        "FTSE 100": "^FTSE",
        "Nikkei 225": "^N225",
        "Crude Oil": "CL=F",
        "Gold": "GC=F",
        "USD/INR": "INR=X"
    })


class ConfidenceConfig(BaseModel):
    """Confidence scoring weights."""
    technical_weight: float = 0.25
    agent_agreement_weight: float = 0.25
    historical_pattern_weight: float = 0.20
    sentiment_weight: float = 0.15
    historical_accuracy_weight: float = 0.15
    
    # Confidence adjustments
    high_volatility_penalty: float = -0.15
    major_event_penalty: float = -0.10
    counter_argument_penalty: float = -0.05


class Settings(BaseModel):
    """Main application settings."""
    llm: LLMConfig = Field(default_factory=LLMConfig)
    data: DataConfig = Field(default_factory=DataConfig)
    confidence: ConfidenceConfig = Field(default_factory=ConfidenceConfig)
    
    # Analysis mode: 'llm', 'rule_based', or 'hybrid'
    # - llm: Use LLM-powered agents (requires API key)
    # - rule_based: Use deterministic rule-based analysis
    # - hybrid: Use LLM with rule-based fallback
    analysis_mode: Literal["llm", "rule_based", "hybrid"] = Field(
        default_factory=lambda: os.getenv("ANALYSIS_MODE", "rule_based")
    )
    
    # Prediction settings
    prediction_horizon_days: int = 30  # 1 month prediction
    min_confidence_threshold: float = 0.3  # Minimum confidence to show
    
    # Feedback loop settings
    prediction_tracking_file: Path = DATA_DIR / "predictions.json"
    outcomes_file: Path = DATA_DIR / "outcomes.json"
    learnings_file: Path = DATA_DIR / "learnings.json"
    
    def is_llm_available(self) -> bool:
        """Check if LLM is available based on API keys."""
        if self.llm.provider == "google":
            return bool(self.llm.google_api_key)
        elif self.llm.provider == "openai":
            return bool(self.llm.openai_api_key)
        else:  # groq
            return bool(self.llm.groq_api_key)
    
    def get_effective_mode(self) -> str:
        """Get effective analysis mode considering API key availability."""
        if self.analysis_mode == "rule_based":
            return "rule_based"
        elif self.analysis_mode == "llm":
            return "llm" if self.is_llm_available() else "rule_based"
        else:  # hybrid
            return "hybrid" if self.is_llm_available() else "rule_based"


# Global settings instance
settings = Settings()

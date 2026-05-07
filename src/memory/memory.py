"""
Market Memory system using ChromaDB for RAG-based learning.
Stores predictions, market context, and outcomes to enable 'in-context learning'.
"""

import json
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import List, Dict, Optional, Any
import chromadb
from chromadb.config import Settings
from pathlib import Path

from ..config import DATA_DIR

@dataclass
class Experience:
    """A single market experience to be stored in memory."""
    date: str
    context_summary: str  # Text description for embedding
    nifty_price: float
    rsi: float
    trend: str
    prediction: dict
    outcome: Optional[dict] = None
    market_context_json: str = "{}"  # Full context stored as string
    
    def to_document(self) -> str:
        """Convert to text document for embedding."""
        return f"""
        Date: {self.date}
        NIFTY Price: {self.nifty_price}
        Technical Trend: {self.trend}
        RSI: {self.rsi}
        Context: {self.context_summary}
        Prediction: {self.prediction.get('direction')} (Confidence: {self.prediction.get('confidence')}%)
        Outcome: {self.outcome.get('actual_change_percent') if self.outcome else 'Pending'}%
        """

class MarketMemory:
    """
    Vector database wrapper for market experiences.
    Uses ChromaDB to store and retrieve similar historical scenarios.
    """
    
    def __init__(self, persist_path: Path = DATA_DIR / "memory_db"):
        """Initialize ChromaDB client."""
        self.client = chromadb.PersistentClient(path=str(persist_path))
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="market_experiences",
            metadata={"description": "NIFTY 50 trading experiences"}
        )
    
    def store_experience(
        self,
        context: Any,  # MarketContext
        prediction: dict,
        outcome: Optional[dict] = None
    ) -> str:
        """
        Store a new experience in memory.
        
        Args:
            context: MarketContext object
            prediction: Prediction dictionary
            outcome: Outcome dictionary (optional)
            
        Returns:
            ID of stored experience
        """
        # Create distinct ID
        experience_id = f"exp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Extract key metrics
        rsi = context.technical_summary.get('indicators', {}).get('rsi', 50)
        trend = context.technical_summary.get('overall_signal', 'Neutral')
        
        # Create summary text for embedding
        summary = (
            f"NIFTY at {context.nifty_price:.2f}, Trend: {trend}, RSI: {rsi:.2f}. "
            f"News: {context.sentiment_summary.get('overall_sentiment', 'Neutral')}. "
            f"Pattern: {context.pattern_summary.get('overall_pattern_bias', 'None')}."
        )
        
        experience = Experience(
            date=datetime.now().isoformat(),
            context_summary=summary,
            nifty_price=context.nifty_price,
            rsi=rsi,
            trend=trend,
            prediction=prediction,
            outcome=outcome,
            market_context_json=json.dumps(asdict(context) if hasattr(context, '__dataclass_fields__') else context, default=str)
        )
        
        # Store in ChromaDB
        self.collection.add(
            documents=[experience.to_document()],
            metadatas=[{
                "date": experience.date,
                "rsi": experience.rsi,
                "trend": experience.trend,
                "direction": prediction.get('direction', 'neutral'),
                "outcome_change": outcome.get('actual_change_percent', 0) if outcome else 0.0,
                "prediction_json": json.dumps(prediction),
                "outcome_json": json.dumps(outcome) if outcome else "{}"
            }],
            ids=[experience_id]
        )
        
        return experience_id
    
    def find_similar_experiences(
        self,
        context: Any,
        n_results: int = 3
    ) -> List[Dict]:
        """
        Find similar past experiences.
        
        Args:
            context: Current MarketContext
            n_results: Number of results to return
            
        Returns:
            List of similar experiences with metadata
        """
        if self.collection.count() == 0:
            return []
            
        # Extract metrics for query
        rsi = context.technical_summary.get('indicators', {}).get('rsi', 50)
        trend = context.technical_summary.get('overall_signal', 'Neutral')
        
        query_text = (
            f"NIFTY at {context.nifty_price:.2f}, Trend: {trend}, RSI: {rsi:.2f}. "
            f"News: {context.sentiment_summary.get('overall_sentiment', 'Neutral')}. "
            f"Pattern: {context.pattern_summary.get('overall_pattern_bias', 'None')}."
        )
        
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        # Format results
        experiences = []
        if results['ids']:
            for i, id in enumerate(results['ids'][0]):
                meta = results['metadatas'][0][i]
                experiences.append({
                    "id": id,
                    "date": meta['date'],
                    "similarity": 1 - results['distances'][0][i] if 'distances' in results else 0, # Chroma returns distance
                    "scenario": results['documents'][0][i],
                    "prediction": json.loads(meta['prediction_json']),
                    "outcome": json.loads(meta['outcome_json'])
                })
        
        return experiences
    
    def count(self) -> int:
        """Return total number of stored experiences."""
        return self.collection.count()

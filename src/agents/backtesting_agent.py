"""Backtesting Agent - Tests predictions against historical patterns."""

from typing import Any, Optional
from datetime import datetime, timedelta
import json

import pandas as pd
import numpy as np

from .base_agent import BaseAgent, AgentResponse, MarketContext


class BacktestingAgent(BaseAgent):
    """
    Backtesting Agent tests predictions against historical data.
    
    Responsibilities:
    - Find similar historical patterns
    - Calculate success rate of similar predictions
    - Provide historical context for the prediction
    - Adjust confidence based on historical accuracy
    """
    
    def __init__(self, llm_client: Any = None):
        super().__init__("Backtesting Agent", llm_client)
        self.historical_data: Optional[pd.DataFrame] = None
    
    def set_historical_data(self, df: pd.DataFrame) -> None:
        """Set historical data for backtesting."""
        self.historical_data = df.copy()
        self._calculate_features()
    
    def _calculate_features(self) -> None:
        """Calculate features for pattern matching."""
        if self.historical_data is None:
            return
        
        df = self.historical_data
        
        # Calculate returns
        df['returns_1d'] = df['Close'].pct_change()
        df['returns_5d'] = df['Close'].pct_change(5)
        df['returns_20d'] = df['Close'].pct_change(20)
        
        # Forward returns (for backtesting)
        df['forward_1d'] = df['Close'].shift(-1) / df['Close'] - 1
        df['forward_5d'] = df['Close'].shift(-5) / df['Close'] - 1
        df['forward_20d'] = df['Close'].shift(-20) / df['Close'] - 1
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Moving average positions
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        df['above_sma20'] = df['Close'] > df['SMA_20']
        df['above_sma50'] = df['Close'] > df['SMA_50']
        
        # Volatility
        df['volatility'] = df['returns_1d'].rolling(window=20).std() * 100
        
        self.historical_data = df
    
    def analyze(self, context: MarketContext, prediction: Optional[dict] = None) -> AgentResponse:
        """
        Backtest the prediction against historical patterns.
        
        Args:
            context: Current market context
            prediction: Prediction to backtest
            
        Returns:
            AgentResponse with backtesting results
        """
        if prediction is None:
            return AgentResponse(
                agent_name=self.name,
                response_type='backtest',
                content={'error': 'No prediction provided for backtesting'},
                confidence=0,
                reasoning='Cannot backtest without a prediction'
            )
        
        if self.historical_data is None or len(self.historical_data) < 100:
            return AgentResponse(
                agent_name=self.name,
                response_type='backtest',
                content={'error': 'Insufficient historical data for backtesting'},
                confidence=prediction.get('confidence', 50) / 100,
                reasoning='Using original confidence due to lack of historical data'
            )
        
        return self._backtest(context, prediction)
    
    def _find_similar_periods(self, context: MarketContext) -> pd.DataFrame:
        """Find historical periods with similar conditions."""
        if self.historical_data is None:
            return pd.DataFrame()
        
        df = self.historical_data.copy()
        
        # Current conditions
        current_rsi = context.technical_summary.get('indicators', {}).get('rsi', 50)
        tech_signal = context.technical_summary.get('overall_signal', 'neutral')
        
        # Filter for similar RSI (within 15 points)
        similar_rsi = (df['RSI'] >= current_rsi - 15) & (df['RSI'] <= current_rsi + 15)
        
        # Filter for similar trend
        if tech_signal == 'bullish':
            similar_trend = df['above_sma20'] == True
        elif tech_signal == 'bearish':
            similar_trend = df['above_sma20'] == False
        else:
            similar_trend = pd.Series([True] * len(df), index=df.index)
        
        # Combine filters
        similar = df[similar_rsi & similar_trend].dropna(subset=['forward_20d'])
        
        # Remove recent data (last 30 days) to avoid lookahead bias
        cutoff = df.index[-30] if len(df) > 30 else df.index[0]
        similar = similar[similar.index < cutoff]
        
        return similar
    
    def _backtest(self, context: MarketContext, prediction: dict) -> AgentResponse:
        """Perform backtesting analysis."""
        
        direction = prediction.get('direction', 'neutral')
        expected_change = prediction.get('expected_change_percent', 0)
        original_confidence = prediction.get('confidence', 50)
        timeframe = prediction.get('timeframe', '1m')
        
        # Select relevant return column based on timeframe
        if timeframe == '1d':
            return_col = 'forward_1d'
            period_days = 1
        elif timeframe == '1w':
            return_col = 'forward_5d'
            period_days = 5
        else:
            return_col = 'forward_20d'
            period_days = 20
        
        # Find similar historical periods
        similar_periods = self._find_similar_periods(context)
        
        if len(similar_periods) < 10:
            return AgentResponse(
                agent_name=self.name,
                response_type='backtest',
                content={
                    'similar_periods_found': len(similar_periods),
                    'message': 'Insufficient similar periods for reliable backtesting',
                    'historical_success_rate': None,
                    'adjusted_confidence': original_confidence
                },
                confidence=original_confidence / 100,
                reasoning='Not enough similar historical periods found for backtesting'
            )
        
        # Analyze outcomes of similar periods
        # Check if column exists (might be missing if dataset is too small at end)
        if return_col not in similar_periods.columns:
            # Fallback calculation if column missing
            shift = -period_days
            similar_periods[return_col] = self.historical_data['Close'].shift(shift) / self.historical_data['Close'] - 1
            
        forward_returns = similar_periods[return_col] * 100  # Convert to percentage
        
        # Filter NaNs
        forward_returns = forward_returns.dropna()
        similar_periods = similar_periods.loc[forward_returns.index]
        
        # Calculate success rate based on direction
        if direction == 'bullish':
            success = (forward_returns > 0).sum()
            avg_return_when_right = forward_returns[forward_returns > 0].mean()
            avg_return_when_wrong = forward_returns[forward_returns <= 0].mean()
        elif direction == 'bearish':
            success = (forward_returns < 0).sum()
            avg_return_when_right = forward_returns[forward_returns < 0].mean()
            avg_return_when_wrong = forward_returns[forward_returns >= 0].mean()
        else:  # neutral
            # For neutral, success is staying within ±3%
            success = ((forward_returns >= -3) & (forward_returns <= 3)).sum()
            avg_return_when_right = forward_returns[(forward_returns >= -3) & (forward_returns <= 3)].mean()
            avg_return_when_wrong = forward_returns[(forward_returns < -3) | (forward_returns > 3)].mean()
        
        success_rate = success / len(similar_periods) * 100
        
        # Statistics
        avg_return = forward_returns.mean()
        median_return = forward_returns.median()
        std_return = forward_returns.std()
        max_return = forward_returns.max()
        min_return = forward_returns.min()
        
        # Calculate confidence adjustment
        if success_rate >= 70:
            confidence_adjustment = 10
        elif success_rate >= 60:
            confidence_adjustment = 5
        elif success_rate >= 50:
            confidence_adjustment = 0
        elif success_rate >= 40:
            confidence_adjustment = -5
        else:
            confidence_adjustment = -15
        
        # Adjust for return magnitude alignment
        if direction == 'bullish' and avg_return < 0:
            confidence_adjustment -= 10
        elif direction == 'bearish' and avg_return > 0:
            confidence_adjustment -= 10
        
        adjusted_confidence = max(20, min(90, original_confidence + confidence_adjustment))
        
        # Best and worst cases
        best_cases = similar_periods.nlargest(3, return_col)[[return_col]].reset_index()
        worst_cases = similar_periods.nsmallest(3, return_col)[[return_col]].reset_index()
        
        backtest_result = {
            'similar_periods_found': len(similar_periods),
            'direction_predicted': direction,
            'historical_success_rate': round(success_rate, 1),
            'statistics': {
                'average_return': round(avg_return, 2),
                'median_return': round(median_return, 2),
                'std_deviation': round(std_return, 2),
                'max_return': round(max_return, 2),
                'min_return': round(min_return, 2)
            },
            'when_prediction_right': {
                'occurrences': success,
                'avg_return': round(avg_return_when_right, 2) if pd.notna(avg_return_when_right) else None
            },
            'when_prediction_wrong': {
                'occurrences': len(similar_periods) - success,
                'avg_return': round(avg_return_when_wrong, 2) if pd.notna(avg_return_when_wrong) else None
            },
            'confidence_adjustment': confidence_adjustment,
            'original_confidence': original_confidence,
            'adjusted_confidence': adjusted_confidence,
            'best_historical_outcomes': [
                {
                    'date': str(row['Date'].date()) if hasattr(row['Date'], 'date') else str(row['Date'])[:10],
                    'return': round(row[return_col] * 100, 2)
                }
                for _, row in best_cases.iterrows()
            ],
            'worst_historical_outcomes': [
                {
                    'date': str(row['Date'].date()) if hasattr(row['Date'], 'date') else str(row['Date'])[:10],
                    'return': round(row[return_col] * 100, 2)
                }
                for _, row in worst_cases.iterrows()
            ]
        }
        
        reasoning = self._generate_reasoning(backtest_result)
        
        agent_response = AgentResponse(
            agent_name=self.name,
            response_type='backtest',
            content=backtest_result,
            confidence=adjusted_confidence / 100,
            reasoning=reasoning,
            metadata={'method': 'statistical_backtest'}
        )
        
        self._record_response(agent_response)
        return agent_response
    
    def _generate_reasoning(self, result: dict) -> str:
        """Generate reasoning text for backtesting results."""
        success_rate = result['historical_success_rate']
        periods = result['similar_periods_found']
        direction = result['direction_predicted']
        avg_return = result['statistics']['average_return']
        
        reasoning = f"Analyzed {periods} similar historical periods. "
        
        if success_rate >= 60:
            reasoning += f"Historical success rate of {success_rate}% supports the {direction} prediction. "
        elif success_rate >= 40:
            reasoning += f"Moderate success rate of {success_rate}% suggests mixed historical outcomes. "
        else:
            reasoning += f"Low success rate of {success_rate}% raises concerns about the {direction} prediction. "
        
        reasoning += f"Average 20-day return in similar conditions was {avg_return:+.2f}%. "
        
        adjustment = result['confidence_adjustment']
        if adjustment > 0:
            reasoning += f"Confidence increased by {adjustment}% based on favorable historical patterns."
        elif adjustment < 0:
            reasoning += f"Confidence decreased by {abs(adjustment)}% due to historical underperformance."
        
        return reasoning

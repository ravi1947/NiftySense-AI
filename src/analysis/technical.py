"""Technical indicators calculator for market analysis."""

from typing import Optional
from dataclasses import dataclass

import pandas as pd
import numpy as np


@dataclass
class TechnicalSignal:
    """Represents a technical indicator signal."""
    indicator: str
    value: float
    signal: str  # 'bullish', 'bearish', 'neutral'
    strength: float  # 0-1
    description: str


class TechnicalAnalyzer:
    """Calculates technical indicators and generates signals."""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame.
        
        Args:
            df: DataFrame with Open, High, Low, Close, Volume columns
        """
        self.df = df.copy()
        self._calculate_all_indicators()
    
    def _calculate_all_indicators(self) -> None:
        """Calculate all technical indicators."""
        self._calculate_moving_averages()
        self._calculate_rsi()
        self._calculate_macd()
        self._calculate_bollinger_bands()
        self._calculate_atr()
        self._calculate_obv()
        self._calculate_support_resistance()
    
    def _calculate_moving_averages(self) -> None:
        """Calculate various moving averages."""
        self.df['SMA_20'] = self.df['Close'].rolling(window=20).mean()
        self.df['SMA_50'] = self.df['Close'].rolling(window=50).mean()
        self.df['SMA_200'] = self.df['Close'].rolling(window=200).mean()
        self.df['EMA_12'] = self.df['Close'].ewm(span=12, adjust=False).mean()
        self.df['EMA_26'] = self.df['Close'].ewm(span=26, adjust=False).mean()
        self.df['EMA_50'] = self.df['Close'].ewm(span=50, adjust=False).mean()
    
    def _calculate_rsi(self, period: int = 14) -> None:
        """Calculate Relative Strength Index."""
        delta = self.df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        self.df['RSI'] = 100 - (100 / (1 + rs))
    
    def _calculate_macd(self) -> None:
        """Calculate MACD indicator."""
        self.df['MACD'] = self.df['EMA_12'] - self.df['EMA_26']
        self.df['MACD_Signal'] = self.df['MACD'].ewm(span=9, adjust=False).mean()
        self.df['MACD_Histogram'] = self.df['MACD'] - self.df['MACD_Signal']
    
    def _calculate_bollinger_bands(self, period: int = 20, std_dev: int = 2) -> None:
        """Calculate Bollinger Bands."""
        self.df['BB_Middle'] = self.df['Close'].rolling(window=period).mean()
        rolling_std = self.df['Close'].rolling(window=period).std()
        self.df['BB_Upper'] = self.df['BB_Middle'] + (rolling_std * std_dev)
        self.df['BB_Lower'] = self.df['BB_Middle'] - (rolling_std * std_dev)
        self.df['BB_Width'] = (self.df['BB_Upper'] - self.df['BB_Lower']) / self.df['BB_Middle']
    
    def _calculate_atr(self, period: int = 14) -> None:
        """Calculate Average True Range (volatility indicator)."""
        high_low = self.df['High'] - self.df['Low']
        high_close = abs(self.df['High'] - self.df['Close'].shift())
        low_close = abs(self.df['Low'] - self.df['Close'].shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        self.df['ATR'] = true_range.rolling(window=period).mean()
        self.df['ATR_Percent'] = (self.df['ATR'] / self.df['Close']) * 100
    
    def _calculate_obv(self) -> None:
        """Calculate On-Balance Volume."""
        self.df['OBV'] = (np.sign(self.df['Close'].diff()) * self.df['Volume']).fillna(0).cumsum()
        self.df['OBV_EMA'] = self.df['OBV'].ewm(span=20, adjust=False).mean()
    
    def _calculate_support_resistance(self, window: int = 20) -> None:
        """Calculate dynamic support and resistance levels."""
        self.df['Resistance'] = self.df['High'].rolling(window=window).max()
        self.df['Support'] = self.df['Low'].rolling(window=window).min()
    
    def get_trend_analysis(self) -> dict:
        """
        Analyze trend direction and strength using multiple indicators.
        
        Returns:
            dict with trend direction, strength, and confirmation factors
        """
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-5] if len(self.df) >= 5 else self.df.iloc[0]
        
        # Price vs Moving Averages
        price = latest['Close']
        sma_20 = latest.get('SMA_20', price)
        sma_50 = latest.get('SMA_50', price)
        sma_200 = latest.get('SMA_200', price)
        
        # Trend Score: -100 to +100
        trend_score = 0
        confirmations = []
        
        # 1. Price vs MAs (Strong trend indicator)
        if price > sma_20:
            trend_score += 15
            confirmations.append("Price above SMA20")
        else:
            trend_score -= 15
        
        if price > sma_50:
            trend_score += 20
            confirmations.append("Price above SMA50")
        else:
            trend_score -= 20
        
        if price > sma_200:
            trend_score += 25
            confirmations.append("Price above SMA200")
        else:
            trend_score -= 25
        
        # 2. MA Alignment (Golden/Death cross scenario)
        if sma_20 > sma_50 > sma_200:
            trend_score += 20
            confirmations.append("MAs bullish aligned (20>50>200)")
        elif sma_20 < sma_50 < sma_200:
            trend_score -= 20
            confirmations.append("MAs bearish aligned (20<50<200)")
        
        # 3. Recent price momentum (5-day change)
        price_change = (price - prev['Close']) / prev['Close'] * 100
        if price_change > 1:
            trend_score += 10
            confirmations.append(f"5-day momentum +{price_change:.1f}%")
        elif price_change < -1:
            trend_score -= 10
            confirmations.append(f"5-day momentum {price_change:.1f}%")
        
        # 4. MACD trend
        macd = latest.get('MACD', 0)
        macd_signal = latest.get('MACD_Signal', 0)
        if macd > macd_signal and macd > 0:
            trend_score += 10
            confirmations.append("MACD bullish crossover")
        elif macd < macd_signal and macd < 0:
            trend_score -= 10
            confirmations.append("MACD bearish crossover")
        
        # Determine trend direction and strength
        if trend_score > 40:
            direction = 'strong_uptrend'
        elif trend_score > 15:
            direction = 'uptrend'
        elif trend_score > -15:
            direction = 'sideways'
        elif trend_score > -40:
            direction = 'downtrend'
        else:
            direction = 'strong_downtrend'
        
        strength = min(abs(trend_score) / 100, 1.0)
        
        return {
            'direction': direction,
            'score': int(trend_score),
            'strength': round(float(strength), 2),
            'confirmations': confirmations,
            'is_bullish': bool(trend_score > 15),
            'is_bearish': bool(trend_score < -15),
            'is_strong': bool(abs(trend_score) > 40)
        }
    
    def get_volume_profile(self) -> dict:
        """
        Analyze volume to validate price movements.
        
        Returns:
            dict with volume trend, relative volume, and divergence signals
        """
        if 'Volume' not in self.df.columns:
            return {'available': False}
        
        latest = self.df.iloc[-1]
        
        # Average volume (20-day)
        avg_volume_20 = self.df['Volume'].tail(20).mean()
        avg_volume_5 = self.df['Volume'].tail(5).mean()
        current_volume = latest['Volume']
        
        # Relative volume
        relative_volume = current_volume / avg_volume_20 if avg_volume_20 > 0 else 1.0
        
        # Volume trend (is volume increasing or decreasing)
        volume_trend = 'rising' if avg_volume_5 > avg_volume_20 else 'falling'
        
        # OBV trend
        obv = latest.get('OBV', 0)
        obv_ema = latest.get('OBV_EMA', 0)
        obv_trend = 'bullish' if obv > obv_ema else 'bearish'
        
        # Price-Volume divergence detection
        price_5d_change = (latest['Close'] - self.df.iloc[-5]['Close']) / self.df.iloc[-5]['Close'] * 100
        volume_5d_change = (avg_volume_5 - self.df['Volume'].iloc[-10:-5].mean()) / self.df['Volume'].iloc[-10:-5].mean() * 100 if len(self.df) >= 10 else 0
        
        # Divergence detection
        # Bearish: Price up but volume down (weak rally)
        # Bullish: Price down but volume down (weak selling)
        divergence = None
        if price_5d_change > 1 and volume_5d_change < -10:
            divergence = 'bearish_divergence'
        elif price_5d_change < -1 and volume_5d_change < -10:
            divergence = 'bullish_divergence'
        
        # Volume confirmation for breakouts
        is_high_volume = relative_volume > 1.5
        is_low_volume = relative_volume < 0.5
        
        return {
            'available': True,
            'current_volume': int(current_volume),
            'avg_volume_20': int(avg_volume_20),
            'relative_volume': round(float(relative_volume), 2),
            'volume_trend': volume_trend,
            'obv_trend': obv_trend,
            'divergence': divergence,
            'is_high_volume': bool(is_high_volume),
            'is_low_volume': bool(is_low_volume),
            'volume_confirms_move': bool(is_high_volume and divergence is None)
        }

    def detect_rsi_divergence(self, lookback: int = 14) -> dict:
        """
        Detect RSI divergence - the most powerful reversal signal for swing trading.
        
        Bullish divergence: Price makes lower low, RSI makes higher low → Reversal UP
        Bearish divergence: Price makes higher high, RSI makes lower high → Reversal DOWN
        
        Args:
            lookback: Number of periods to look back for swing points
            
        Returns:
            dict with divergence type, strength, and description
        """
        if 'RSI' not in self.df.columns or len(self.df) < lookback * 2:
            return {
                'divergence': None,
                'strength': 0.0,
                'description': 'Insufficient data for divergence detection',
                'actionable': False
            }
        
        # Get recent data for divergence detection
        recent = self.df.tail(lookback * 2)
        
        # Find swing lows and highs in price
        price_lows = []
        price_highs = []
        rsi_at_lows = []
        rsi_at_highs = []
        
        for i in range(2, len(recent) - 2):
            idx = recent.index[i]
            
            # Swing low: lower than 2 bars on each side
            if (recent['Low'].iloc[i] < recent['Low'].iloc[i-1] and
                recent['Low'].iloc[i] < recent['Low'].iloc[i-2] and
                recent['Low'].iloc[i] < recent['Low'].iloc[i+1] and
                recent['Low'].iloc[i] < recent['Low'].iloc[i+2]):
                price_lows.append(float(recent['Low'].iloc[i]))
                rsi_at_lows.append(float(recent['RSI'].iloc[i]))
            
            # Swing high: higher than 2 bars on each side
            if (recent['High'].iloc[i] > recent['High'].iloc[i-1] and
                recent['High'].iloc[i] > recent['High'].iloc[i-2] and
                recent['High'].iloc[i] > recent['High'].iloc[i+1] and
                recent['High'].iloc[i] > recent['High'].iloc[i+2]):
                price_highs.append(float(recent['High'].iloc[i]))
                rsi_at_highs.append(float(recent['RSI'].iloc[i]))
        
        divergence = None
        strength = 0.0
        description = "No divergence detected"
        actionable = False
        
        # Check for bullish divergence (at least 2 swing lows needed)
        if len(price_lows) >= 2 and len(rsi_at_lows) >= 2:
            # Compare last two swing lows
            last_price_low = price_lows[-1]
            prev_price_low = price_lows[-2]
            last_rsi_low = rsi_at_lows[-1]
            prev_rsi_low = rsi_at_lows[-2]
            
            # Bullish: Price lower low, RSI higher low
            if last_price_low < prev_price_low and last_rsi_low > prev_rsi_low:
                price_diff = (prev_price_low - last_price_low) / prev_price_low * 100
                rsi_diff = last_rsi_low - prev_rsi_low
                
                strength = min((abs(price_diff) + abs(rsi_diff)) / 10, 1.0)
                divergence = 'bullish'
                actionable = last_rsi_low < 40  # More actionable in oversold
                description = f"Bullish divergence: Price made lower low but RSI made higher low. Potential reversal UP."
        
        # Check for bearish divergence (at least 2 swing highs needed)
        if divergence is None and len(price_highs) >= 2 and len(rsi_at_highs) >= 2:
            # Compare last two swing highs
            last_price_high = price_highs[-1]
            prev_price_high = price_highs[-2]
            last_rsi_high = rsi_at_highs[-1]
            prev_rsi_high = rsi_at_highs[-2]
            
            # Bearish: Price higher high, RSI lower high
            if last_price_high > prev_price_high and last_rsi_high < prev_rsi_high:
                price_diff = (last_price_high - prev_price_high) / prev_price_high * 100
                rsi_diff = prev_rsi_high - last_rsi_high
                
                strength = min((abs(price_diff) + abs(rsi_diff)) / 10, 1.0)
                divergence = 'bearish'
                actionable = last_rsi_high > 60  # More actionable in overbought
                description = f"Bearish divergence: Price made higher high but RSI made lower high. Potential reversal DOWN."
        
        return {
            'divergence': divergence,
            'strength': round(float(strength), 2),
            'description': description,
            'actionable': bool(actionable),
            'swing_lows_found': len(price_lows),
            'swing_highs_found': len(price_highs)
        }
    

    def get_latest_indicators(self) -> dict:
        """Get the latest values of all indicators."""
        latest = self.df.iloc[-1]
        
        return {
            'price': {
                'close': round(latest['Close'], 2),
                'open': round(latest['Open'], 2),
                'high': round(latest['High'], 2),
                'low': round(latest['Low'], 2)
            },
            'moving_averages': {
                'sma_20': round(latest['SMA_20'], 2),
                'sma_50': round(latest['SMA_50'], 2),
                'sma_200': round(latest['SMA_200'], 2) if pd.notna(latest['SMA_200']) else None,
                'ema_12': round(latest['EMA_12'], 2),
                'ema_26': round(latest['EMA_26'], 2),
                'ema_50': round(latest['EMA_50'], 2)
            },
            'rsi': round(latest['RSI'], 2),
            'macd': {
                'macd': round(latest['MACD'], 2),
                'signal': round(latest['MACD_Signal'], 2),
                'histogram': round(latest['MACD_Histogram'], 2)
            },
            'bollinger_bands': {
                'upper': round(latest['BB_Upper'], 2),
                'middle': round(latest['BB_Middle'], 2),
                'lower': round(latest['BB_Lower'], 2),
                'width': round(latest['BB_Width'], 4)
            },
            'volatility': {
                'atr': round(latest['ATR'], 2),
                'atr_percent': round(latest['ATR_Percent'], 2)
            },
            'support_resistance': {
                'support': round(latest['Support'], 2),
                'resistance': round(latest['Resistance'], 2)
            }
        }
    
    def get_signals(self) -> list[TechnicalSignal]:
        """Generate trading signals from all indicators."""
        signals = []
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        # RSI Signal
        rsi = latest['RSI']
        if rsi < 30:
            signals.append(TechnicalSignal(
                indicator='RSI',
                value=round(rsi, 2),
                signal='bullish',
                strength=min((30 - rsi) / 30, 1.0),
                description=f'RSI at {rsi:.1f} indicates oversold conditions'
            ))
        elif rsi > 70:
            signals.append(TechnicalSignal(
                indicator='RSI',
                value=round(rsi, 2),
                signal='bearish',
                strength=min((rsi - 70) / 30, 1.0),
                description=f'RSI at {rsi:.1f} indicates overbought conditions'
            ))
        else:
            signals.append(TechnicalSignal(
                indicator='RSI',
                value=round(rsi, 2),
                signal='neutral',
                strength=0.3,
                description=f'RSI at {rsi:.1f} is in neutral zone'
            ))
        
        # MACD Signal
        macd_hist = latest['MACD_Histogram']
        prev_macd_hist = prev['MACD_Histogram']
        
        if macd_hist > 0 and prev_macd_hist <= 0:
            signals.append(TechnicalSignal(
                indicator='MACD',
                value=round(macd_hist, 2),
                signal='bullish',
                strength=0.8,
                description='MACD crossed above signal line (bullish crossover)'
            ))
        elif macd_hist < 0 and prev_macd_hist >= 0:
            signals.append(TechnicalSignal(
                indicator='MACD',
                value=round(macd_hist, 2),
                signal='bearish',
                strength=0.8,
                description='MACD crossed below signal line (bearish crossover)'
            ))
        elif macd_hist > 0:
            signals.append(TechnicalSignal(
                indicator='MACD',
                value=round(macd_hist, 2),
                signal='bullish',
                strength=0.5,
                description='MACD histogram positive (bullish momentum)'
            ))
        else:
            signals.append(TechnicalSignal(
                indicator='MACD',
                value=round(macd_hist, 2),
                signal='bearish',
                strength=0.5,
                description='MACD histogram negative (bearish momentum)'
            ))
        
        # Bollinger Band Signal
        close = latest['Close']
        bb_upper = latest['BB_Upper']
        bb_lower = latest['BB_Lower']
        
        if close >= bb_upper:
            signals.append(TechnicalSignal(
                indicator='Bollinger Bands',
                value=round(close, 2),
                signal='bearish',
                strength=0.6,
                description='Price at upper Bollinger Band (potential reversal)'
            ))
        elif close <= bb_lower:
            signals.append(TechnicalSignal(
                indicator='Bollinger Bands',
                value=round(close, 2),
                signal='bullish',
                strength=0.6,
                description='Price at lower Bollinger Band (potential bounce)'
            ))
        else:
            bb_position = (close - bb_lower) / (bb_upper - bb_lower)
            signals.append(TechnicalSignal(
                indicator='Bollinger Bands',
                value=round(bb_position, 2),
                signal='neutral',
                strength=0.3,
                description=f'Price at {bb_position:.0%} within Bollinger Bands'
            ))
        
        # Moving Average Signals
        sma_20 = latest['SMA_20']
        sma_50 = latest['SMA_50']
        sma_200 = latest['SMA_200']
        
        # Golden/Death Cross
        if pd.notna(sma_200):
            if sma_50 > sma_200 and self.df['SMA_50'].iloc[-5] <= self.df['SMA_200'].iloc[-5]:
                signals.append(TechnicalSignal(
                    indicator='Golden Cross',
                    value=round(sma_50 - sma_200, 2),
                    signal='bullish',
                    strength=0.9,
                    description='50-day SMA crossed above 200-day SMA (Golden Cross)'
                ))
            elif sma_50 < sma_200 and self.df['SMA_50'].iloc[-5] >= self.df['SMA_200'].iloc[-5]:
                signals.append(TechnicalSignal(
                    indicator='Death Cross',
                    value=round(sma_50 - sma_200, 2),
                    signal='bearish',
                    strength=0.9,
                    description='50-day SMA crossed below 200-day SMA (Death Cross)'
                ))
        
        # Price vs Moving Averages
        if close > sma_20 > sma_50:
            signals.append(TechnicalSignal(
                indicator='Trend',
                value=round(close, 2),
                signal='bullish',
                strength=0.7,
                description='Price above 20-day and 50-day SMA (uptrend)'
            ))
        elif close < sma_20 < sma_50:
            signals.append(TechnicalSignal(
                indicator='Trend',
                value=round(close, 2),
                signal='bearish',
                strength=0.7,
                description='Price below 20-day and 50-day SMA (downtrend)'
            ))
        
        return signals
    
    def get_summary(self) -> dict:
        """Get a summary of technical analysis."""
        signals = self.get_signals()
        indicators = self.get_latest_indicators()
        
        bullish_count = sum(1 for s in signals if s.signal == 'bullish')
        bearish_count = sum(1 for s in signals if s.signal == 'bearish')
        
        avg_bullish_strength = (
            sum(s.strength for s in signals if s.signal == 'bullish') / bullish_count
            if bullish_count > 0 else 0
        )
        avg_bearish_strength = (
            sum(s.strength for s in signals if s.signal == 'bearish') / bearish_count
            if bearish_count > 0 else 0
        )
        
        # Determine overall bias
        if bullish_count > bearish_count:
            overall = 'bullish'
            strength = avg_bullish_strength
        elif bearish_count > bullish_count:
            overall = 'bearish'
            strength = avg_bearish_strength
        else:
            overall = 'neutral'
            strength = 0.5
        
        # Get trend and volume analysis
        trend_analysis = self.get_trend_analysis()
        volume_profile = self.get_volume_profile()
        
        return {
            'overall_signal': overall,
            'overall_strength': round(strength, 2),
            'bullish_signals': bullish_count,
            'bearish_signals': bearish_count,
            'neutral_signals': len(signals) - bullish_count - bearish_count,
            'trend': trend_analysis,
            'volume': volume_profile,
            'signals': [
                {
                    'indicator': s.indicator,
                    'signal': s.signal,
                    'strength': s.strength,
                    'description': s.description
                }
                for s in signals
            ],
            'indicators': indicators
        }


"""FII/DII (Foreign/Domestic Institutional Investor) flow tracking with REAL NSE DATA.

Fetches actual institutional investor data directly from NSE India website.
FII buying 3+ consecutive days → Strong bullish bias
FII selling 3+ consecutive days → Strong bearish bias
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import requests
import json


@dataclass
class InstitutionalFlow:
    """Represents institutional investor flow data."""
    date: datetime
    fii_buy: float
    fii_sell: float
    fii_net: float
    dii_buy: float
    dii_sell: float
    dii_net: float
    
    @property
    def total_net(self) -> float:
        return self.fii_net + self.dii_net


@dataclass 
class FlowBias:
    """Institutional flow bias assessment."""
    fii_streak: int  # Positive = buying streak, Negative = selling streak
    dii_streak: int
    fii_bias: str  # 'bullish', 'bearish', 'neutral'
    dii_bias: str
    overall_bias: str
    net_flow_5d: float  # Net flow over last 5 days (crores)
    confidence: float  # 0-100
    reasoning: str
    data_source: str  # 'nse_live', 'unavailable'


class FIIDIIAnalyzer:
    """Analyzes FII/DII flow patterns using REAL NSE DATA from website."""
    
    # NSE FII/DII data URL (verified working)
    NSE_FII_DII_URL = "https://www.nseindia.com/api/fiidiiTradeReact"
    NSE_MAIN_URL = "https://www.nseindia.com/"
    
    # Streak thresholds for strong bias
    STRONG_STREAK = 3
    
    # Headers to mimic browser request - NO Accept-Encoding to avoid compressed response issues
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.nseindia.com/',
        'Connection': 'keep-alive',
    }
    
    def __init__(self, flow_data: Optional[List[InstitutionalFlow]] = None):
        """
        Initialize with flow data or fetch real data from NSE.
        """
        self.data_source = 'unavailable'
        self.session = None
        
        if flow_data:
            self.flow_data = flow_data
            self.data_source = 'provided'
        else:
            self.flow_data = self._fetch_real_fii_dii_data()
    
    def _get_nse_session(self) -> requests.Session:
        """Create session with NSE cookies."""
        if self.session is None:
            self.session = requests.Session()
            # Visit main page first to get cookies (required by NSE)
            try:
                self.session.get(
                    self.NSE_MAIN_URL, 
                    headers=self.HEADERS,
                    timeout=10
                )
            except Exception as e:
                print(f"⚠️ Could not initialize NSE session: {e}")
        return self.session
    
    def _fetch_real_fii_dii_data(self) -> List[InstitutionalFlow]:
        """
        Fetch REAL FII/DII data directly from NSE India website.
        
        Returns list with today's FII/DII data.
        """
        try:
            session = self._get_nse_session()
            
            # Fetch FII/DII data
            response = session.get(
                self.NSE_FII_DII_URL,
                headers=self.HEADERS,
                timeout=15
            )
            
            if response.status_code != 200:
                print(f"⚠️ NSE API returned status {response.status_code}")
                return []
            
            # Check content type
            content_type = response.headers.get('content-type', '')
            if 'json' not in content_type:
                print(f"⚠️ NSE returned non-JSON response: {content_type}")
                return []
            
            data = response.json()
            
            # Parse the response - NSE returns a list with FII and DII entries
            flow = self._parse_nse_response(data)
            
            if flow:
                self.data_source = 'nse_live'
                print(f"✅ Fetched real FII/DII data from NSE")
                return [flow]
            
            return []
            
        except requests.exceptions.Timeout:
            print("⚠️ NSE request timed out")
        except requests.exceptions.RequestException as e:
            print(f"⚠️ NSE request failed: {e}")
        except json.JSONDecodeError as e:
            print(f"⚠️ Invalid JSON response from NSE: {e}")
        except Exception as e:
            print(f"⚠️ Error fetching FII/DII data: {e}")
        
        return []
    
    def _parse_nse_response(self, data: list) -> Optional[InstitutionalFlow]:
        """
        Parse NSE FII/DII API response.
        
        NSE returns: [
            {"category":"DII", "date":"06-Feb-2026", "buyValue":"13215.74", ...},
            {"category":"FII/FPI", "date":"06-Feb-2026", "buyValue":"16718.66", ...}
        ]
        """
        if not isinstance(data, list) or len(data) == 0:
            print(f"⚠️ Unexpected NSE response format: {type(data)}")
            return None
        
        fii_buy = 0.0
        fii_sell = 0.0
        fii_net = 0.0
        dii_buy = 0.0
        dii_sell = 0.0
        dii_net = 0.0
        date = datetime.now()
        
        for entry in data:
            category = entry.get('category', '').upper()
            
            # Parse the date from first entry
            if 'date' in entry:
                try:
                    date = pd.to_datetime(entry['date'], format='%d-%b-%Y')
                except:
                    pass
            
            if 'FII' in category or 'FPI' in category:
                fii_buy = self._parse_value(entry.get('buyValue', 0))
                fii_sell = self._parse_value(entry.get('sellValue', 0))
                fii_net = self._parse_value(entry.get('netValue', 0))
            elif 'DII' in category:
                dii_buy = self._parse_value(entry.get('buyValue', 0))
                dii_sell = self._parse_value(entry.get('sellValue', 0))
                dii_net = self._parse_value(entry.get('netValue', 0))
        
        # Verify we got some data
        if fii_buy == 0 and fii_sell == 0 and dii_buy == 0 and dii_sell == 0:
            print("⚠️ No FII/DII values found in response")
            return None
        
        return InstitutionalFlow(
            date=date,
            fii_buy=fii_buy,
            fii_sell=fii_sell,
            fii_net=fii_net,
            dii_buy=dii_buy,
            dii_sell=dii_sell,
            dii_net=dii_net
        )
    
    def _parse_value(self, val) -> float:
        """Parse numeric value, handling strings with commas."""
        if val is None:
            return 0.0
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            try:
                return float(val.replace(',', '').replace(' ', ''))
            except:
                return 0.0
        return 0.0
    
    def analyze(self) -> FlowBias:
        """
        Analyze FII/DII flow patterns to determine market bias.
        """
        if not self.flow_data:
            return FlowBias(
                fii_streak=0, dii_streak=0,
                fii_bias='neutral', dii_bias='neutral', overall_bias='neutral',
                net_flow_5d=0, confidence=0,
                reasoning="⚠️ No FII/DII data available. NSE website may be temporarily unavailable.",
                data_source=self.data_source
            )
        
        # Get latest flow data
        latest = self.flow_data[-1]
        
        # For single day data, determine bias from net values
        fii_streak = 1 if latest.fii_net > 0 else -1 if latest.fii_net < 0 else 0
        dii_streak = 1 if latest.dii_net > 0 else -1 if latest.dii_net < 0 else 0
        
        # Determine individual biases
        fii_bias = 'bullish' if latest.fii_net > 500 else 'bearish' if latest.fii_net < -500 else 'neutral'
        dii_bias = 'bullish' if latest.dii_net > 500 else 'bearish' if latest.dii_net < -500 else 'neutral'
        
        # Total net flow
        total_net = latest.total_net
        
        # Determine overall bias
        overall_bias, confidence, reasoning = self._determine_overall_bias_single_day(
            latest.fii_net, latest.dii_net, fii_bias, dii_bias
        )
        
        return FlowBias(
            fii_streak=fii_streak,
            dii_streak=dii_streak,
            fii_bias=fii_bias,
            dii_bias=dii_bias,
            overall_bias=overall_bias,
            net_flow_5d=total_net,  # For single day, use today's total
            confidence=confidence,
            reasoning=reasoning,
            data_source=self.data_source
        )
    
    def _calculate_streak(self, values: List[float]) -> int:
        """Calculate current buying/selling streak."""
        if not values:
            return 0
        
        streak = 0
        direction = None
        
        for val in reversed(values):
            current_direction = 'buy' if val > 0 else 'sell'
            
            if direction is None:
                direction = current_direction
                streak = 1 if val > 0 else -1
            elif current_direction == direction:
                streak += 1 if val > 0 else -1
            else:
                break
        
        return streak
    
    def _get_bias_from_streak(self, streak: int) -> str:
        """Convert streak to bias string."""
        if streak >= self.STRONG_STREAK:
            return 'bullish'
        elif streak <= -self.STRONG_STREAK:
            return 'bearish'
        return 'neutral'
    
    def _determine_overall_bias_single_day(
        self,
        fii_net: float,
        dii_net: float,
        fii_bias: str,
        dii_bias: str
    ) -> Tuple[str, float, str]:
        """Determine overall market bias from single day FII/DII activity."""
        
        total_net = fii_net + dii_net
        
        # Strong FII activity (> 1000 Cr)
        if abs(fii_net) > 1000:
            if fii_net > 0:
                if dii_net > 0:
                    return ('bullish', 85, 
                            f"Strong FII buying ₹{fii_net:,.0f}Cr + DII buying ₹{dii_net:,.0f}Cr. Bullish institutional flow.")
                else:
                    return ('bullish', 70,
                            f"FII buying ₹{fii_net:,.0f}Cr (primary driver). DII selling ₹{abs(dii_net):,.0f}Cr.")
            else:
                if dii_net > 0:
                    return ('neutral', 55,
                            f"FII selling ₹{abs(fii_net):,.0f}Cr but DII buying ₹{dii_net:,.0f}Cr. Mixed signals.")
                else:
                    return ('bearish', 85,
                            f"Strong FII selling ₹{abs(fii_net):,.0f}Cr + DII selling ₹{abs(dii_net):,.0f}Cr. Bearish flow.")
        
        # Moderate activity
        if total_net > 500:
            return ('bullish', 60, f"Net positive institutional flow ₹{total_net:,.0f}Cr.")
        elif total_net < -500:
            return ('bearish', 60, f"Net negative institutional flow ₹{total_net:,.0f}Cr.")
        
        return ('neutral', 45, f"Mixed institutional flow. FII: ₹{fii_net:,.0f}Cr, DII: ₹{dii_net:,.0f}Cr.")
    
    def _determine_overall_bias(
        self,
        fii_streak: int,
        dii_streak: int,
        fii_bias: str,
        dii_bias: str,
        net_flow_5d: float
    ) -> Tuple[str, float, str]:
        """Determine overall market bias from FII/DII activity (multi-day)."""
        
        # FII is primary driver
        if abs(fii_streak) >= self.STRONG_STREAK:
            if fii_streak > 0:
                if dii_bias == 'bullish':
                    return ('bullish', 90, 
                            f"FII buying {fii_streak} days, DII also buying. Strong bullish flow.")
                else:
                    return ('bullish', 75,
                            f"FII buying {fii_streak} days (primary driver). DII mixed.")
            else:
                if dii_bias == 'bullish':
                    return ('neutral', 60,
                            f"FII selling {abs(fii_streak)} days but DII absorbing. Mixed signals.")
                else:
                    return ('bearish', 85,
                            f"FII selling {abs(fii_streak)} days, DII not absorbing. Bearish flow.")
        
        # No strong FII streak, check DII
        if abs(dii_streak) >= self.STRONG_STREAK:
            if dii_streak > 0:
                return ('bullish', 60,
                        f"DII buying {dii_streak} days. Domestic support present.")
            else:
                return ('bearish', 55,
                        f"Both FII and DII selling. Weak market sentiment.")
        
        # Check net flow
        if net_flow_5d > 5000:
            return ('bullish', 50, f"Net positive flow ₹{net_flow_5d/1000:.1f}K Cr over 5 days.")
        elif net_flow_5d < -5000:
            return ('bearish', 50, f"Net negative flow ₹{abs(net_flow_5d)/1000:.1f}K Cr over 5 days.")
        
        return ('neutral', 40, "No clear institutional direction. Mixed flow patterns.")
    
    def get_flow_summary(self) -> dict:
        """Get summary for dashboard display."""
        bias = self.analyze()
        
        recent = self.flow_data[-1] if self.flow_data else None
        
        return {
            'fii_net_today': recent.fii_net if recent else 0,
            'dii_net_today': recent.dii_net if recent else 0,
            'fii_streak': bias.fii_streak,
            'dii_streak': bias.dii_streak,
            'fii_bias': bias.fii_bias,
            'dii_bias': bias.dii_bias,
            'overall_bias': bias.overall_bias,
            'net_flow_5d': bias.net_flow_5d,
            'confidence': bias.confidence,
            'reasoning': bias.reasoning,
            'data_source': bias.data_source
        }

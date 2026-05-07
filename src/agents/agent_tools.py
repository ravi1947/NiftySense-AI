"""
Agent Tools - Tools that enable agents to autonomously gather information.

These tools give agents the ability to:
- Fetch live market data
- Search news
- Query memory for similar experiences
- Request input from other agents

Tools follow the LangChain tool interface for compatibility with AgentExecutor.
"""

from typing import Any, Optional, Callable
from dataclasses import dataclass
import json


@dataclass
class AgentTool:
    """Represents a tool that an agent can use."""
    name: str
    description: str
    func: Callable
    returns_json: bool = False


class AgentToolkit:
    """
    Collection of tools available to agents for autonomous data gathering.
    
    These tools enable ReAct-style reasoning where agents can:
    1. Decide what information they need
    2. Use tools to gather that information
    3. Incorporate findings into their analysis
    """
    
    def __init__(
        self,
        data_fetcher: Any = None,
        memory: Any = None,
        validator_agent: Any = None
    ):
        """
        Initialize toolkit with required dependencies.
        
        Args:
            data_fetcher: Data fetching module (for prices, technicals)
            memory: MarketMemory instance for RAG
            validator_agent: Validator for cross-checking
        """
        self.data_fetcher = data_fetcher
        self.memory = memory
        self.validator_agent = validator_agent
        
        # Build tools list
        self._tools = self._build_tools()
    
    def _build_tools(self) -> list[AgentTool]:
        """Build the list of available tools."""
        tools = [
            AgentTool(
                name="get_live_price",
                description="Get the current live NIFTY 50 price and basic stats. Use when you need fresh price data.",
                func=self._get_live_price,
                returns_json=True
            ),
            AgentTool(
                name="get_technicals",
                description="Get fresh technical indicators (RSI, MACD, moving averages). Use when you need updated technical analysis.",
                func=self._get_technicals,
                returns_json=True
            ),
            AgentTool(
                name="search_news",
                description="Search recent market news for a topic. Input: search query string. Use when you need to check news sentiment.",
                func=self._search_news,
                returns_json=True
            ),
            AgentTool(
                name="query_memory",
                description="Find similar historical market scenarios from memory. Input: scenario description. Use when you want to learn from similar past situations.",
                func=self._query_memory,
                returns_json=True
            ),
            AgentTool(
                name="request_validation",
                description="Ask the Validator agent to check a specific hypothesis. Input: JSON with 'hypothesis' and 'direction' keys. Use when you want a second opinion on a prediction.",
                func=self._request_validation,
                returns_json=True
            ),
            AgentTool(
                name="calculate_key_levels",
                description="Calculate support and resistance levels for NIFTY. Returns key price levels for entry/exit decisions.",
                func=self._calculate_key_levels,
                returns_json=True
            ),
        ]
        
        return tools
    
    def get_tools(self) -> list[AgentTool]:
        """Get all available tools."""
        return self._tools
    
    def get_tool(self, name: str) -> Optional[AgentTool]:
        """Get a specific tool by name."""
        for tool in self._tools:
            if tool.name == name:
                return tool
        return None
    
    def execute_tool(self, name: str, input_str: str = "") -> dict:
        """
        Execute a tool by name.
        
        Args:
            name: Tool name
            input_str: Input string for the tool
            
        Returns:
            Tool execution result as dict
        """
        tool = self.get_tool(name)
        if not tool:
            return {"error": f"Tool '{name}' not found"}
        
        try:
            result = tool.func(input_str)
            return result if isinstance(result, dict) else {"result": result}
        except Exception as e:
            return {"error": str(e)}
    
    # ========================================================================
    # Tool Implementations
    # ========================================================================
    
    def _get_live_price(self, _: str = "") -> dict:
        """Get current NIFTY 50 price."""
        try:
            if self.data_fetcher:
                # Use actual data fetcher if available
                from ..data import MarketDataFetcher
                fetcher = MarketDataFetcher()
                data = fetcher.get_nifty_data()
                return {
                    "price": data.get('price', 0),
                    "change": data.get('change', 0),
                    "change_percent": data.get('change_percent', 0),
                    "high": data.get('high', 0),
                    "low": data.get('low', 0),
                    "source": "live"
                }
            else:
                # Fallback - import and use data fetcher directly
                try:
                    from ..data import MarketDataFetcher
                    fetcher = MarketDataFetcher()
                    data = fetcher.get_nifty_data()
                    return {
                        "price": data.get('price', 0),
                        "change": data.get('change', 0),
                        "change_percent": data.get('change_percent', 0),
                        "source": "live_fallback"
                    }
                except Exception as e:
                    return {"error": f"Could not fetch live price: {e}", "source": "unavailable"}
        except Exception as e:
            return {"error": str(e), "source": "error"}
    
    def _get_technicals(self, _: str = "") -> dict:
        """Get fresh technical indicators."""
        try:
            from ..data import MarketDataFetcher
            from ..analysis import TechnicalAnalyzer
            
            fetcher = MarketDataFetcher()
            df = fetcher.get_historical_data(period="3mo")
            
            if df is not None and not df.empty:
                analyzer = TechnicalAnalyzer(df)
                summary = analyzer.get_summary()
                return {
                    "overall_signal": summary.get('overall_signal', 'neutral'),
                    "rsi": summary.get('indicators', {}).get('rsi', 50),
                    "macd_signal": summary.get('indicators', {}).get('macd', {}).get('signal', 'neutral'),
                    "trend": summary.get('trend', 'neutral'),
                    "bullish_signals": summary.get('bullish_signals', 0),
                    "bearish_signals": summary.get('bearish_signals', 0),
                    "source": "live"
                }
            else:
                return {"error": "No historical data available", "source": "unavailable"}
        except Exception as e:
            return {"error": str(e), "source": "error"}
    
    def _search_news(self, query: str) -> dict:
        """Search recent news for a query."""
        try:
            if not query:
                query = "NIFTY stock market India"
            
            from ..data import NewsFetcher
            fetcher = NewsFetcher()
            news = fetcher.fetch_news(query=query, limit=5)
            
            return {
                "query": query,
                "headlines": [n.get('title', '') for n in news[:5]],
                "count": len(news),
                "sentiment_hint": self._quick_sentiment(news),
                "source": "news_api"
            }
        except Exception as e:
            return {"error": str(e), "query": query}
    
    def _quick_sentiment(self, news: list) -> str:
        """Quick sentiment assessment from headlines."""
        if not news:
            return "neutral"
        
        positive_words = ['rally', 'surge', 'gain', 'bullish', 'record', 'up', 'rise', 'growth']
        negative_words = ['fall', 'crash', 'bearish', 'drop', 'decline', 'down', 'loss', 'fear']
        
        pos_count = 0
        neg_count = 0
        
        for item in news:
            title = item.get('title', '').lower()
            pos_count += sum(1 for w in positive_words if w in title)
            neg_count += sum(1 for w in negative_words if w in title)
        
        if pos_count > neg_count + 2:
            return "positive"
        elif neg_count > pos_count + 2:
            return "negative"
        return "neutral"
    
    def _query_memory(self, scenario: str) -> dict:
        """Query memory for similar scenarios."""
        try:
            if self.memory:
                # Create a mock context for query
                from ..agents.base_agent import MarketContext
                
                mock_context = MarketContext(
                    nifty_price=0,
                    nifty_change_percent=0,
                    technical_summary={'overall_signal': 'neutral'},
                    pattern_summary={},
                    sentiment_summary={'overall_sentiment': scenario},
                    global_markets={},
                    news_headlines=[scenario]
                )
                
                experiences = self.memory.find_similar_experiences(mock_context, n_results=3)
                
                return {
                    "query": scenario,
                    "similar_experiences": [
                        {
                            "date": exp.get('date', 'unknown'),
                            "outcome": exp.get('outcome', {}),
                            "similarity": exp.get('similarity', 0)
                        }
                        for exp in experiences
                    ],
                    "count": len(experiences)
                }
            else:
                return {"error": "Memory not initialized", "query": scenario}
        except Exception as e:
            return {"error": str(e), "query": scenario}
    
    def _request_validation(self, input_str: str) -> dict:
        """Request validation from validator agent."""
        try:
            if not self.validator_agent:
                return {"error": "Validator agent not available"}
            
            # Parse input
            try:
                params = json.loads(input_str)
            except:
                params = {"hypothesis": input_str, "direction": "neutral"}
            
            hypothesis = params.get('hypothesis', '')
            direction = params.get('direction', 'neutral')
            
            # Create minimal prediction for validation
            mini_prediction = {
                "direction": direction,
                "confidence": 50,
                "hypothesis": hypothesis
            }
            
            # Create minimal context
            from ..agents.base_agent import MarketContext
            mock_context = MarketContext(
                nifty_price=0,
                nifty_change_percent=0,
                technical_summary={},
                pattern_summary={},
                sentiment_summary={},
                global_markets={},
                news_headlines=[]
            )
            
            # Quick validate
            result = self.validator_agent.quick_validate(mock_context, mini_prediction)
            
            return {
                "hypothesis": hypothesis,
                "validation_passed": result.content.get('validation_passed', False),
                "revised_confidence": result.content.get('revised_confidence', 50),
                "concerns": result.content.get('weaknesses', [])
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _calculate_key_levels(self, _: str = "") -> dict:
        """Calculate support and resistance levels."""
        try:
            from ..data import MarketDataFetcher
            from ..analysis import KeyLevelsEngine
            
            fetcher = MarketDataFetcher()
            df = fetcher.get_historical_data(period="6mo")
            
            if df is not None and not df.empty:
                engine = KeyLevelsEngine(df)
                levels = engine.calculate_all_levels()
                
                return {
                    "current_price": df['Close'].iloc[-1],
                    "support_1": levels.get('support_1', 0),
                    "support_2": levels.get('support_2', 0),
                    "resistance_1": levels.get('resistance_1', 0),
                    "resistance_2": levels.get('resistance_2', 0),
                    "pivot": levels.get('pivot', 0),
                    "source": "calculated"
                }
            else:
                return {"error": "No data for level calculation"}
        except Exception as e:
            return {"error": str(e)}


def create_langchain_tools(toolkit: AgentToolkit) -> list:
    """
    Convert AgentToolkit to LangChain-compatible tools.
    
    Args:
        toolkit: AgentToolkit instance
        
    Returns:
        List of LangChain Tool objects
    """
    try:
        from langchain.tools import Tool
        
        lc_tools = []
        for agent_tool in toolkit.get_tools():
            lc_tools.append(Tool(
                name=agent_tool.name,
                description=agent_tool.description,
                func=lambda x, tool=agent_tool: json.dumps(toolkit.execute_tool(tool.name, x))
            ))
        
        return lc_tools
    except ImportError:
        print("LangChain not available for tool conversion")
        return []

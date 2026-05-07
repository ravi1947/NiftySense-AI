"""Configurable rules engine for trading signals."""

import json
import re
from typing import Optional, Any, Callable
from dataclasses import dataclass, asdict, field
from pathlib import Path
from datetime import datetime

from ..config import DATA_DIR


@dataclass
class Rule:
    """A trading rule definition."""
    id: str
    name: str
    description: str
    category: str  # 'technical', 'sentiment', 'pattern', 'global', 'custom'
    condition: str  # Expression to evaluate (e.g., "rsi < 30")
    signal: str  # 'bullish', 'bearish', 'neutral'
    weight: float  # 0-1, importance of this rule
    enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    is_builtin: bool = False  # True for system rules, False for user rules


@dataclass
class RuleResult:
    """Result of evaluating a rule."""
    rule_id: str
    rule_name: str
    triggered: bool
    signal: str
    weight: float
    context_value: Any  # The actual value that triggered (or didn't) the rule
    message: str


class RulesEngine:
    """
    Configurable rules engine for trading signals.
    
    Features:
    - Load/save rules from JSON
    - Built-in default rules
    - User-defined custom rules
    - Safe expression evaluation
    - Rule enable/disable
    """
    
    RULES_FILE = DATA_DIR / "trading_rules.json"
    
    # Allowed operators and functions for safe evaluation
    SAFE_OPERATORS = {
        '<': lambda a, b: a < b,
        '>': lambda a, b: a > b,
        '<=': lambda a, b: a <= b,
        '>=': lambda a, b: a >= b,
        '==': lambda a, b: a == b,
        '!=': lambda a, b: a != b,
        'and': lambda a, b: a and b,
        'or': lambda a, b: a or b,
        'between': lambda val, low, high: low <= val <= high,
        'crosses_above': lambda current, previous, threshold: current > threshold >= previous,
        'crosses_below': lambda current, previous, threshold: current < threshold <= previous,
    }
    
    def __init__(self):
        self.rules: list[Rule] = []
        self._load_rules()
    
    def _load_rules(self) -> None:
        """Load rules from file or initialize with defaults."""
        if self.RULES_FILE.exists():
            try:
                with open(self.RULES_FILE, 'r') as f:
                    data = json.load(f)
                self.rules = [Rule(**r) for r in data]
            except Exception as e:
                print(f"Error loading rules: {e}")
                self.rules = self._get_default_rules()
                self._save_rules()
        else:
            self.rules = self._get_default_rules()
            self._save_rules()
    
    def _save_rules(self) -> None:
        """Save rules to file."""
        DATA_DIR.mkdir(exist_ok=True)
        with open(self.RULES_FILE, 'w') as f:
            json.dump([asdict(r) for r in self.rules], f, indent=2)
    
    def _get_default_rules(self) -> list[Rule]:
        """Get default built-in rules."""
        return [
            # RSI Rules
            Rule(
                id="rsi_oversold",
                name="RSI Oversold",
                description="RSI below 30 indicates oversold conditions - potential bullish reversal",
                category="technical",
                condition="rsi < 30",
                signal="bullish",
                weight=0.8,
                is_builtin=True
            ),
            Rule(
                id="rsi_overbought",
                name="RSI Overbought",
                description="RSI above 70 indicates overbought conditions - potential bearish reversal",
                category="technical",
                condition="rsi > 70",
                signal="bearish",
                weight=0.8,
                is_builtin=True
            ),
            Rule(
                id="rsi_bullish_zone",
                name="RSI Bullish Zone",
                description="RSI between 40-60 moving up indicates healthy bullish momentum",
                category="technical",
                condition="rsi between 40 60",
                signal="neutral",
                weight=0.3,
                is_builtin=True
            ),
            
            # Moving Average Rules
            Rule(
                id="price_above_sma50",
                name="Price Above SMA 50",
                description="Price trading above 50-day SMA indicates bullish trend",
                category="technical",
                condition="price > sma_50",
                signal="bullish",
                weight=0.7,
                is_builtin=True
            ),
            Rule(
                id="price_below_sma50",
                name="Price Below SMA 50",
                description="Price trading below 50-day SMA indicates bearish trend",
                category="technical",
                condition="price < sma_50",
                signal="bearish",
                weight=0.7,
                is_builtin=True
            ),
            Rule(
                id="golden_cross",
                name="Golden Cross",
                description="50-day SMA crosses above 200-day SMA - strong bullish signal",
                category="technical",
                condition="sma_50 > sma_200",
                signal="bullish",
                weight=0.9,
                is_builtin=True
            ),
            Rule(
                id="death_cross",
                name="Death Cross",
                description="50-day SMA crosses below 200-day SMA - strong bearish signal",
                category="technical",
                condition="sma_50 < sma_200",
                signal="bearish",
                weight=0.9,
                is_builtin=True
            ),
            
            # MACD Rules
            Rule(
                id="macd_bullish",
                name="MACD Bullish Signal",
                description="MACD line above signal line indicates bullish momentum",
                category="technical",
                condition="macd > macd_signal",
                signal="bullish",
                weight=0.6,
                is_builtin=True
            ),
            Rule(
                id="macd_bearish",
                name="MACD Bearish Signal",
                description="MACD line below signal line indicates bearish momentum",
                category="technical",
                condition="macd < macd_signal",
                signal="bearish",
                weight=0.6,
                is_builtin=True
            ),
            
            # Bollinger Band Rules
            Rule(
                id="bb_lower_touch",
                name="Bollinger Lower Band Touch",
                description="Price at or below lower Bollinger Band - potential bounce",
                category="technical",
                condition="price <= bb_lower",
                signal="bullish",
                weight=0.7,
                is_builtin=True
            ),
            Rule(
                id="bb_upper_touch",
                name="Bollinger Upper Band Touch",
                description="Price at or above upper Bollinger Band - potential pullback",
                category="technical",
                condition="price >= bb_upper",
                signal="bearish",
                weight=0.7,
                is_builtin=True
            ),
            
            # Volatility Rules
            Rule(
                id="high_volatility",
                name="High Volatility Warning",
                description="ATR percentage above 2% indicates high volatility - reduce confidence",
                category="technical",
                condition="atr_percent > 2",
                signal="neutral",
                weight=0.5,
                is_builtin=True
            ),
            
            # Trend Rules
            Rule(
                id="strong_uptrend",
                name="Strong Uptrend",
                description="Daily change above 1% with positive week - bullish continuation",
                category="technical",
                condition="daily_change > 1",
                signal="bullish",
                weight=0.6,
                is_builtin=True
            ),
            Rule(
                id="strong_downtrend",
                name="Strong Downtrend", 
                description="Daily change below -1% - bearish pressure",
                category="technical",
                condition="daily_change < -1",
                signal="bearish",
                weight=0.6,
                is_builtin=True
            ),
            
            # Sentiment Rules
            Rule(
                id="positive_sentiment",
                name="Positive News Sentiment",
                description="Overall positive news sentiment supports bullish outlook",
                category="sentiment",
                condition="sentiment_score > 0.3",
                signal="bullish",
                weight=0.5,
                is_builtin=True
            ),
            Rule(
                id="negative_sentiment",
                name="Negative News Sentiment",
                description="Overall negative news sentiment supports bearish outlook",
                category="sentiment",
                condition="sentiment_score < -0.3",
                signal="bearish",
                weight=0.5,
                is_builtin=True
            ),
            
            # Global Market Rules
            Rule(
                id="global_bullish",
                name="Global Markets Bullish",
                description="Majority of global markets are bullish - positive correlation effect",
                category="global",
                condition="global_bullish_count > global_bearish_count",
                signal="bullish",
                weight=0.4,
                is_builtin=True
            ),
            Rule(
                id="global_bearish",
                name="Global Markets Bearish",
                description="Majority of global markets are bearish - negative correlation effect",
                category="global",
                condition="global_bearish_count > global_bullish_count",
                signal="bearish",
                weight=0.4,
                is_builtin=True
            ),
        ]
    
    def evaluate(self, context: dict) -> list[RuleResult]:
        """
        Evaluate all enabled rules against context.
        
        Args:
            context: Dictionary with market data values
                Expected keys: rsi, price, sma_50, sma_200, macd, macd_signal,
                              bb_upper, bb_lower, atr_percent, daily_change,
                              sentiment_score, global_bullish_count, global_bearish_count
        
        Returns:
            List of RuleResult for each triggered rule
        """
        results = []
        
        for rule in self.rules:
            if not rule.enabled:
                continue
            
            try:
                triggered, context_value = self._evaluate_condition(rule.condition, context)
                
                if triggered:
                    results.append(RuleResult(
                        rule_id=rule.id,
                        rule_name=rule.name,
                        triggered=True,
                        signal=rule.signal,
                        weight=rule.weight,
                        context_value=context_value,
                        message=f"{rule.name}: {rule.description}"
                    ))
            except Exception as e:
                print(f"Error evaluating rule {rule.id}: {e}")
        
        return results
    
    def _evaluate_condition(self, condition: str, context: dict) -> tuple[bool, Any]:
        """
        Safely evaluate a condition expression.
        
        Supports:
        - Simple comparisons: "rsi < 30"
        - Between: "rsi between 40 60"
        - Variable comparisons: "price > sma_50"
        """
        condition = condition.strip().lower()
        
        # Handle 'between' operator
        between_match = re.match(r'(\w+)\s+between\s+([\d.]+)\s+([\d.]+)', condition)
        if between_match:
            var_name = between_match.group(1)
            low = float(between_match.group(2))
            high = float(between_match.group(3))
            value = self._get_value(var_name, context)
            if value is None:
                return False, None
            return low <= value <= high, value
        
        # Handle comparison operators
        for op_str, op_func in [('>=', '>='), ('<=', '<='), ('!=', '!='), 
                                 ('>', '>'), ('<', '<'), ('==', '==')]:
            if op_str in condition:
                parts = condition.split(op_str)
                if len(parts) == 2:
                    left = self._get_value(parts[0].strip(), context)
                    right = self._get_value(parts[1].strip(), context)
                    
                    if left is None or right is None:
                        return False, None
                    
                    result = self.SAFE_OPERATORS[op_str](left, right)
                    return result, left
        
        return False, None
    
    def _get_value(self, name: str, context: dict) -> Optional[float]:
        """Get value from context or parse as number."""
        name = name.strip()
        
        # Try to parse as number
        try:
            return float(name)
        except ValueError:
            pass
        
        # Look up in context (handle various key formats)
        if name in context:
            return context[name]
        
        # Try with underscores replaced
        alt_name = name.replace('_', '')
        if alt_name in context:
            return context[alt_name]
        
        return None
    
    def get_signals_summary(self, results: list[RuleResult]) -> dict:
        """Summarize rule evaluation results."""
        bullish = [r for r in results if r.signal == 'bullish']
        bearish = [r for r in results if r.signal == 'bearish']
        neutral = [r for r in results if r.signal == 'neutral']
        
        bullish_weight = sum(r.weight for r in bullish)
        bearish_weight = sum(r.weight for r in bearish)
        
        net_score = bullish_weight - bearish_weight
        
        if net_score > 0.5:
            overall_signal = 'bullish'
        elif net_score < -0.5:
            overall_signal = 'bearish'
        else:
            overall_signal = 'neutral'
        
        return {
            'overall_signal': overall_signal,
            'bullish_rules': len(bullish),
            'bearish_rules': len(bearish),
            'neutral_rules': len(neutral),
            'bullish_weight': round(bullish_weight, 2),
            'bearish_weight': round(bearish_weight, 2),
            'net_score': round(net_score, 2),
            'triggered_rules': [
                {'name': r.rule_name, 'signal': r.signal, 'weight': r.weight}
                for r in results
            ]
        }
    
    # CRUD operations for rules
    def add_rule(self, rule: Rule) -> None:
        """Add a new rule."""
        # Check for duplicate ID
        if any(r.id == rule.id for r in self.rules):
            raise ValueError(f"Rule with ID {rule.id} already exists")
        
        rule.is_builtin = False  # User rules are never builtin
        self.rules.append(rule)
        self._save_rules()
    
    def update_rule(self, rule_id: str, updates: dict) -> None:
        """Update an existing rule."""
        for i, rule in enumerate(self.rules):
            if rule.id == rule_id:
                for key, value in updates.items():
                    if hasattr(rule, key) and key not in ['id', 'is_builtin']:
                        setattr(rule, key, value)
                self.rules[i] = rule
                self._save_rules()
                return
        
        raise ValueError(f"Rule {rule_id} not found")
    
    def delete_rule(self, rule_id: str) -> None:
        """Delete a rule (only non-builtin rules)."""
        for i, rule in enumerate(self.rules):
            if rule.id == rule_id:
                if rule.is_builtin:
                    raise ValueError("Cannot delete built-in rules. Disable instead.")
                self.rules.pop(i)
                self._save_rules()
                return
        
        raise ValueError(f"Rule {rule_id} not found")
    
    def enable_rule(self, rule_id: str) -> None:
        """Enable a rule."""
        self.update_rule(rule_id, {'enabled': True})
    
    def disable_rule(self, rule_id: str) -> None:
        """Disable a rule."""
        self.update_rule(rule_id, {'enabled': False})
    
    def get_rules_by_category(self, category: str) -> list[Rule]:
        """Get rules by category."""
        return [r for r in self.rules if r.category == category]
    
    def get_all_rules(self) -> list[Rule]:
        """Get all rules."""
        return self.rules
    
    def reset_to_defaults(self) -> None:
        """Reset all rules to defaults."""
        self.rules = self._get_default_rules()
        self._save_rules()
    
    def export_rules(self) -> str:
        """Export rules as JSON string."""
        return json.dumps([asdict(r) for r in self.rules], indent=2)
    
    def import_rules(self, json_str: str, merge: bool = True) -> int:
        """
        Import rules from JSON string.
        
        Args:
            json_str: JSON string with rule definitions
            merge: If True, merge with existing; if False, replace all
            
        Returns:
            Number of rules imported
        """
        imported = [Rule(**r) for r in json.loads(json_str)]
        
        if merge:
            existing_ids = {r.id for r in self.rules}
            for rule in imported:
                if rule.id not in existing_ids:
                    rule.is_builtin = False
                    self.rules.append(rule)
        else:
            self.rules = imported
        
        self._save_rules()
        return len(imported)

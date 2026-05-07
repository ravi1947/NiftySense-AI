"""Trade Journal Database Layer.

SQLite-based storage for trade logging with CRUD operations, 
P&L calculation, and AI feedback integration.
"""

import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List, Literal
from pathlib import Path
from enum import Enum

# Database location
DB_PATH = Path(__file__).parent.parent.parent / "data" / "trade_journal.db"


class Segment(str, Enum):
    STOCK = "STOCK"
    FUTURE = "FUTURE"


class Direction(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class TradeStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class OutcomeTag(str, Enum):
    PENDING = "PENDING"
    AI_CORRECT = "AI_CORRECT"
    AI_WRONG = "AI_WRONG"
    LUCKY = "LUCKY"
    EXECUTION_ISSUE = "EXECUTION_ISSUE"


@dataclass
class Trade:
    """Represents a single trade entry."""
    id: Optional[int] = None
    segment: str = "STOCK"
    entity: str = ""
    direction: str = "LONG"
    entry_price: float = 0.0
    entry_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    quantity: int = 1
    lot_size: int = 1  # 1 for stocks, contract size for futures
    status: str = "OPEN"
    realized_pnl: Optional[float] = None
    notes: str = ""
    ai_prediction: Optional[str] = None  # BULLISH/BEARISH/NEUTRAL
    ai_confidence: Optional[float] = None
    market_regime: Optional[str] = None  # TRENDING/RANGING
    outcome_tag: str = "PENDING"
    created_at: Optional[datetime] = None
    
    def calculate_pnl(self, exit_price: Optional[float] = None) -> float:
        """
        Calculate P&L for this trade.
        
        Args:
            exit_price: Price to use (uses self.exit_price if not provided)
            
        Returns:
            Profit/Loss in currency units
        """
        price = exit_price or self.exit_price
        if price is None:
            return 0.0
        
        direction_mult = 1 if self.direction == "LONG" else -1
        return (price - self.entry_price) * self.quantity * self.lot_size * direction_mult
    
    def to_dict(self) -> dict:
        """Convert to dictionary for storage."""
        d = asdict(self)
        # Convert datetime to ISO string for storage
        if self.entry_time:
            d['entry_time'] = self.entry_time.isoformat()
        if self.exit_time:
            d['exit_time'] = self.exit_time.isoformat()
        if self.created_at:
            d['created_at'] = self.created_at.isoformat()
        return d


class TradeJournalDB:
    """SQLite database manager for trade journal."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database connection."""
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _get_conn(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self):
        """Initialize database schema."""
        conn = self._get_conn()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    segment TEXT NOT NULL,
                    entity TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    entry_time TEXT,
                    exit_price REAL,
                    exit_time TEXT,
                    quantity INTEGER DEFAULT 1,
                    lot_size INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'OPEN',
                    realized_pnl REAL,
                    notes TEXT,
                    ai_prediction TEXT,
                    ai_confidence REAL,
                    market_regime TEXT,
                    outcome_tag TEXT DEFAULT 'PENDING',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index for common queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON trades(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_entity ON trades(entity)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_created ON trades(created_at)")
            
            conn.commit()
        finally:
            conn.close()
    
    def create_trade(self, trade: Trade) -> int:
        """
        Insert a new trade into the database.
        
        Args:
            trade: Trade object to insert
            
        Returns:
            ID of the inserted trade
        """
        conn = self._get_conn()
        try:
            if trade.entry_time is None:
                trade.entry_time = datetime.now()
            if trade.created_at is None:
                trade.created_at = datetime.now()
            
            cursor = conn.execute("""
                INSERT INTO trades (
                    segment, entity, direction, entry_price, entry_time,
                    exit_price, exit_time, quantity, lot_size, status,
                    realized_pnl, notes, ai_prediction, ai_confidence,
                    market_regime, outcome_tag, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade.segment, trade.entity, trade.direction,
                trade.entry_price, trade.entry_time.isoformat() if trade.entry_time else None,
                trade.exit_price, trade.exit_time.isoformat() if trade.exit_time else None,
                trade.quantity, trade.lot_size, trade.status,
                trade.realized_pnl, trade.notes, trade.ai_prediction,
                trade.ai_confidence, trade.market_regime, trade.outcome_tag,
                trade.created_at.isoformat() if trade.created_at else None
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def get_trade(self, trade_id: int) -> Optional[Trade]:
        """Get a trade by ID."""
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM trades WHERE id = ?", (trade_id,)
            ).fetchone()
            
            if row:
                return self._row_to_trade(row)
            return None
        finally:
            conn.close()
    
    def get_open_trades(self) -> List[Trade]:
        """Get all open trades."""
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM trades WHERE status = 'OPEN' ORDER BY entry_time DESC"
            ).fetchall()
            return [self._row_to_trade(row) for row in rows]
        finally:
            conn.close()
    
    def get_closed_trades(self, limit: int = 50) -> List[Trade]:
        """Get closed trades (most recent first)."""
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM trades WHERE status = 'CLOSED' ORDER BY exit_time DESC LIMIT ?",
                (limit,)
            ).fetchall()
            return [self._row_to_trade(row) for row in rows]
        finally:
            conn.close()
    
    def get_all_trades(self, limit: int = 100) -> List[Trade]:
        """Get all trades."""
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM trades ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
            return [self._row_to_trade(row) for row in rows]
        finally:
            conn.close()
    
    def close_trade(
        self,
        trade_id: int,
        exit_price: float,
        exit_time: Optional[datetime] = None,
        outcome_tag: Optional[str] = None
    ) -> Optional[Trade]:
        """
        Close an open trade.
        
        Args:
            trade_id: ID of trade to close
            exit_price: Exit price
            exit_time: Exit time (defaults to now)
            outcome_tag: Optional outcome classification
            
        Returns:
            Updated Trade object or None if not found
        """
        trade = self.get_trade(trade_id)
        if trade is None or trade.status == "CLOSED":
            return None
        
        exit_time = exit_time or datetime.now()
        realized_pnl = trade.calculate_pnl(exit_price)
        
        # Auto-determine outcome if not provided
        if outcome_tag is None:
            outcome_tag = self._determine_outcome(trade, realized_pnl)
        
        conn = self._get_conn()
        try:
            conn.execute("""
                UPDATE trades SET
                    exit_price = ?,
                    exit_time = ?,
                    status = 'CLOSED',
                    realized_pnl = ?,
                    outcome_tag = ?
                WHERE id = ?
            """, (exit_price, exit_time.isoformat(), realized_pnl, outcome_tag, trade_id))
            conn.commit()
            
            return self.get_trade(trade_id)
        finally:
            conn.close()
    
    def _determine_outcome(self, trade: Trade, pnl: float) -> str:
        """Auto-determine outcome based on AI prediction and P&L."""
        if trade.ai_prediction is None:
            return OutcomeTag.PENDING.value
        
        ai_bullish = trade.ai_prediction.upper() in ["BULLISH", "BUY", "LONG"]
        trade_long = trade.direction == "LONG"
        ai_matched_direction = ai_bullish == trade_long
        
        if pnl > 0:
            if ai_matched_direction:
                return OutcomeTag.AI_CORRECT.value
            else:
                return OutcomeTag.LUCKY.value
        else:
            if ai_matched_direction:
                return OutcomeTag.EXECUTION_ISSUE.value
            else:
                return OutcomeTag.AI_WRONG.value
    
    def update_notes(self, trade_id: int, notes: str) -> bool:
        """Update trade notes."""
        conn = self._get_conn()
        try:
            conn.execute(
                "UPDATE trades SET notes = ? WHERE id = ?",
                (notes, trade_id)
            )
            conn.commit()
            return True
        finally:
            conn.close()
    
    def delete_trade(self, trade_id: int) -> bool:
        """Delete a trade by ID."""
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                "DELETE FROM trades WHERE id = ?", (trade_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def get_statistics(self) -> dict:
        """Get trading statistics."""
        conn = self._get_conn()
        try:
            # Total trades
            total = conn.execute("SELECT COUNT(*) FROM trades WHERE status = 'CLOSED'").fetchone()[0]
            
            # Winning trades
            wins = conn.execute(
                "SELECT COUNT(*) FROM trades WHERE status = 'CLOSED' AND realized_pnl > 0"
            ).fetchone()[0]
            
            # Total P&L
            total_pnl = conn.execute(
                "SELECT COALESCE(SUM(realized_pnl), 0) FROM trades WHERE status = 'CLOSED'"
            ).fetchone()[0]
            
            # Best and worst trades
            best = conn.execute(
                "SELECT MAX(realized_pnl) FROM trades WHERE status = 'CLOSED'"
            ).fetchone()[0] or 0
            
            worst = conn.execute(
                "SELECT MIN(realized_pnl) FROM trades WHERE status = 'CLOSED'"
            ).fetchone()[0] or 0
            
            # AI accuracy
            ai_correct = conn.execute(
                "SELECT COUNT(*) FROM trades WHERE outcome_tag = 'AI_CORRECT'"
            ).fetchone()[0]
            
            ai_total = conn.execute(
                "SELECT COUNT(*) FROM trades WHERE outcome_tag IN ('AI_CORRECT', 'AI_WRONG')"
            ).fetchone()[0]
            
            return {
                'total_trades': total,
                'winning_trades': wins,
                'losing_trades': total - wins,
                'win_rate': (wins / total * 100) if total > 0 else 0,
                'total_pnl': total_pnl,
                'best_trade': best,
                'worst_trade': worst,
                'avg_pnl': total_pnl / total if total > 0 else 0,
                'ai_accuracy': (ai_correct / ai_total * 100) if ai_total > 0 else 0,
                'ai_correct_count': ai_correct,
                'ai_total_predictions': ai_total
            }
        finally:
            conn.close()
    
    def _row_to_trade(self, row: sqlite3.Row) -> Trade:
        """Convert database row to Trade object."""
        return Trade(
            id=row['id'],
            segment=row['segment'],
            entity=row['entity'],
            direction=row['direction'],
            entry_price=row['entry_price'],
            entry_time=datetime.fromisoformat(row['entry_time']) if row['entry_time'] else None,
            exit_price=row['exit_price'],
            exit_time=datetime.fromisoformat(row['exit_time']) if row['exit_time'] else None,
            quantity=row['quantity'],
            lot_size=row['lot_size'],
            status=row['status'],
            realized_pnl=row['realized_pnl'],
            notes=row['notes'] or "",
            ai_prediction=row['ai_prediction'],
            ai_confidence=row['ai_confidence'],
            market_regime=row['market_regime'],
            outcome_tag=row['outcome_tag'] or "PENDING",
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )


# Convenience functions
def get_journal() -> TradeJournalDB:
    """Get singleton journal instance."""
    return TradeJournalDB()

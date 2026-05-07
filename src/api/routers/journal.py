"""Trade Journal API Router."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter()


class TradeRequest(BaseModel):
    segment: str = "STOCK"
    entity: str = ""
    direction: str = "LONG"
    entry_price: float = 0.0
    quantity: int = 1
    lot_size: int = 1
    stop_loss: Optional[float] = None
    target: Optional[float] = None
    notes: Optional[str] = ""
    ai_prediction: Optional[str] = None


class CloseTradeRequest(BaseModel):
    exit_price: float
    outcome_tag: Optional[str] = None


def _get_journal():
    from src.trading.trade_journal_db import get_journal
    return get_journal()


def _trade_to_dict(trade):
    """Convert trade object to JSON-safe dict."""
    d = trade.to_dict()
    # Convert datetime objects
    for k in ['entry_time', 'exit_time']:
        if k in d and d[k] and not isinstance(d[k], str):
            d[k] = d[k].isoformat()
    return d


@router.post("/trade")
async def create_trade(request: TradeRequest):
    """Log a new trade."""
    from src.trading.trade_journal_db import Trade
    journal = _get_journal()
    trade = Trade(
        segment=request.segment,
        entity=request.entity,
        direction=request.direction,
        entry_price=request.entry_price,
        entry_time=datetime.now(),
        quantity=request.quantity,
        lot_size=request.lot_size,
        stop_loss=request.stop_loss,
        target=request.target,
        notes=request.notes or "",
        ai_prediction=request.ai_prediction
    )
    trade_id = journal.create_trade(trade)
    return {"status": "success", "trade_id": trade_id}


@router.get("/positions")
async def get_positions():
    """Get all open positions."""
    journal = _get_journal()
    trades = journal.get_open_trades()
    positions = []
    for trade in trades:
        d = _trade_to_dict(trade)
        # Calculate unrealized P&L
        pnl = trade.calculate_pnl()
        d['unrealized_pnl'] = round(pnl, 2) if pnl else 0
        positions.append(d)
    return {"positions": positions}


@router.post("/trade/{trade_id}/close")
async def close_trade(trade_id: int, request: CloseTradeRequest):
    """Close an open trade."""
    journal = _get_journal()
    trade = journal.close_trade(
        trade_id=trade_id,
        exit_price=request.exit_price,
        outcome_tag=request.outcome_tag
    )
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")
    return {"status": "success", "trade": _trade_to_dict(trade)}


@router.get("/history")
async def get_history(limit: int = 50):
    """Get closed trade history."""
    journal = _get_journal()
    trades = journal.get_closed_trades(limit=limit)
    return {"trades": [_trade_to_dict(t) for t in trades]}


@router.get("/performance")
async def get_performance():
    """Get trading performance statistics."""
    journal = _get_journal()
    stats = journal.get_statistics()
    return {"stats": stats}


@router.delete("/trade/{trade_id}")
async def delete_trade(trade_id: int):
    """Delete a trade."""
    journal = _get_journal()
    journal.delete_trade(trade_id)
    return {"status": "success", "trade_id": trade_id}

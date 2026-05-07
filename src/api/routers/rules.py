"""Trading Rules API Router."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from dataclasses import asdict

router = APIRouter()


class AddRuleRequest(BaseModel):
    name: str
    description: str
    category: str = "custom"
    condition: str
    signal: str = "bullish"
    weight: float = 1.0


class ToggleRuleRequest(BaseModel):
    enabled: bool


def _get_engine():
    from src.rules.rules_engine import RulesEngine
    return RulesEngine()


@router.get("/")
async def get_rules(category: Optional[str] = None):
    """Get all rules, optionally filtered by category."""
    engine = _get_engine()
    if category and category != "all":
        rules = engine.get_rules_by_category(category)
    else:
        rules = engine.get_all_rules()
    return {
        "rules": [asdict(r) for r in rules],
        "categories": ["all", "technical", "sentiment", "pattern", "global", "custom"]
    }


@router.put("/{rule_id}/toggle")
async def toggle_rule(rule_id: str, request: ToggleRuleRequest):
    """Enable or disable a rule."""
    engine = _get_engine()
    try:
        if request.enabled:
            engine.enable_rule(rule_id)
        else:
            engine.disable_rule(rule_id)
        engine._save_rules()
        return {"status": "success", "rule_id": rule_id, "enabled": request.enabled}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/")
async def add_rule(request: AddRuleRequest):
    """Add a new custom rule."""
    from src.rules.rules_engine import Rule
    engine = _get_engine()
    rule = Rule(
        id=f"custom_{request.name.lower().replace(' ', '_')}",
        name=request.name,
        description=request.description,
        category=request.category,
        condition=request.condition,
        signal=request.signal,
        weight=request.weight,
        is_builtin=False
    )
    engine.add_rule(rule)
    return {"status": "success", "rule": asdict(rule)}


@router.post("/reset")
async def reset_rules():
    """Reset all rules to defaults."""
    engine = _get_engine()
    engine.reset_to_defaults()
    return {"status": "success", "message": "Rules reset to defaults"}


@router.delete("/{rule_id}")
async def delete_rule(rule_id: str):
    """Delete a custom rule."""
    engine = _get_engine()
    try:
        engine.delete_rule(rule_id)
        return {"status": "success", "rule_id": rule_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

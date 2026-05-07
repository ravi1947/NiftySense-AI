"""LLM Logger for tracking requests and responses."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, List, Optional
import threading


@dataclass
class LLMLogEntry:
    """Single log entry for an LLM interaction."""
    timestamp: str
    agent_name: str
    provider: str
    model: str
    prompt_preview: str  # First 500 chars
    response_preview: str  # First 500 chars
    full_prompt: str
    full_response: str
    duration_ms: int
    success: bool
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'timestamp': self.timestamp,
            'agent_name': self.agent_name,
            'provider': self.provider,
            'model': self.model,
            'prompt_preview': self.prompt_preview,
            'response_preview': self.response_preview,
            'duration_ms': self.duration_ms,
            'success': self.success,
            'error': self.error
        }


class LLMLogger:
    """
    Singleton logger for tracking all LLM interactions.
    
    Provides visibility into LLM usage for debugging and monitoring.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        """Initialize the logger."""
        self.logs: List[LLMLogEntry] = []
        self.max_logs = 100  # Keep last 100 logs
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.is_llm_mode_active = False
        self.current_provider = None
        self.current_model = None
    
    def set_mode_info(self, provider: str, model: str):
        """Set current LLM mode information."""
        self.is_llm_mode_active = True
        self.current_provider = provider
        self.current_model = model
    
    def clear_mode_info(self):
        """Clear LLM mode (when using rule-based)."""
        self.is_llm_mode_active = False
        self.current_provider = None
        self.current_model = None
    
    def log_request(
        self,
        agent_name: str,
        provider: str,
        model: str,
        prompt: str,
        response: str,
        duration_ms: int,
        success: bool = True,
        error: Optional[str] = None
    ) -> None:
        """Log an LLM request/response pair."""
        
        entry = LLMLogEntry(
            timestamp=datetime.now().isoformat(),
            agent_name=agent_name,
            provider=provider,
            model=model,
            prompt_preview=prompt[:500] + "..." if len(prompt) > 500 else prompt,
            response_preview=response[:500] + "..." if len(response) > 500 else response,
            full_prompt=prompt,
            full_response=response,
            duration_ms=duration_ms,
            success=success,
            error=error
        )
        
        self.logs.append(entry)
        self.total_requests += 1
        
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
        
        # Keep only last N logs
        if len(self.logs) > self.max_logs:
            self.logs = self.logs[-self.max_logs:]
    
    def get_recent_logs(self, limit: int = 20) -> List[LLMLogEntry]:
        """Get most recent log entries."""
        return list(reversed(self.logs[-limit:]))
    
    def get_stats(self) -> dict:
        """Get summary statistics."""
        return {
            'is_llm_active': self.is_llm_mode_active,
            'current_provider': self.current_provider,
            'current_model': self.current_model,
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': (
                self.successful_requests / self.total_requests * 100 
                if self.total_requests > 0 else 0
            )
        }
    
    def clear_logs(self) -> None:
        """Clear all logs and reset counters."""
        self.logs = []
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0


# Singleton accessor
def get_llm_logger() -> LLMLogger:
    """Get the singleton LLMLogger instance."""
    return LLMLogger()

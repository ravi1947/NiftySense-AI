"""LLM Factory for creating LLM instances for agents."""

from typing import Optional, Literal, Any
from dataclasses import dataclass
import os


@dataclass
class LLMConfig:
    """Configuration for LLM instance."""
    provider: Literal["gemini", "openai"]
    model: str
    temperature: float = 0.3
    api_key: Optional[str] = None


class LLMFactory:
    """
    Factory for creating LLM instances.
    
    Supports:
    - Google Gemini (gemini-1.5-flash, gemini-1.5-pro)
    - OpenAI (gpt-4-turbo, gpt-4o, gpt-3.5-turbo)
    """
    
    # Default models for each provider
    DEFAULT_MODELS = {
        "gemini": "gemini-1.5-flash",
        "openai": "gpt-4o",
        "groq": "llama-3.3-70b-versatile"
    }
    
    @classmethod
    def create(
        cls,
        provider: Literal["gemini", "openai", "groq"] = "gemini",
        model: Optional[str] = None,
        temperature: float = 0.3,
        api_key: Optional[str] = None
    ) -> Any:
        """
        Create an LLM instance.
        
        Args:
            provider: LLM provider
            model: Model name
            temperature: Sampling temperature
            api_key: API key
            
        Returns:
            LangChain LLM instance
        """
        model = model or cls.DEFAULT_MODELS.get(provider)
        
        if provider == "gemini":
            return cls._create_gemini(model, temperature, api_key)
        elif provider == "openai":
            return cls._create_openai(model, temperature, api_key)
        elif provider == "groq":
            return cls._create_groq(model, temperature, api_key)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    @classmethod
    def _create_groq(
        cls,
        model: str,
        temperature: float,
        api_key: Optional[str]
    ) -> Any:
        """Create Groq LLM instance."""
        try:
            from langchain_groq import ChatGroq
        except ImportError:
            raise ImportError(
                "langchain-groq not installed. "
                "Run: pip install langchain-groq"
            )
        
        api_key = api_key or os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "Groq API key not found. "
                "Set GROQ_API_KEY environment variable or pass api_key parameter."
            )
        
        return ChatGroq(
            model_name=model,
            groq_api_key=api_key,
            temperature=temperature
        )

    @classmethod
    def is_available(cls, provider: str) -> bool:
        """Check if a provider is available (API key exists)."""
        if provider == "gemini":
            return bool(os.getenv("GOOGLE_API_KEY"))
        elif provider == "openai":
            return bool(os.getenv("OPENAI_API_KEY"))
        elif provider == "groq":
            return bool(os.getenv("GROQ_API_KEY"))
        return False
    
    @classmethod
    def get_available_provider(cls) -> Optional[str]:
        """Get the first available provider (Groq preferred for speed)."""
        if cls.is_available("groq"):
            return "groq"
        elif cls.is_available("gemini"):
            return "gemini"
        elif cls.is_available("openai"):
            return "openai"
        return None


def get_llm_client(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.3
) -> Optional[Any]:
    """
    Convenience function to get an LLM client.
    
    Automatically detects available provider if not specified.
    Returns None if no provider is available.
    """
    if provider is None:
        provider = LLMFactory.get_available_provider()
        if provider is None:
            return None
    
    try:
        return LLMFactory.create(
            provider=provider,
            model=model,
            temperature=temperature
        )
    except (ValueError, ImportError) as e:
        print(f"Warning: Could not create LLM client: {e}")
        return None

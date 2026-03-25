"""
LLM Configuration Module — OpenRouter Integration
Centralized model selection, routing, and fallback logic
"""
import os
import logging
from enum import Enum
from typing import Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class TaskType(Enum):
    """Task complexity levels for model routing"""
    SIMPLE = "simple"           # Lightweight tasks: classification, extraction
    GENERAL = "general"         # Standard tasks: reasoning, analysis
    ADVANCED = "advanced"       # Complex tasks: multi-step reasoning, code generation
    EMBEDDING = "embedding"     # Embedding generation


class ModelProvider(Enum):
    """Supported model providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    MISTRAL = "mistralai"
    META = "meta-llama"
    GOOGLE = "google"


@dataclass
class ModelConfig:
    """Model configuration with provider and capabilities"""
    name: str
    provider: ModelProvider
    context_window: int
    cost_per_1m_tokens: float  # Input tokens
    supports_functions: bool = True
    supports_vision: bool = False


# ══════════════════════════════════════════════════════════════════════════════
# MODEL REGISTRY — OpenRouter compatible model names
# ══════════════════════════════════════════════════════════════════════════════

MODELS = {
    # OpenAI models
    "gpt-4o": ModelConfig(
        name="openai/gpt-4o",
        provider=ModelProvider.OPENAI,
        context_window=128_000,
        cost_per_1m_tokens=2.50,
        supports_functions=True,
        supports_vision=True,
    ),
    "gpt-4o-mini": ModelConfig(
        name="openai/gpt-4o-mini",
        provider=ModelProvider.OPENAI,
        context_window=128_000,
        cost_per_1m_tokens=0.15,
        supports_functions=True,
        supports_vision=True,
    ),
    "gpt-4-turbo": ModelConfig(
        name="openai/gpt-4-turbo",
        provider=ModelProvider.OPENAI,
        context_window=128_000,
        cost_per_1m_tokens=10.0,
        supports_functions=True,
        supports_vision=True,
    ),
    
    # Mistral models
    "mistral-7b": ModelConfig(
        name="mistralai/mistral-7b-instruct",
        provider=ModelProvider.MISTRAL,
        context_window=32_768,
        cost_per_1m_tokens=0.06,
        supports_functions=False,
    ),
    "mistral-small": ModelConfig(
        name="mistralai/mistral-small",
        provider=ModelProvider.MISTRAL,
        context_window=32_768,
        cost_per_1m_tokens=0.20,
        supports_functions=True,
    ),
    "mistral-large": ModelConfig(
        name="mistralai/mistral-large",
        provider=ModelProvider.MISTRAL,
        context_window=128_000,
        cost_per_1m_tokens=2.00,
        supports_functions=True,
    ),
    
    # Meta LLaMA models
    "llama-3.1-8b": ModelConfig(
        name="meta-llama/llama-3.1-8b-instruct",
        provider=ModelProvider.META,
        context_window=128_000,
        cost_per_1m_tokens=0.06,
        supports_functions=False,
    ),
    "llama-3.1-70b": ModelConfig(
        name="meta-llama/llama-3.1-70b-instruct",
        provider=ModelProvider.META,
        context_window=128_000,
        cost_per_1m_tokens=0.52,
        supports_functions=False,
    ),
    
    # Anthropic models
    "claude-3.5-sonnet": ModelConfig(
        name="anthropic/claude-3.5-sonnet",
        provider=ModelProvider.ANTHROPIC,
        context_window=200_000,
        cost_per_1m_tokens=3.00,
        supports_functions=True,
    ),
    
    # Google models
    "gemini-pro": ModelConfig(
        name="google/gemini-pro",
        provider=ModelProvider.GOOGLE,
        context_window=32_768,
        cost_per_1m_tokens=0.50,
        supports_functions=True,
    ),
}


# ══════════════════════════════════════════════════════════════════════════════
# INTELLIGENT MODEL SELECTION
# ══════════════════════════════════════════════════════════════════════════════

def select_model(
    task_type: TaskType = TaskType.GENERAL,
    requires_functions: bool = False,
    requires_vision: bool = False,
    max_cost_per_1m: Optional[float] = None,
) -> str:
    """
    Intelligent model selection based on task requirements and constraints.
    
    Args:
        task_type: Complexity level of the task
        requires_functions: Whether function calling is needed
        requires_vision: Whether vision capabilities are needed
        max_cost_per_1m: Maximum cost per 1M tokens (budget constraint)
    
    Returns:
        OpenRouter-compatible model name (e.g., "openai/gpt-4o-mini")
    """
    # Check for explicit model override in environment
    env_model = os.getenv("MODEL_NAME")
    if env_model:
        # If it's a short name, try to resolve it
        if env_model in MODELS:
            return MODELS[env_model].name
        # Otherwise assume it's already a full OpenRouter name
        return env_model
    
    # Task-based routing strategy
    routing_map = {
        TaskType.SIMPLE: ["mistral-7b", "llama-3.1-8b", "gpt-4o-mini"],
        TaskType.GENERAL: ["gpt-4o-mini", "mistral-small", "llama-3.1-70b"],
        TaskType.ADVANCED: ["gpt-4o", "claude-3.5-sonnet", "mistral-large"],
    }
    
    candidates = routing_map.get(task_type, routing_map[TaskType.GENERAL])
    
    # Filter by requirements
    for model_key in candidates:
        model = MODELS[model_key]
        
        # Check function calling requirement
        if requires_functions and not model.supports_functions:
            continue
        
        # Check vision requirement
        if requires_vision and not model.supports_vision:
            continue
        
        # Check cost constraint
        if max_cost_per_1m and model.cost_per_1m_tokens > max_cost_per_1m:
            continue
        
        logger.info(f"Selected model: {model.name} for task_type={task_type.value}")
        return model.name
    
    # Fallback to gpt-4o-mini if no match
    logger.warning(f"No model matched requirements, falling back to gpt-4o-mini")
    return MODELS["gpt-4o-mini"].name


def get_model_for_agent() -> str:
    """Get model for ReACT agents (requires function calling)"""
    return select_model(
        task_type=TaskType.ADVANCED,
        requires_functions=True,
    )


def get_model_for_embedding() -> str:
    """Get model for embeddings"""
    return os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-3-small")


def get_model_for_simple_task() -> str:
    """Get cost-effective model for simple tasks"""
    return select_model(
        task_type=TaskType.SIMPLE,
        max_cost_per_1m=0.20,
    )


# ══════════════════════════════════════════════════════════════════════════════
# OPENROUTER CLIENT CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

def get_openrouter_config() -> Dict[str, Any]:
    """
    Get OpenRouter API configuration from environment.
    
    Returns:
        Dict with api_key, base_url, and optional headers
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY not set in environment. "
            "Set it in .env file for OpenRouter access."
        )
    
    base_url = os.getenv(
        "OPENAI_BASE_URL",
        "https://openrouter.ai/api/v1"
    )
    
    # OpenRouter-specific headers (optional but recommended)
    extra_headers = {}
    
    # Site URL for rankings (optional)
    site_url = os.getenv("OPENROUTER_SITE_URL")
    if site_url:
        extra_headers["HTTP-Referer"] = site_url
    
    # App name for rankings (optional)
    app_name = os.getenv("OPENROUTER_APP_NAME", "AI-Carbon-Footprint-Manager")
    if app_name:
        extra_headers["X-Title"] = app_name
    
    return {
        "api_key": api_key,
        "base_url": base_url,
        "default_headers": extra_headers if extra_headers else None,
    }


# ══════════════════════════════════════════════════════════════════════════════
# FALLBACK & ERROR HANDLING
# ══════════════════════════════════════════════════════════════════════════════

FALLBACK_CHAIN = [
    "openai/gpt-4o-mini",      # Primary fallback
    "mistralai/mistral-small",  # Secondary fallback
    "meta-llama/llama-3.1-8b-instruct",  # Tertiary fallback
]


def get_fallback_model(failed_model: str) -> Optional[str]:
    """
    Get next fallback model when a model fails.
    
    Args:
        failed_model: The model that failed
    
    Returns:
        Next model to try, or None if no fallbacks remain
    """
    try:
        current_idx = FALLBACK_CHAIN.index(failed_model)
        if current_idx < len(FALLBACK_CHAIN) - 1:
            fallback = FALLBACK_CHAIN[current_idx + 1]
            logger.warning(f"Falling back from {failed_model} to {fallback}")
            return fallback
    except ValueError:
        # failed_model not in chain, start from beginning
        logger.warning(f"Model {failed_model} failed, trying primary fallback")
        return FALLBACK_CHAIN[0]
    
    logger.error("All fallback models exhausted")
    return None


# ══════════════════════════════════════════════════════════════════════════════
# USAGE TRACKING (for cost monitoring)
# ══════════════════════════════════════════════════════════════════════════════

class UsageTracker:
    """Simple usage tracker for monitoring token consumption and costs"""
    
    def __init__(self):
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0
        self.requests_by_model = {}
    
    def log_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: Optional[float] = None,
    ):
        """Log usage for a single request"""
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        
        # Estimate cost (rough approximation)
        model_key = model.split("/")[-1]  # Extract model name
        if model_key in MODELS:
            cost = (input_tokens / 1_000_000) * MODELS[model_key].cost_per_1m_tokens
            self.total_cost += cost
        
        # Track by model
        if model not in self.requests_by_model:
            self.requests_by_model[model] = {
                "count": 0,
                "input_tokens": 0,
                "output_tokens": 0,
            }
        
        self.requests_by_model[model]["count"] += 1
        self.requests_by_model[model]["input_tokens"] += input_tokens
        self.requests_by_model[model]["output_tokens"] += output_tokens
        
        logger.info(
            f"LLM usage: model={model}, "
            f"in={input_tokens}, out={output_tokens}, "
            f"latency={latency_ms}ms" if latency_ms else ""
        )
    
    def get_summary(self) -> Dict[str, Any]:
        """Get usage summary"""
        return {
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "estimated_cost_usd": round(self.total_cost, 4),
            "requests_by_model": self.requests_by_model,
        }


# Global usage tracker instance
usage_tracker = UsageTracker()

"""
LLM Factory — Centralized LangChain client initialization with OpenRouter support
Provides consistent ChatOpenAI and OpenAI client creation across the project
"""
import os
import logging
from typing import Optional, Dict, Any
from langchain_openai import ChatOpenAI
from llama_index.llms.openai import OpenAI as LlamaOpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

logger = logging.getLogger(__name__)


def create_chat_openai(
    model: Optional[str] = None,
    temperature: float = 0.0,
    **kwargs
) -> ChatOpenAI:
    """
    Create a ChatOpenAI instance configured for OpenRouter.
    
    Args:
        model: Model name (OpenRouter format: "provider/model-name")
               If None, uses MODEL_NAME from env or defaults to "openai/gpt-4o-mini"
        temperature: Model temperature (0.0 = deterministic, 1.0 = creative)
        **kwargs: Additional arguments passed to ChatOpenAI
    
    Returns:
        Configured ChatOpenAI instance
    
    Example:
        >>> llm = create_chat_openai(model="mistralai/mistral-7b-instruct", temperature=0.7)
        >>> llm = create_chat_openai()  # Uses env MODEL_NAME or default
    """
    from src.config.llm_config import get_openrouter_config
    
    try:
        config = get_openrouter_config()
    except ValueError as e:
        logger.error(f"OpenRouter configuration error: {e}")
        raise
    
    # Determine model name
    if model is None:
        model = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
    
    # Ensure model has provider prefix
    if "/" not in model:
        model = f"openai/{model}"
    
    # Build ChatOpenAI kwargs
    llm_kwargs = {
        "model": model,
        "temperature": temperature,
        "api_key": config["api_key"],
        **kwargs
    }
    
    # Add base_url if using OpenRouter
    if config.get("base_url"):
        llm_kwargs["base_url"] = config["base_url"]
    
    # Add custom headers if provided
    if config.get("default_headers"):
        llm_kwargs["default_headers"] = config["default_headers"]
    
    logger.info(f"Creating ChatOpenAI with model: {model}")
    return ChatOpenAI(**llm_kwargs)


def create_llama_openai(
    model: Optional[str] = None,
    temperature: float = 0.1,
    **kwargs
) -> LlamaOpenAI:
    """
    Create a LlamaIndex OpenAI LLM instance configured for OpenRouter.
    
    Args:
        model: Model name (OpenRouter format)
        temperature: Model temperature
        **kwargs: Additional arguments passed to OpenAI
    
    Returns:
        Configured LlamaIndex OpenAI instance
    """
    from src.config.llm_config import get_openrouter_config
    
    try:
        config = get_openrouter_config()
    except ValueError as e:
        logger.error(f"OpenRouter configuration error: {e}")
        raise
    
    # Determine model name
    if model is None:
        model = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
    
    # Ensure model has provider prefix
    if "/" not in model:
        model = f"openai/{model}"
    
    # Build LlamaIndex OpenAI kwargs
    llm_kwargs = {
        "model": model,
        "temperature": temperature,
        "api_key": config["api_key"],
        **kwargs
    }
    
    # Add base_url if using OpenRouter
    if config.get("base_url"):
        llm_kwargs["api_base"] = config["base_url"]
    
    # Add custom headers if provided
    if config.get("default_headers"):
        llm_kwargs["additional_kwargs"] = {"headers": config["default_headers"]}
    
    logger.info(f"Creating LlamaIndex OpenAI with model: {model}")
    return LlamaOpenAI(**llm_kwargs)


def create_openai_embedding(
    model: Optional[str] = None,
    dimensions: int = 1536,
    **kwargs
) -> OpenAIEmbedding:
    """
    Create an OpenAI embedding model instance.
    
    Args:
        model: Embedding model name (defaults to text-embedding-3-small)
        dimensions: Embedding dimensions
        **kwargs: Additional arguments
    
    Returns:
        Configured OpenAIEmbedding instance
    """
    from src.config.llm_config import get_openrouter_config
    
    try:
        config = get_openrouter_config()
    except ValueError as e:
        logger.error(f"OpenRouter configuration error: {e}")
        raise
    
    # Determine embedding model
    if model is None:
        model = os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-3-small")
    
    # Build embedding kwargs
    embed_kwargs = {
        "model": model,
        "api_key": config["api_key"],
        "dimensions": dimensions,
        **kwargs
    }
    
    # Add base_url if using OpenRouter
    if config.get("base_url"):
        embed_kwargs["api_base"] = config["base_url"]
    
    logger.info(f"Creating OpenAI embedding with model: {model}")
    return OpenAIEmbedding(**embed_kwargs)


def create_openai_client(**kwargs):
    """
    Create a raw OpenAI client (for tools/utils.py compatibility).
    
    Returns:
        Configured OpenAI client
    """
    from openai import OpenAI
    from src.config.llm_config import get_openrouter_config
    
    try:
        config = get_openrouter_config()
    except ValueError as e:
        logger.error(f"OpenRouter configuration error: {e}")
        raise
    
    client_kwargs = {
        "api_key": config["api_key"],
        **kwargs
    }
    
    # Add base_url if using OpenRouter
    if config.get("base_url"):
        client_kwargs["base_url"] = config["base_url"]
    
    # Add custom headers if provided
    if config.get("default_headers"):
        client_kwargs["default_headers"] = config["default_headers"]
    
    logger.info("Creating OpenAI client")
    return OpenAI(**client_kwargs)


# ══════════════════════════════════════════════════════════════════════════════
# ERROR HANDLING & RETRY LOGIC
# ══════════════════════════════════════════════════════════════════════════════

def create_chat_openai_with_fallback(
    model: Optional[str] = None,
    temperature: float = 0.0,
    max_retries: int = 2,
    **kwargs
) -> ChatOpenAI:
    """
    Create ChatOpenAI with automatic fallback on failure.
    
    Args:
        model: Primary model to try
        temperature: Model temperature
        max_retries: Number of fallback attempts
        **kwargs: Additional arguments
    
    Returns:
        Configured ChatOpenAI instance
    """
    from src.config.llm_config import get_fallback_model
    
    current_model = model or os.getenv("MODEL_NAME", "openai/gpt-4o-mini")
    attempts = 0
    
    while attempts <= max_retries:
        try:
            return create_chat_openai(
                model=current_model,
                temperature=temperature,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"Failed to create ChatOpenAI with {current_model}: {e}")
            
            if attempts >= max_retries:
                logger.error("All fallback attempts exhausted")
                raise
            
            # Try fallback model
            fallback = get_fallback_model(current_model)
            if fallback is None:
                raise
            
            current_model = fallback
            attempts += 1
    
    raise RuntimeError("Failed to create ChatOpenAI after all retries")

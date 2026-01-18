"""
chAIn LLM Configuration
=======================
Gemini-powered language model for agent reasoning.
Includes optional Arize Phoenix integration for observability.
"""

import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from loguru import logger

load_dotenv()

# =============================================================================
# ARIZE PHOENIX OBSERVABILITY (Optional - disabled by default)
# =============================================================================

_tracer_initialized = False


def init_arize_tracing() -> bool:
    """
    Initialize Arize Phoenix tracing for LLM observability.
    
    DISABLED BY DEFAULT - Set ENABLE_TRACING=true to enable.
    
    Supports two modes when enabled:
    1. Local Phoenix - Run `phoenix serve` in terminal, view at http://localhost:6006
    2. Arize Cloud - Set ARIZE_API_KEY in .env, view at https://app.phoenix.arize.com
    
    Returns
    -------
    bool
        True if tracing was initialized, False if skipped/disabled.
    """
    global _tracer_initialized
    
    if _tracer_initialized:
        return True
    
    # Check if tracing is enabled (disabled by default to avoid connection errors)
    enable_tracing = os.getenv("ENABLE_TRACING", "false").lower() == "true"
    if not enable_tracing:
        logger.info("📊 Tracing disabled (set ENABLE_TRACING=true to enable)")
        return False
    
    arize_api_key = os.getenv("ARIZE_API_KEY")
    use_local = os.getenv("PHOENIX_LOCAL", "true").lower() == "true"
    
    try:
        from phoenix.otel import register
        from openinference.instrumentation.langchain import LangChainInstrumentor
        
        if use_local or not arize_api_key:
            # Use local Phoenix server (run `phoenix serve` first)
            tracer_provider = register(
                project_name="chain-council",
                endpoint="http://localhost:6006/v1/traces",
            )
            logger.info("✅ Phoenix tracing enabled (LOCAL) - view at http://localhost:6006")
        else:
            # Use Arize Phoenix cloud
            tracer_provider = register(
                project_name="chain-council",
                endpoint="https://app.phoenix.arize.com/v1/traces",
                headers={
                    "authorization": f"Bearer {arize_api_key}",
                },
            )
            logger.info("✅ Arize Phoenix tracing enabled - view at https://app.phoenix.arize.com")
        
        # Instrument LangChain
        LangChainInstrumentor().instrument(tracer_provider=tracer_provider)
        
        _tracer_initialized = True
        return True
        
    except ImportError:
        logger.warning("Arize Phoenix not installed. Run: pip install arize-phoenix openinference-instrumentation-langchain")
        return False
    except Exception as e:
        logger.warning(f"Arize tracing init failed: {e}")
        return False


# Try to initialize tracing on module load
init_arize_tracing()


@lru_cache(maxsize=1)
def get_llm(
    model: str = "gemini-2.0-flash",
    temperature: float = 0.7,
) -> ChatGoogleGenerativeAI:
    """
    Get a configured Gemini LLM instance.
    
    Parameters
    ----------
    model : str
        Gemini model to use. Options:
        - "gemini-2.0-flash" (fast, good for most tasks)
        - "gemini-2.0-flash-thinking" (for complex reasoning)
        - "gemini-1.5-pro" (highest quality)
    temperature : float
        Creativity level (0.0 = deterministic, 1.0 = creative)
    
    Returns
    -------
    ChatGoogleGenerativeAI
        Configured LangChain Gemini client.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        logger.warning("GEMINI_API_KEY not set. LLM calls will fail.")
        raise ValueError("GEMINI_API_KEY environment variable is required")
    
    logger.info(f"Initializing Gemini LLM: {model}")
    
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        temperature=temperature,
        convert_system_message_to_human=True,
    )


def get_agent_llm(agent_name: str) -> ChatGoogleGenerativeAI:
    """
    Get an LLM configured for a specific agent role.
    
    Different agents may benefit from different settings:
    - Architect: Higher creativity for strategy generation
    - Skeptic: Lower temperature for rigorous analysis
    - Executor: Deterministic for reliable tool calls
    
    Parameters
    ----------
    agent_name : str
        One of: 'architect', 'sensor', 'skeptic', 'executor'
    
    Returns
    -------
    ChatGoogleGenerativeAI
        Agent-specific LLM configuration.
    """
    configs = {
        "architect": {"model": "gemini-2.0-flash", "temperature": 0.7},
        "sensor": {"model": "gemini-2.0-flash", "temperature": 0.3},
        "skeptic": {"model": "gemini-2.0-flash", "temperature": 0.4},
        "executor": {"model": "gemini-2.0-flash", "temperature": 0.1},
    }
    
    config = configs.get(agent_name.lower(), {"model": "gemini-2.0-flash", "temperature": 0.5})
    
    # Don't use cache for different configs
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is required")
    
    return ChatGoogleGenerativeAI(
        model=config["model"],
        google_api_key=api_key,
        temperature=config["temperature"],
        convert_system_message_to_human=True,
    )

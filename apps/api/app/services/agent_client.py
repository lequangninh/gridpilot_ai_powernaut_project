import structlog
from langchain_anthropic import ChatAnthropic

from app.config import get_settings

logger = structlog.get_logger()

settings = get_settings()


def build_llm() -> ChatAnthropic | None:
    """Returns the chat model used to phrase AI diagnoses, or None if no API
    key is configured. Every caller must treat None (and any exception from
    the model) as "AI temporarily unavailable" and fall back to rule-based
    runbook diagnosis — see docs/reliability.md Scenario D.
    """
    if not settings.anthropic_api_key:
        logger.warning("ai_agent_disabled", reason="ANTHROPIC_API_KEY not set")
        return None
    try:
        return ChatAnthropic(model="claude-sonnet-5", api_key=settings.anthropic_api_key, timeout=15, max_retries=1)
    except Exception:
        logger.exception("ai_agent_llm_init_failed")
        return None

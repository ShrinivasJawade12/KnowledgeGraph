"""Lazily-created shared LLM client."""
from studygraph.llm_clients import LLMClient


_llm = None


def get_llm() -> LLMClient:
    global _llm
    if _llm is None:
        _llm = LLMClient()
    return _llm

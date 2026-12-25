"""Provider interfaces: real implementations plus offline fakes.

- ``llm.py``: ``LLMProvider`` interface, ``HttpLLMProvider`` (OpenAI-compatible JSON-schema),
  ``FakeLLM`` for tests.
- ``tripo.py``: ``CachedTripoProvider`` (disk cache first, optional remote generation).
- ``tts.py``: ``CachedTTSProvider`` (disk cache first, optional remote synthesis).
- ``NullTripo`` / ``NullTTS``: no-op defaults so scenes work with primitives and captions only.
"""
from .llm import FakeLLM, HttpLLMProvider, LLMError, LLMProvider
from .tripo import CachedTripoProvider, NullTripo, TripoProvider
from .tts import CachedTTSProvider, NullTTS, TTSProvider

__all__ = [
    "CachedTripoProvider",
    "CachedTTSProvider",
    "FakeLLM",
    "HttpLLMProvider",
    "LLMError",
    "LLMProvider",
    "NullTripo",
    "NullTTS",
    "TripoProvider",
    "TTSProvider",
]

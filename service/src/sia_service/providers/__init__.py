"""Provider interfaces so tests run offline with fakes and no API keys.

See docs/architecture/planner.md and docs/architecture/assets-voice.md. Tripo and TTS are out of
scope for this issue (W3/W4): the stubs here return empty assets so the orchestrator can call them
later without changing shape.
"""
from .llm import FakeLLM, HttpLLMProvider, LLMError, LLMProvider
from .tripo import NullTripo, TripoProvider
from .tts import NullTTS, TTSProvider

__all__ = [
    "FakeLLM",
    "HttpLLMProvider",
    "LLMError",
    "LLMProvider",
    "NullTripo",
    "NullTTS",
    "TripoProvider",
    "TTSProvider",
]

"""Stage 4: props and narration for a validated scene. See docs/architecture/assets-voice.md."""
from .cache import AssetCache, audio_key
from .providers import PropProvider, VoiceProvider
from .resolve import lookup_assets, prepare_assets

__all__ = [
    "AssetCache",
    "PropProvider",
    "VoiceProvider",
    "audio_key",
    "lookup_assets",
    "prepare_assets",
]

"""Step Inside the Answer — Python generation service (stages 1-4)."""

from .assets import AssetResolver, CachedAssetResolver
from .config import Settings
from .models import (
    SceneDocument,
    SceneRequest,
    SceneResponse,
    Station,
    TemplateManifest,
    TourSpec,
    ValidationIssue,
    ValidationResult,
)
from .orchestrator import SceneOrchestrator
from .planner import KnowledgeBase, PlannerLLM, RegistryKnowledgeBase, StubPlanner
from .templates import TemplateRegistry
from .validator import SceneValidator, validate_manifest_dict
from .voice import CachedVoiceSynthesizer, VoiceSynthesizer, cache_key

__all__ = [
    "AssetResolver",
    "CachedAssetResolver",
    "CachedVoiceSynthesizer",
    "KnowledgeBase",
    "PlannerLLM",
    "RegistryKnowledgeBase",
    "SceneDocument",
    "SceneOrchestrator",
    "SceneRequest",
    "SceneResponse",
    "SceneValidator",
    "Settings",
    "Station",
    "StubPlanner",
    "TemplateManifest",
    "TemplateRegistry",
    "TourSpec",
    "ValidationIssue",
    "ValidationResult",
    "VoiceSynthesizer",
    "cache_key",
    "validate_manifest_dict",
]

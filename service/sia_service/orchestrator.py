"""Orchestrator connecting stages 1-4: route -> plan -> validate -> 1x repair -> fallback."""

from __future__ import annotations

import uuid
from typing import Any

from .assets import AssetResolver, CachedAssetResolver
from .config import Settings
from .models import SceneDocument, SceneRequest, SceneResponse, SourceKind, ValidationIssue
from .planner import KnowledgeBase, PlannerLLM, RegistryKnowledgeBase, StubPlanner
from .templates import TemplateRegistry
from .validator import SceneValidator
from .voice import CachedVoiceSynthesizer, VoiceSynthesizer


class SceneOrchestrator:
    """Guarantees every prompt resolves to a valid SceneResponse (generated, repaired, or fallback)."""

    def __init__(
        self,
        registry: TemplateRegistry,
        validator: SceneValidator,
        planner: PlannerLLM,
        knowledge_base: KnowledgeBase,
        assets: AssetResolver,
        voice: VoiceSynthesizer,
        default_voice: str = "default",
    ) -> None:
        self.registry = registry
        self.validator = validator
        self.planner = planner
        self.knowledge_base = knowledge_base
        self.assets = assets
        self.voice = voice
        self.default_voice = default_voice

    @classmethod
    def from_settings(cls, settings: Settings) -> SceneOrchestrator:
        registry = TemplateRegistry(settings.templates_dir)
        validator = SceneValidator(registry=registry, schema_dir=settings.schema_dir)
        kb = RegistryKnowledgeBase(registry)
        planner = StubPlanner(registry)
        assets = CachedAssetResolver(cache_dir=settings.asset_cache_dir)
        voice = CachedVoiceSynthesizer(cache_dir=settings.asset_cache_dir)
        return cls(
            registry=registry,
            validator=validator,
            planner=planner,
            knowledge_base=kb,
            assets=assets,
            voice=voice,
            default_voice=settings.tts_voice,
        )

    def generate(self, request: SceneRequest) -> SceneResponse:
        trace_id = uuid.uuid4().hex
        warnings: list[str] = []
        prior_errors: tuple[ValidationIssue, ...] = ()

        template_id = self._resolve_template(request)
        if template_id is None:
            fallback_dict = self.registry.find_nearest_exemplar(request.prompt)
            warnings.append("Prompt did not match a CS & Algorithms template; returned nearest curated scene.")
            return self._build_response(
                scene_dict=fallback_dict,
                source="fallback",
                trace_id=trace_id,
                prior_errors=(),
                warnings=warnings,
            )

        context: dict[str, Any] = {
            "concepts": self.knowledge_base.search_concepts(request.prompt, template_id),
            "exemplars": self.knowledge_base.get_exemplars(template_id, k=1),
            "props": self.knowledge_base.list_props(template_id),
            "manifest": self.knowledge_base.get_template_manifest(template_id).summary(),
        }

        candidate = self.planner.plan(request, template_id, context)
        result = self.validator.validate(candidate)
        warnings.extend(result.warnings)

        if result.ok:
            return self._build_response(
                scene_dict=candidate,
                source="generated",
                trace_id=trace_id,
                prior_errors=(),
                warnings=warnings,
            )

        # Exactly ONE repair retry to keep latency and cost bounded.
        prior_errors = result.errors
        repaired = self.planner.repair(request, template_id, candidate, prior_errors)
        repaired_result = self.validator.validate(repaired)
        warnings.extend(repaired_result.warnings)

        if repaired_result.ok:
            return self._build_response(
                scene_dict=repaired,
                source="repaired",
                trace_id=trace_id,
                prior_errors=prior_errors,
                warnings=warnings,
            )

        prior_errors = repaired_result.errors
        fallback_dict = self.registry.find_nearest_exemplar(request.prompt, template_id=template_id)
        warnings.append("Candidate failed validation after 1 repair retry; returned curated fallback.")
        return self._build_response(
            scene_dict=fallback_dict,
            source="fallback",
            trace_id=trace_id,
            prior_errors=prior_errors,
            warnings=warnings,
        )

    def _resolve_template(self, request: SceneRequest) -> str | None:
        if request.preferred_template is not None:
            if self.registry.has_template(request.preferred_template):
                return request.preferred_template
            return None
        return self.planner.route_template(request.prompt)

    def _build_response(
        self,
        scene_dict: dict[str, Any],
        source: SourceKind,
        trace_id: str,
        prior_errors: tuple[ValidationIssue, ...],
        warnings: list[str],
    ) -> SceneResponse:
        scene = SceneDocument.from_dict(scene_dict)
        manifest = self.registry.get_manifest(scene.template)

        assets: dict[str, str] = {}
        for idx, station in enumerate(scene.stations):
            if station.prop is not None and station.prop not in assets:
                assets[station.prop] = self.assets.resolve_prop(station.prop)
            assets[f"audio:{idx}"] = self.voice.synthesize(station.say, self.default_voice)

        response = SceneResponse(
            scene=scene,
            assets=assets,
            source=source,
            trace_id=trace_id,
            template_title=manifest.title,
            validation_errors=prior_errors,
            warnings=tuple(warnings),
        )
        envelope_check = self.validator.validate_envelope(response.to_dict())
        if not envelope_check.ok:
            raise RuntimeError(f"Generated invalid response envelope: {envelope_check.errors}")
        return response

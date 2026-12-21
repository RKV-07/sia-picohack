"""Planner and agentic RAG interfaces (stages 1-2) plus offline stub."""

from __future__ import annotations

from typing import Any, Protocol

from .models import SceneRequest, TemplateManifest, ValidationIssue
from .templates import TemplateRegistry


class KnowledgeBase(Protocol):
    """Tools exposed to the planner agent (see docs/architecture/planner.md)."""

    def search_concepts(self, query: str, template_id: str) -> list[str]: ...

    def get_exemplars(self, template_id: str, k: int = 1) -> list[dict[str, Any]]: ...

    def list_props(self, template_id: str) -> list[str]: ...

    def get_template_manifest(self, template_id: str) -> TemplateManifest: ...


class PlannerLLM(Protocol):
    """Interface for routing prompts, filling template slots, and 1-shot repair."""

    def route_template(self, prompt: str) -> str | None: ...

    def plan(
        self,
        request: SceneRequest,
        template_id: str,
        context: dict[str, Any],
    ) -> dict[str, Any]: ...

    def repair(
        self,
        request: SceneRequest,
        template_id: str,
        bad_output: dict[str, Any],
        errors: tuple[ValidationIssue, ...],
    ) -> dict[str, Any]: ...


class RegistryKnowledgeBase:
    """Offline KnowledgeBase backed solely by templates/ manifests and exemplars."""

    def __init__(self, registry: TemplateRegistry) -> None:
        self.registry = registry

    def search_concepts(self, query: str, template_id: str) -> list[str]:
        manifest = self.registry.get_manifest(template_id)
        return [
            f"{manifest.title} ({manifest.concept_family}): {manifest.metaphor}",
        ]

    def get_exemplars(self, template_id: str, k: int = 1) -> list[dict[str, Any]]:
        exemplars = list(self.registry.get_exemplars(template_id).values())
        return exemplars[:k]

    def list_props(self, template_id: str) -> list[str]:
        manifest = self.registry.get_manifest(template_id)
        return [prop.slug for prop in manifest.suggested_props]

    def get_template_manifest(self, template_id: str) -> TemplateManifest:
        return self.registry.get_manifest(template_id)


class StubPlanner:
    """Deterministic offline planner that routes by keyword and returns curated exemplars."""

    def __init__(self, registry: TemplateRegistry) -> None:
        self.registry = registry

    def route_template(self, prompt: str) -> str | None:
        return self.registry.route_by_keywords(prompt)

    def plan(
        self,
        request: SceneRequest,
        template_id: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        return self.registry.get_default_exemplar(template_id)

    def repair(
        self,
        request: SceneRequest,
        template_id: str,
        bad_output: dict[str, Any],
        errors: tuple[ValidationIssue, ...],
    ) -> dict[str, Any]:
        return self.registry.get_default_exemplar(template_id)

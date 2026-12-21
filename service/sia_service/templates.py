"""Loader and offline lookup registry for templates/."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import TemplateManifest

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


class TemplateRegistry:
    """Reads templates/*/manifest.json and templates/*/exemplars/*.json."""

    def __init__(self, templates_dir: Path) -> None:
        self.templates_dir = templates_dir
        self._manifests: dict[str, TemplateManifest] = {}
        self._raw_manifests: dict[str, dict[str, Any]] = {}
        self._exemplars: dict[str, dict[str, dict[str, Any]]] = {}
        self._load()

    def _load(self) -> None:
        if not self.templates_dir.is_dir():
            raise FileNotFoundError(f"Templates directory not found: {self.templates_dir}")

        for entry in sorted(self.templates_dir.iterdir()):
            manifest_path = entry / "manifest.json"
            if not entry.is_dir() or not manifest_path.is_file():
                continue

            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = TemplateManifest.from_dict(raw)
            if manifest.id != entry.name:
                raise ValueError(
                    f"Manifest id '{manifest.id}' does not match directory '{entry.name}'"
                )
            self._manifests[manifest.id] = manifest
            self._raw_manifests[manifest.id] = raw

            exemplar_map: dict[str, dict[str, Any]] = {}
            exemplars_dir = entry / "exemplars"
            if exemplars_dir.is_dir():
                for exemplar_file in sorted(exemplars_dir.glob("*.json")):
                    exemplar_map[exemplar_file.name] = json.loads(
                        exemplar_file.read_text(encoding="utf-8")
                    )
            self._exemplars[manifest.id] = exemplar_map

    def list_manifests(self) -> list[TemplateManifest]:
        return list(self._manifests.values())

    def get_manifest(self, template_id: str) -> TemplateManifest:
        return self._manifests[template_id]

    def get_raw_manifest(self, template_id: str) -> dict[str, Any]:
        return self._raw_manifests[template_id]

    def has_template(self, template_id: str) -> bool:
        return template_id in self._manifests

    def get_exemplars(self, template_id: str) -> dict[str, dict[str, Any]]:
        return dict(self._exemplars.get(template_id, {}))

    def get_default_exemplar(self, template_id: str) -> dict[str, Any]:
        manifest = self.get_manifest(template_id)
        exemplars = self._exemplars.get(template_id, {})
        if manifest.default_exemplar not in exemplars:
            raise FileNotFoundError(
                f"Default exemplar '{manifest.default_exemplar}' missing for '{template_id}'"
            )
        return dict(exemplars[manifest.default_exemplar])

    def route_by_keywords(self, prompt: str) -> str | None:
        """Return best-matching template ID using keyword/phrase overlap, or None."""
        lowered = prompt.lower()
        prompt_tokens = _tokenize(lowered)
        best_id: str | None = None
        best_score = 0

        for manifest in self._manifests.values():
            score = 0
            for keyword in manifest.fallback_keywords:
                kw_lower = keyword.lower()
                if " " in kw_lower or "-" in kw_lower or "(" in kw_lower:
                    if kw_lower in lowered:
                        score += 3
                elif kw_lower in prompt_tokens:
                    score += 2
            score += len(prompt_tokens & _tokenize(manifest.concept_family))
            score += len(prompt_tokens & _tokenize(manifest.title))
            if score > best_score:
                best_score = score
                best_id = manifest.id

        return best_id if best_score > 0 else None

    def find_nearest_exemplar(
        self, prompt: str, template_id: str | None = None
    ) -> dict[str, Any]:
        """Pick the closest curated exemplar for offline fallback (never fails if pool is non-empty)."""
        if template_id is not None and template_id in self._manifests:
            return self.get_default_exemplar(template_id)

        routed = self.route_by_keywords(prompt)
        if routed is not None:
            return self.get_default_exemplar(routed)

        prompt_tokens = _tokenize(prompt)
        best_exemplar: dict[str, Any] | None = None
        best_overlap = -1
        for manifest in self._manifests.values():
            exemplar = self.get_default_exemplar(manifest.id)
            candidate_tokens = _tokenize(f"{manifest.title} {exemplar.get('concept', '')}")
            overlap = len(prompt_tokens & candidate_tokens)
            if overlap > best_overlap:
                best_overlap = overlap
                best_exemplar = exemplar

        if best_exemplar is None:
            raise RuntimeError("No curated exemplars loaded in TemplateRegistry")
        return best_exemplar

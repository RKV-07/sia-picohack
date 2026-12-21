"""Schema, template-manifest, and content validator for Scene DSL v0."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import (
    DSL_VERSION,
    MAX_CONCEPT_CHARS,
    MAX_LABEL_CHARS,
    MAX_SAY_WORDS,
    MAX_STATIONS,
    TOUR_SECONDS,
    TemplateManifest,
    ValidationIssue,
    ValidationResult,
)
from .templates import TemplateRegistry

SLUG_RE = re.compile(r"^[a-z][a-z0-9_]*$")
PROP_RE = re.compile(r"^(tripo|lib):[a-z0-9][a-z0-9_-]*$")
ASSET_KEY_RE = re.compile(r"^((tripo|lib):[a-z0-9][a-z0-9_-]*|audio:[0-5])$")
EXEMPLAR_FILE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*\.json$")
MARKDOWN_LINE_RE = re.compile(r"(?m)^\s*(#{1,6}\s|[-*]\s|\d+\.\s)")

REQUIRED_SCENE_KEYS = frozenset({"dsl_version", "template", "concept", "stations", "tour"})
ALLOWED_STATION_KEYS = frozenset({"anchor", "label", "say", "prop"})
REQUIRED_STATION_KEYS = frozenset({"anchor", "label", "say"})
ALLOWED_TOUR_KEYS = frozenset({"seconds", "path"})
ALLOWED_ENVELOPE_KEYS = frozenset(
    {"scene", "assets", "source", "trace_id", "template_title", "validation_errors", "warnings"}
)
REQUIRED_ENVELOPE_KEYS = frozenset({"scene", "assets", "source", "trace_id"})
ALLOWED_SOURCES = frozenset({"generated", "repaired", "fallback"})

ALLOWED_MANIFEST_KEYS = frozenset(
    {
        "id",
        "title",
        "concept_family",
        "metaphor",
        "anchors",
        "required_anchors",
        "tour_paths",
        "max_stations",
        "default_exemplar",
        "status",
        "target_week",
        "suggested_props",
        "fallback_keywords",
    }
)
REQUIRED_MANIFEST_KEYS = ALLOWED_MANIFEST_KEYS - {"suggested_props", "fallback_keywords"}
ALLOWED_STATUSES = frozenset({"scaffold", "authored", "polished"})
ALLOWED_WEEKS = frozenset({"W2", "W6"})


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and len(value.strip()) > 0


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_manifest_dict(data: Any, expected_id: str | None = None) -> list[ValidationIssue]:
    """Validate a raw templates/<id>/manifest.json dict."""
    issues: list[ValidationIssue] = []
    if not isinstance(data, dict):
        return [ValidationIssue("manifest_type", "$", "Manifest must be a JSON object.")]

    unknown = sorted(set(data.keys()) - ALLOWED_MANIFEST_KEYS)
    if unknown:
        issues.append(
            ValidationIssue("manifest_unknown_key", "$", f"Unknown manifest fields: {unknown}")
        )

    for key in sorted(REQUIRED_MANIFEST_KEYS - set(data.keys())):
        issues.append(ValidationIssue("manifest_missing_key", key, f"Missing required field '{key}'."))

    manifest_id = data.get("id")
    if expected_id is not None and manifest_id != expected_id:
        issues.append(
            ValidationIssue(
                "manifest_id_mismatch",
                "id",
                f"Manifest id '{manifest_id}' does not match directory '{expected_id}'.",
            )
        )

    anchors = data.get("anchors")
    anchor_set: set[str] = set()
    if not isinstance(anchors, list) or not (1 <= len(anchors) <= MAX_STATIONS):
        issues.append(
            ValidationIssue("manifest_anchors", "anchors", f"anchors must be 1..{MAX_STATIONS} strings.")
        )
    else:
        for idx, anchor in enumerate(anchors):
            if not isinstance(anchor, str) or not SLUG_RE.match(anchor):
                issues.append(
                    ValidationIssue("manifest_anchor_slug", f"anchors[{idx}]", f"Invalid anchor '{anchor}'.")
                )
            elif anchor in anchor_set:
                issues.append(
                    ValidationIssue("manifest_anchor_dup", f"anchors[{idx}]", f"Duplicate anchor '{anchor}'.")
                )
            else:
                anchor_set.add(anchor)

    required_anchors = data.get("required_anchors")
    if not isinstance(required_anchors, list):
        issues.append(
            ValidationIssue("manifest_required_anchors", "required_anchors", "Must be an array of slugs.")
        )
    else:
        seen_req: set[str] = set()
        for idx, anchor in enumerate(required_anchors):
            if not isinstance(anchor, str) or anchor not in anchor_set:
                issues.append(
                    ValidationIssue(
                        "manifest_required_unknown",
                        f"required_anchors[{idx}]",
                        f"Required anchor '{anchor}' is not listed in anchors.",
                    )
                )
            elif anchor in seen_req:
                issues.append(
                    ValidationIssue(
                        "manifest_required_dup",
                        f"required_anchors[{idx}]",
                        f"Duplicate required anchor '{anchor}'.",
                    )
                )
            else:
                seen_req.add(anchor)

    tour_paths = data.get("tour_paths")
    if not isinstance(tour_paths, list) or len(tour_paths) < 1:
        issues.append(
            ValidationIssue("manifest_tour_paths", "tour_paths", "Must declare at least one tour path.")
        )
    else:
        seen_paths: set[str] = set()
        for idx, path in enumerate(tour_paths):
            if not isinstance(path, str) or not SLUG_RE.match(path):
                issues.append(
                    ValidationIssue("manifest_tour_slug", f"tour_paths[{idx}]", f"Invalid tour path '{path}'.")
                )
            elif path in seen_paths:
                issues.append(
                    ValidationIssue("manifest_tour_dup", f"tour_paths[{idx}]", f"Duplicate tour path '{path}'.")
                )
            else:
                seen_paths.add(path)

    max_stations = data.get("max_stations")
    if not _is_strict_int(max_stations) or not (1 <= max_stations <= MAX_STATIONS):
        issues.append(
            ValidationIssue(
                "manifest_max_stations",
                "max_stations",
                f"max_stations must be an integer between 1 and {MAX_STATIONS}.",
            )
        )

    default_exemplar = data.get("default_exemplar")
    if not isinstance(default_exemplar, str) or not EXEMPLAR_FILE_RE.match(default_exemplar):
        issues.append(
            ValidationIssue(
                "manifest_default_exemplar",
                "default_exemplar",
                f"Invalid exemplar filename '{default_exemplar}'.",
            )
        )

    if data.get("status") not in ALLOWED_STATUSES:
        issues.append(ValidationIssue("manifest_status", "status", "Invalid template status."))

    if data.get("target_week") not in ALLOWED_WEEKS:
        issues.append(ValidationIssue("manifest_week", "target_week", "target_week must be W2 or W6."))

    for text_field in ("title", "concept_family", "metaphor"):
        if text_field in data and not _is_non_empty_str(data[text_field]):
            issues.append(
                ValidationIssue("manifest_empty_text", text_field, f"'{text_field}' must be non-empty.")
            )

    for idx, prop in enumerate(data.get("suggested_props", [])):
        if not isinstance(prop, dict) or set(prop.keys()) != {"slug", "description"}:
            issues.append(
                ValidationIssue(
                    "manifest_prop_shape",
                    f"suggested_props[{idx}]",
                    "Suggested prop must contain exactly 'slug' and 'description'.",
                )
            )
        elif not isinstance(prop.get("slug"), str) or not PROP_RE.match(prop["slug"]):
            issues.append(
                ValidationIssue(
                    "manifest_prop_slug",
                    f"suggested_props[{idx}].slug",
                    f"Invalid prop reference '{prop.get('slug')}'.",
                )
            )
        elif not _is_non_empty_str(prop.get("description")):
            issues.append(
                ValidationIssue(
                    "manifest_prop_desc",
                    f"suggested_props[{idx}].description",
                    "Prop description must be non-empty.",
                )
            )

    return issues


class SceneValidator:
    """Validates candidate Scene DSL v0 payloads against schema and manifest rules."""

    def __init__(self, registry: TemplateRegistry, schema_dir: Path | None = None) -> None:
        self.registry = registry
        self.schema_dir = schema_dir

    def validate(self, doc: Any) -> ValidationResult:
        errors: list[ValidationIssue] = []
        warnings: list[str] = []

        if not isinstance(doc, dict):
            return ValidationResult(
                errors=(ValidationIssue("scene_type", "$", "Scene document must be a JSON object."),)
            )

        unknown_top = sorted(set(doc.keys()) - REQUIRED_SCENE_KEYS)
        if unknown_top:
            errors.append(
                ValidationIssue("unknown_field", "$", f"Unknown top-level field(s): {unknown_top}")
            )

        for key in sorted(REQUIRED_SCENE_KEYS - set(doc.keys())):
            errors.append(ValidationIssue("missing_field", key, f"Missing required field '{key}'."))

        if "dsl_version" in doc and doc["dsl_version"] != DSL_VERSION:
            errors.append(
                ValidationIssue(
                    "invalid_dsl_version",
                    "dsl_version",
                    f"Expected dsl_version '{DSL_VERSION}', got {doc['dsl_version']!r}.",
                )
            )

        manifest: TemplateManifest | None = None
        template_id = doc.get("template")
        if "template" in doc:
            if not isinstance(template_id, str) or not self.registry.has_template(template_id):
                errors.append(
                    ValidationIssue(
                        "unknown_template",
                        "template",
                        f"Unknown template id {template_id!r}.",
                    )
                )
            else:
                manifest = self.registry.get_manifest(template_id)

        if "concept" in doc:
            concept = doc["concept"]
            if not _is_non_empty_str(concept):
                errors.append(ValidationIssue("empty_concept", "concept", "concept must be non-empty."))
            elif len(concept) > MAX_CONCEPT_CHARS:
                errors.append(
                    ValidationIssue(
                        "concept_too_long",
                        "concept",
                        f"concept exceeds {MAX_CONCEPT_CHARS} characters ({len(concept)}).",
                    )
                )

        if "stations" in doc:
            self._validate_stations(doc["stations"], manifest, errors, warnings)

        if "tour" in doc:
            self._validate_tour(doc["tour"], manifest, errors)

        return ValidationResult(errors=tuple(errors), warnings=tuple(warnings))

    def _validate_stations(
        self,
        stations: Any,
        manifest: TemplateManifest | None,
        errors: list[ValidationIssue],
        warnings: list[str],
    ) -> None:
        if not isinstance(stations, list):
            errors.append(ValidationIssue("stations_type", "stations", "stations must be an array."))
            return

        max_allowed = manifest.max_stations if manifest is not None else MAX_STATIONS
        if len(stations) < 1:
            errors.append(
                ValidationIssue("too_few_stations", "stations", "Scene must have at least 1 station.")
            )
            return
        if len(stations) > max_allowed:
            errors.append(
                ValidationIssue(
                    "too_many_stations",
                    "stations",
                    f"Scene has {len(stations)} stations; maximum allowed is {max_allowed}.",
                )
            )

        seen_anchors: set[str] = set()
        for idx, station in enumerate(stations):
            path = f"stations[{idx}]"
            if not isinstance(station, dict):
                errors.append(ValidationIssue("station_type", path, "Station must be an object."))
                continue

            unknown = sorted(set(station.keys()) - ALLOWED_STATION_KEYS)
            if unknown:
                errors.append(
                    ValidationIssue("unknown_station_field", path, f"Unknown field(s): {unknown}")
                )

            for key in sorted(REQUIRED_STATION_KEYS - set(station.keys())):
                errors.append(
                    ValidationIssue("missing_station_field", f"{path}.{key}", f"Missing '{key}'.")
                )

            if "anchor" in station:
                anchor = station["anchor"]
                if not isinstance(anchor, str) or not SLUG_RE.match(anchor):
                    errors.append(
                        ValidationIssue("invalid_anchor_format", f"{path}.anchor", f"Bad anchor {anchor!r}.")
                    )
                else:
                    if anchor in seen_anchors:
                        errors.append(
                            ValidationIssue("duplicate_anchor", f"{path}.anchor", f"Duplicate anchor '{anchor}'.")
                        )
                    seen_anchors.add(anchor)
                    if manifest is not None and anchor not in manifest.anchors:
                        errors.append(
                            ValidationIssue(
                                "unknown_anchor",
                                f"{path}.anchor",
                                f"Anchor '{anchor}' not defined by template '{manifest.id}'.",
                            )
                        )

            if "label" in station:
                label = station["label"]
                if not _is_non_empty_str(label):
                    errors.append(ValidationIssue("empty_label", f"{path}.label", "label must be non-empty."))
                elif len(label) > MAX_LABEL_CHARS:
                    errors.append(
                        ValidationIssue(
                            "label_too_long",
                            f"{path}.label",
                            f"label exceeds {MAX_LABEL_CHARS} chars ({len(label)}).",
                        )
                    )
                elif not label.isascii():
                    warnings.append(f"{path}.label contains non-ASCII characters.")

            if "say" in station:
                say = station["say"]
                if not _is_non_empty_str(say):
                    errors.append(ValidationIssue("empty_say", f"{path}.say", "say must be non-empty."))
                else:
                    words = say.split()
                    if len(words) > MAX_SAY_WORDS:
                        errors.append(
                            ValidationIssue(
                                "say_too_long",
                                f"{path}.say",
                                f"say exceeds {MAX_SAY_WORDS} words ({len(words)}).",
                            )
                        )
                    if "```" in say or MARKDOWN_LINE_RE.search(say):
                        errors.append(
                            ValidationIssue(
                                "say_contains_markdown",
                                f"{path}.say",
                                "say must be plain English text without markdown or code fences.",
                            )
                        )
                    elif not say.isascii():
                        warnings.append(f"{path}.say contains non-ASCII characters.")

            if "prop" in station:
                prop = station["prop"]
                if not isinstance(prop, str) or not PROP_RE.match(prop):
                    errors.append(
                        ValidationIssue(
                            "invalid_prop_ref",
                            f"{path}.prop",
                            f"prop must match tripo:<slug> or lib:<slug>, got {prop!r}.",
                        )
                    )

        if manifest is not None:
            for req in manifest.required_anchors:
                if req not in seen_anchors:
                    errors.append(
                        ValidationIssue(
                            "missing_required_anchor",
                            "stations",
                            f"Template '{manifest.id}' requires anchor '{req}'.",
                        )
                    )

    def _validate_tour(
        self,
        tour: Any,
        manifest: TemplateManifest | None,
        errors: list[ValidationIssue],
    ) -> None:
        if not isinstance(tour, dict):
            errors.append(ValidationIssue("tour_type", "tour", "tour must be an object."))
            return

        unknown = sorted(set(tour.keys()) - ALLOWED_TOUR_KEYS)
        if unknown:
            errors.append(ValidationIssue("unknown_tour_field", "tour", f"Unknown field(s): {unknown}"))

        for key in sorted(ALLOWED_TOUR_KEYS - set(tour.keys())):
            errors.append(ValidationIssue("missing_tour_field", f"tour.{key}", f"Missing '{key}'."))

        if "seconds" in tour:
            seconds = tour["seconds"]
            if not _is_strict_int(seconds) or seconds != TOUR_SECONDS:
                errors.append(
                    ValidationIssue(
                        "invalid_tour_seconds",
                        "tour.seconds",
                        f"tour.seconds must be integer {TOUR_SECONDS}, got {seconds!r}.",
                    )
                )

        if "path" in tour:
            path = tour["path"]
            if not isinstance(path, str) or not SLUG_RE.match(path):
                errors.append(
                    ValidationIssue("invalid_tour_path", "tour.path", f"Bad tour path {path!r}.")
                )
            elif manifest is not None and path not in manifest.tour_paths:
                errors.append(
                    ValidationIssue(
                        "invalid_tour_path",
                        "tour.path",
                        f"Tour path '{path}' not defined by template '{manifest.id}'.",
                    )
                )

    def validate_envelope(self, payload: Any) -> ValidationResult:
        """Validate a POST /scenes response envelope."""
        errors: list[ValidationIssue] = []
        warnings: list[str] = []
        if not isinstance(payload, dict):
            return ValidationResult(
                errors=(ValidationIssue("envelope_type", "$", "Response envelope must be an object."),)
            )

        unknown = sorted(set(payload.keys()) - ALLOWED_ENVELOPE_KEYS)
        if unknown:
            errors.append(ValidationIssue("envelope_unknown_key", "$", f"Unknown keys: {unknown}"))
        for key in sorted(REQUIRED_ENVELOPE_KEYS - set(payload.keys())):
            errors.append(ValidationIssue("envelope_missing_key", key, f"Missing '{key}'."))

        if "scene" in payload:
            scene_res = self.validate(payload["scene"])
            errors.extend(scene_res.errors)
            warnings.extend(scene_res.warnings)

        if "assets" in payload:
            assets = payload["assets"]
            if not isinstance(assets, dict):
                errors.append(ValidationIssue("envelope_assets_type", "assets", "assets must be an object."))
            else:
                for key, value in assets.items():
                    if not isinstance(key, str) or not ASSET_KEY_RE.match(key):
                        errors.append(
                            ValidationIssue("envelope_asset_key", f"assets.{key}", f"Invalid asset key '{key}'.")
                        )
                    if not _is_non_empty_str(value):
                        errors.append(
                            ValidationIssue(
                                "envelope_asset_value",
                                f"assets.{key}",
                                f"Asset URI for '{key}' must be non-empty.",
                            )
                        )

        if "source" in payload and payload["source"] not in ALLOWED_SOURCES:
            errors.append(ValidationIssue("envelope_source", "source", f"Invalid source {payload['source']!r}."))

        if "trace_id" in payload and not _is_non_empty_str(payload["trace_id"]):
            errors.append(ValidationIssue("envelope_trace_id", "trace_id", "trace_id must be non-empty."))

        return ValidationResult(errors=tuple(errors), warnings=tuple(warnings))

    def validate_with_jsonschema(self, doc: dict[str, Any], schema_name: str = "scene-dsl-v0.schema.json") -> None:
        """Validate using jsonschema Draft 2020-12 if installed (optional extra)."""
        if self.schema_dir is None:
            raise ValueError("schema_dir must be configured to run jsonschema validation.")
        try:
            import jsonschema  # type: ignore[import-not-found]
            from referencing import Registry, Resource  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ImportError(
                "Optional dependency 'jsonschema' is not installed. "
                "Install with: pip install -e 'service/[schema]'"
            ) from exc

        resources: list[tuple[str, Resource[Any]]] = []
        for schema_file in sorted(self.schema_dir.glob("*.schema.json")):
            loaded = json.loads(schema_file.read_text(encoding="utf-8"))
            schema_id = loaded.get("$id", schema_file.name)
            resources.append((schema_id, Resource.from_contents(loaded)))

        target_schema = json.loads((self.schema_dir / schema_name).read_text(encoding="utf-8"))
        ref_registry: Registry[Any] = Registry().with_resources(resources)
        validator = jsonschema.Draft202012Validator(target_schema, registry=ref_registry)
        validator.validate(doc)

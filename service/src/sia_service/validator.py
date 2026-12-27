"""Scene validation: JSON Schema + template-manifest rules + cheap content checks.

Every failure is a structured :class:`ValidationError` (``code``, ``path``, ``message``) so the
repair step can feed the errors back to the LLM and tests can assert the exact rule that fired.
See docs/architecture/validator.md.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import paths


@dataclass(frozen=True)
class ValidationError:
    """One rule violation. ``path`` is a JSON-pointer-like path such as ``stations/0/say``."""

    code: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "path": self.path, "message": self.message}

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def load_json(path: Path) -> dict[str, Any]:
    """Read a JSON object. Raises OSError or ValueError when the file is missing or damaged."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} is not a JSON object")
    return data


def load_schema() -> dict:
    return load_json(paths.schema_path())


def load_manifest(template_id: str) -> dict:
    return load_json(paths.manifest_path(template_id))


def available_templates() -> list[str]:
    """Template ids that have a manifest file on disk."""
    return sorted(p.name[: -len(".manifest.json")] for p in paths.templates_dir().glob("*.manifest.json"))


def _path_str(parts: Any) -> str:
    text = "/".join(str(p) for p in parts)
    return text or "<root>"


def _schema_code(err: Any, path: str) -> str:
    """Map a jsonschema error to a stable, repair-friendly error code."""
    keyword = err.validator
    if keyword == "required":
        return "missing_field"
    if keyword == "additionalProperties":
        return "unknown_field"
    if keyword == "enum":
        return "invalid_enum"
    if keyword == "const":
        return "invalid_const"
    if keyword == "type":
        return "invalid_type"
    if keyword == "maxItems":
        return "too_many_stations"
    if keyword == "minItems":
        return "no_stations"
    if keyword == "maxLength":
        return "label_too_long" if path.endswith("label") else "text_too_long"
    if keyword == "minLength":
        return "empty_text"
    if keyword == "pattern":
        value = "" if err.instance is None else str(err.instance)
        if path.endswith("say"):
            if "`" in value:
                return "markdown_in_say"
            if not value.strip():
                return "empty_text"
            return "say_too_many_words"
        if path.endswith("prop"):
            return "invalid_prop"
        if path.endswith("anchor"):
            return "invalid_anchor"
        if path.endswith("tour/path"):
            return "invalid_tour_path"
        if path.endswith("label") or path == "concept":
            return "empty_text"
        return "invalid_pattern"
    return f"schema_{keyword}"


def _error_path(err: Any) -> str:
    """For ``required`` errors, point at the missing property; otherwise the error location."""
    parts = list(err.absolute_path)
    if err.validator == "required" and isinstance(err.instance, dict):
        missing = [k for k in err.validator_value if k not in err.instance]
        if len(missing) == 1:
            parts.append(missing[0])
    return _path_str(parts)


def schema_errors(scene: Any, schema: dict) -> list[ValidationError]:
    """Rules from schema/scene.schema.json: types, required fields, enums, length limits."""
    validator = Draft202012Validator(schema)
    errors = []
    for e in sorted(validator.iter_errors(scene), key=lambda e: list(e.absolute_path)):
        path = _error_path(e)
        errors.append(ValidationError(_schema_code(e, path), path, e.message))
    return errors


def template_errors(scene: dict, manifest: dict) -> list[ValidationError]:
    """Rules that JSON Schema cannot express; assumes the scene passed the schema."""
    errors: list[ValidationError] = []
    if scene.get("template") != manifest.get("id"):
        errors.append(
            ValidationError(
                "wrong_template",
                "template",
                f"template {scene.get('template')!r} does not match manifest {manifest.get('id')!r}",
            )
        )
    stations = scene.get("stations")
    if not isinstance(stations, list):
        return errors

    if len(stations) > manifest.get("max_stations", len(stations)):
        errors.append(
            ValidationError(
                "too_many_stations",
                "stations",
                f"{len(stations)} stations exceeds max_stations={manifest['max_stations']}",
            )
        )

    anchors = [s.get("anchor") for s in stations if isinstance(s, dict)]
    allowed = set(manifest.get("anchors", []))
    seen: set[str] = set()
    for i, station in enumerate(stations):
        anchor = station.get("anchor") if isinstance(station, dict) else None
        if anchor not in allowed:
            errors.append(
                ValidationError("unknown_anchor", f"stations/{i}/anchor", f"unknown anchor {anchor!r}")
            )
        elif anchor in seen:
            errors.append(
                ValidationError("duplicate_anchor", f"stations/{i}/anchor", f"duplicate anchor {anchor!r}")
            )
        seen.add(anchor)

    for anchor in manifest.get("required_anchors", []):
        if anchor not in anchors:
            errors.append(
                ValidationError(
                    "missing_required_anchor", "stations", f"missing required anchor {anchor!r}"
                )
            )

    tour = scene.get("tour")
    if isinstance(tour, dict) and tour.get("path") not in manifest.get("tour_paths", []):
        errors.append(
            ValidationError(
                "unknown_tour_path",
                "tour/path",
                f"tour.path {tour.get('path')!r} not in {manifest.get('tour_paths')}",
            )
        )
    return errors


_MARKDOWN_PATTERNS = (
    re.compile(r"`"),
    re.compile(r"\*\*|__"),
    re.compile(r"(?m)^\s{0,3}#{1,6}\s"),
    re.compile(r"(?m)^\s*[-*+]\s"),
    re.compile(r"\[[^\]]+\]\([^)]+\)"),
)


def _has_markdown(text: str) -> bool:
    return any(pattern.search(text) for pattern in _MARKDOWN_PATTERNS)


def _non_latin_letters(text: str) -> list[str]:
    """Letters whose Unicode name is not LATIN (e.g. CJK, Cyrillic, Greek).

    Styled Latin letters used in maths, such as the superscript in ``O(2ⁿ)``, count as Latin.
    """
    bad: list[str] = []
    for ch in text:
        plain = unicodedata.normalize("NFKC", ch)
        if any(c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") for c in plain):
            bad.append(ch)
    return bad


def client_errors(scene: dict) -> list[ValidationError]:
    """Values Python's JSON Schema check accepts but the Kotlin loader rejects."""
    errors: list[ValidationError] = []
    for i, station in enumerate(scene["stations"]):
        if station.get("prop", "").endswith("\n"):  # `$` in a Python regex allows this
            errors.append(
                ValidationError("invalid_prop", f"stations/{i}/prop", "prop must not end with a newline")
            )
    if not isinstance(scene["tour"]["seconds"], int):  # 30.0 equals the const 30
        errors.append(ValidationError("invalid_type", "tour/seconds", "tour.seconds must be the integer 30"))
    return errors


def content_errors(scene: dict) -> list[ValidationError]:
    """Cheap content checks: no empty strings, no markdown in ``say``, English only."""
    errors: list[ValidationError] = []

    def check(path: str, text: Any, *, markdown: bool = False) -> None:
        if not isinstance(text, str):
            return
        if not text.strip():
            errors.append(ValidationError("empty_text", path, "text must not be empty"))
            return
        if any("\ud800" <= ch <= "\udfff" for ch in text):  # half an emoji; cannot be sent as UTF-8
            errors.append(ValidationError("invalid_text", path, "text contains a broken character"))
        if markdown and _has_markdown(text):
            errors.append(
                ValidationError("markdown_in_say", path, "say must be plain narration, no markdown")
            )
        bad = _non_latin_letters(text)
        if bad:
            sample = "".join(sorted(set(bad)))[:10]
            errors.append(
                ValidationError("non_english_text", path, f"text must be English only; found {sample!r}")
            )

    check("concept", scene.get("concept"))
    stations = scene.get("stations")
    if isinstance(stations, list):
        for i, station in enumerate(stations):
            if not isinstance(station, dict):
                continue
            check(f"stations/{i}/label", station.get("label"))
            check(f"stations/{i}/say", station.get("say"), markdown=True)
    return errors


def validate(scene: Any, schema: dict, manifest: dict | None = None) -> list[ValidationError]:
    """Return structured errors; empty means valid.

    Schema failures short-circuit (template/content checks assume a well-formed document).
    """
    errors = schema_errors(scene, schema)
    if errors:
        return errors
    errors.extend(client_errors(scene))
    if manifest is not None:
        errors.extend(template_errors(scene, manifest))
    errors.extend(content_errors(scene))
    return errors

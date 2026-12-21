"""Immutable data models matching schema/*.schema.json."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

DSL_VERSION = "0"
TOUR_SECONDS = 30
MAX_STATIONS = 6
MAX_CONCEPT_CHARS = 80
MAX_LABEL_CHARS = 40
MAX_SAY_WORDS = 25

SourceKind = Literal["generated", "repaired", "fallback"]
InputKind = Literal["text", "photo", "file"]
TemplateStatus = Literal["scaffold", "authored", "polished"]


@dataclass(frozen=True)
class Station:
    """One locus along a template route."""

    anchor: str
    label: str
    say: str
    prop: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "anchor": self.anchor,
            "label": self.label,
            "say": self.say,
        }
        if self.prop is not None:
            payload["prop"] = self.prop
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Station:
        return cls(
            anchor=data["anchor"],
            label=data["label"],
            say=data["say"],
            prop=data.get("prop"),
        )


@dataclass(frozen=True)
class TourSpec:
    """Camera tour specification for the 30-second MP4 export."""

    seconds: int
    path: str

    def to_dict(self) -> dict[str, Any]:
        return {"seconds": self.seconds, "path": self.path}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TourSpec:
        return cls(seconds=data["seconds"], path=data["path"])


@dataclass(frozen=True)
class SceneDocument:
    """Scene DSL v0 document shared by the service and PICO client."""

    dsl_version: str
    template: str
    concept: str
    stations: tuple[Station, ...]
    tour: TourSpec

    def to_dict(self) -> dict[str, Any]:
        return {
            "dsl_version": self.dsl_version,
            "template": self.template,
            "concept": self.concept,
            "stations": [station.to_dict() for station in self.stations],
            "tour": self.tour.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SceneDocument:
        return cls(
            dsl_version=data["dsl_version"],
            template=data["template"],
            concept=data["concept"],
            stations=tuple(Station.from_dict(item) for item in data["stations"]),
            tour=TourSpec.from_dict(data["tour"]),
        )


@dataclass(frozen=True)
class PropSuggestion:
    """Cached or recommended prop hint listed in a template manifest."""

    slug: str
    description: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PropSuggestion:
        return cls(slug=data["slug"], description=data["description"])


@dataclass(frozen=True)
class TemplateManifest:
    """Loaded templates/<id>/manifest.json rules."""

    id: str
    title: str
    concept_family: str
    metaphor: str
    anchors: tuple[str, ...]
    required_anchors: tuple[str, ...]
    tour_paths: tuple[str, ...]
    max_stations: int
    default_exemplar: str
    status: TemplateStatus
    target_week: str
    suggested_props: tuple[PropSuggestion, ...] = ()
    fallback_keywords: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TemplateManifest:
        return cls(
            id=data["id"],
            title=data["title"],
            concept_family=data["concept_family"],
            metaphor=data["metaphor"],
            anchors=tuple(data["anchors"]),
            required_anchors=tuple(data["required_anchors"]),
            tour_paths=tuple(data["tour_paths"]),
            max_stations=data["max_stations"],
            default_exemplar=data["default_exemplar"],
            status=data["status"],
            target_week=data["target_week"],
            suggested_props=tuple(
                PropSuggestion.from_dict(item) for item in data.get("suggested_props", ())
            ),
            fallback_keywords=tuple(data.get("fallback_keywords", ())),
        )

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "concept_family": self.concept_family,
            "metaphor": self.metaphor,
            "anchors": list(self.anchors),
            "required_anchors": list(self.required_anchors),
            "tour_paths": list(self.tour_paths),
            "max_stations": self.max_stations,
            "status": self.status,
            "target_week": self.target_week,
        }


@dataclass(frozen=True)
class ValidationIssue:
    """Machine-readable validation error returned to repair prompts and tests."""

    code: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "path": self.path, "message": self.message}


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating a candidate Scene DSL document."""

    errors: tuple[ValidationIssue, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


@dataclass(frozen=True)
class SceneRequest:
    """Incoming request payload for scene generation."""

    prompt: str
    preferred_template: str | None = None
    source_type: InputKind = "text"


@dataclass(frozen=True)
class SceneResponse:
    """Response envelope matching schema/response-envelope.schema.json."""

    scene: SceneDocument
    assets: dict[str, str]
    source: SourceKind
    trace_id: str
    template_title: str | None = None
    validation_errors: tuple[ValidationIssue, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "scene": self.scene.to_dict(),
            "assets": dict(self.assets),
            "source": self.source,
            "trace_id": self.trace_id,
        }
        if self.template_title is not None:
            payload["template_title"] = self.template_title
        if self.validation_errors:
            payload["validation_errors"] = [err.to_dict() for err in self.validation_errors]
        if self.warnings:
            payload["warnings"] = list(self.warnings)
        return payload

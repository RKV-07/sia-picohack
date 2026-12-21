"""End-to-end offline orchestrator, repair retry, fallback, and cache-key tests."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from sia_service.assets import CachedAssetResolver
from sia_service.config import Settings
from sia_service.models import SceneRequest, ValidationIssue
from sia_service.orchestrator import SceneOrchestrator
from sia_service.planner import RegistryKnowledgeBase
from sia_service.templates import TemplateRegistry
from sia_service.validator import SceneValidator
from sia_service.voice import CachedVoiceSynthesizer, cache_key


class ScriptedPlanner:
    """Test double controlling initial plan output and repair output."""

    def __init__(
        self,
        registry: TemplateRegistry,
        route_result: str | None,
        initial_output: dict[str, Any],
        repair_output: dict[str, Any],
    ) -> None:
        self.registry = registry
        self.route_result = route_result
        self.initial_output = initial_output
        self.repair_output = repair_output
        self.repair_calls = 0

    def route_template(self, prompt: str) -> str | None:
        return self.route_result

    def plan(self, request: SceneRequest, template_id: str, context: dict[str, Any]) -> dict[str, Any]:
        return copy.deepcopy(self.initial_output)

    def repair(
        self,
        request: SceneRequest,
        template_id: str,
        bad_output: dict[str, Any],
        errors: tuple[ValidationIssue, ...],
    ) -> dict[str, Any]:
        self.repair_calls += 1
        assert len(errors) >= 1
        return copy.deepcopy(self.repair_output)


def _make_orchestrator(
    registry: TemplateRegistry,
    validator: SceneValidator,
    planner: ScriptedPlanner,
    cache_dir: Path,
) -> SceneOrchestrator:
    return SceneOrchestrator(
        registry=registry,
        validator=validator,
        planner=planner,
        knowledge_base=RegistryKnowledgeBase(registry),
        assets=CachedAssetResolver(cache_dir=cache_dir),
        voice=CachedVoiceSynthesizer(cache_dir=cache_dir),
    )


def test_happy_path_stub_orchestrator(repo_root: Path, validator: SceneValidator) -> None:
    orchestrator = SceneOrchestrator.from_settings(Settings.from_env({"SIA_REPO_ROOT": str(repo_root)}))
    response = orchestrator.generate(SceneRequest(prompt="How does recursion work?"))

    assert response.source == "generated"
    assert response.scene.template == "stack_tower"
    assert response.template_title == "Stack Tower"
    assert validator.validate_envelope(response.to_dict()).ok
    assert "audio:0" in response.assets
    assert "tripo:brass_elevator" in response.assets
    assert response.assets["tripo:brass_elevator"].startswith("primitive://")


def test_single_repair_retry_succeeds(
    registry: TemplateRegistry,
    validator: SceneValidator,
    tmp_path: Path,
) -> None:
    valid_scene = registry.get_default_exemplar("halving_hall")
    broken_scene = copy.deepcopy(valid_scene)
    broken_scene["stations"][0]["label"] = "x" * 60

    planner = ScriptedPlanner(registry, "halving_hall", broken_scene, valid_scene)
    orchestrator = _make_orchestrator(registry, validator, planner, tmp_path)
    response = orchestrator.generate(SceneRequest(prompt="Explain binary search"))

    assert planner.repair_calls == 1
    assert response.source == "repaired"
    assert response.scene.template == "halving_hall"
    assert any(err.code == "label_too_long" for err in response.validation_errors)
    assert validator.validate_envelope(response.to_dict()).ok


def test_double_failure_falls_back_after_exactly_one_retry(
    registry: TemplateRegistry,
    validator: SceneValidator,
    tmp_path: Path,
) -> None:
    valid_scene = registry.get_default_exemplar("room_network")
    broken_scene = copy.deepcopy(valid_scene)
    broken_scene["tour"]["seconds"] = 99

    planner = ScriptedPlanner(registry, "room_network", broken_scene, broken_scene)
    orchestrator = _make_orchestrator(registry, validator, planner, tmp_path)
    response = orchestrator.generate(SceneRequest(prompt="Walk through BFS"))

    assert planner.repair_calls == 1
    assert response.source == "fallback"
    assert response.scene.template == "room_network"
    assert response.warnings
    assert validator.validate(response.scene.to_dict()).ok
    assert validator.validate_envelope(response.to_dict()).ok


def test_out_of_domain_prompt_falls_back_gracefully(
    registry: TemplateRegistry,
    validator: SceneValidator,
    tmp_path: Path,
) -> None:
    planner = ScriptedPlanner(registry, None, {}, {})
    orchestrator = _make_orchestrator(registry, validator, planner, tmp_path)
    response = orchestrator.generate(SceneRequest(prompt="Explain cellular mitosis"))

    assert planner.repair_calls == 0
    assert response.source == "fallback"
    assert validator.validate(response.scene.to_dict()).ok
    assert validator.validate_envelope(response.to_dict()).ok


def test_voice_cache_key_normalizes_whitespace_and_voice() -> None:
    assert cache_key("Default ", "Each   call\nadds a floor.") == cache_key(
        "default", "Each call adds a floor."
    )
    assert cache_key("voice_a", "Hello") != cache_key("voice_b", "Hello")


def test_cached_assets_and_audio_are_returned_when_present(tmp_path: Path) -> None:
    prop_file = tmp_path / "props" / "brass_elevator.glb"
    prop_file.parent.mkdir(parents=True)
    prop_file.write_bytes(b"glb")

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir(parents=True)
    key = cache_key("default", "Hello world")
    audio_file = audio_dir / f"{key}.mp3"
    audio_file.write_bytes(b"mp3")

    assets = CachedAssetResolver(cache_dir=tmp_path)
    voice = CachedVoiceSynthesizer(cache_dir=tmp_path)

    assert assets.resolve_prop("tripo:brass_elevator") == prop_file.as_uri()
    assert assets.resolve_prop("lib:number_crate") == "lib://number_crate"
    assert voice.synthesize("Hello world", "default") == audio_file.as_uri()

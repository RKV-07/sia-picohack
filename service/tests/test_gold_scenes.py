"""The gold scenes must teach correct computer science, and anchors must not overlap (issue #26)."""
import re
from collections import deque

import pytest


def _numbers(text):
    return [int(n) for n in re.findall(r"\d+", text)]


def test_binary_search_scene_visits_the_right_doors(fixtures, manifests):
    entrance, *visits, _summary = fixtures["halving_hall"]["stations"]
    *doors, target = _numbers(entrance["say"])
    door_count = sum(a.startswith("door_") for a in manifests["halving_hall"]["anchors"])
    assert doors == sorted(doors) and len(doors) == door_count
    low, high, expected = 0, len(doors) - 1, []
    while low <= high:
        middle = (low + high) // 2
        expected.append((f"door_{middle + 1}", doors[middle]))
        if doors[middle] == target:
            break
        low, high = (middle + 1, high) if doors[middle] < target else (low, middle - 1)
    assert [v["anchor"] for v in visits] == [door for door, _ in expected]
    for visit, (_, value) in zip(visits, expected):
        assert value in _numbers(visit["label"]) and value in _numbers(visit["say"])


def test_recursion_scene_has_the_right_calls_and_answers(fixtures):
    *calls, base = fixtures["stack_tower"]["stations"]
    assert [_numbers(s["label"]) for s in calls] == [[4, 3], [3, 2], [2, 1]]
    assert _numbers(base["label"]) == [1, 1]
    assert _numbers(base["say"]) == [1, 2, 6, 24]


def test_bfs_scene_visits_rooms_ring_by_ring(fixtures):
    # The graph the narration describes: A-B, A-C, B-D, B-E, C-F.
    graph = {"start_room": ["room_b", "room_c"], "room_b": ["room_d", "room_e"], "room_c": ["room_f"]}
    order, queue = [], deque(["start_room"])
    while queue:
        room = queue.popleft()
        order.append(room)
        queue.extend(graph.get(room, []))
    stations = fixtures["room_network"]["stations"]
    assert [s["anchor"] for s in stations] == order
    text = {s["anchor"]: s["say"] for s in stations}
    assert "neighbours are B and C" in text["room_b"]
    assert "B opens the door to D and E" in text["room_d"]
    assert "C leads to F" in text["room_f"]


@pytest.mark.parametrize("template", ["stack_tower", "halving_hall", "room_network"])
def test_manifest_anchors_do_not_overlap(template, manifests):
    boxes = [(name, d["position"], d["size"]) for name, d in manifests[template]["anchor_definitions"].items()]
    for i, (a, pa, sa) in enumerate(boxes):
        for b, pb, sb in boxes[i + 1:]:
            assert any(abs(pa[k] - pb[k]) >= (sa[k] + sb[k]) / 2 - 1e-9 for k in range(3)), f"{a} overlaps {b}"


@pytest.mark.parametrize("template, axis, kind", [("stack_tower", 1, None), ("halving_hall", 2, "door")])
def test_anchors_are_placed_in_order(template, axis, kind, manifests):
    anchors = sorted(manifests[template]["anchor_definitions"].values(), key=lambda d: d["order"])
    places = [d["position"][axis] for d in anchors if kind in (None, d["kind"])]
    assert places == sorted(set(places))

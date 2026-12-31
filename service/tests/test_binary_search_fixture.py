"""The Halving Hall gold scene must follow a textbook binary search over eight doors (issue #11)."""
import re


def _numbers(text):
    return [int(n) for n in re.findall(r"\d+", text)]


def test_stations_follow_the_binary_search_trace(fixtures, manifests):
    entrance, *visits, _summary = fixtures["halving_hall"]["stations"]
    *values, target = _numbers(entrance["say"])
    doors = [a for a in manifests["halving_hall"]["anchors"] if a.startswith("door_")]
    assert len(values) == len(doors) == 8
    assert values == sorted(set(values))
    assert target == 23

    low, high, trace = 0, len(values) - 1, []
    while low <= high:
        middle = (low + high) // 2
        trace.append(middle)
        if values[middle] == target:
            break
        low, high = (middle + 1, high) if values[middle] < target else (low, middle - 1)

    assert trace == [3, 5]
    assert values[trace[-1]] == target
    assert [v["anchor"] for v in visits] == [doors[i] for i in trace]
    for visit, index in zip(visits, trace):
        # Whole numbers, so that 12 does not match inside 123.
        assert values[index] in _numbers(visit["label"])
        # The door's stated content; the narration also mentions other numbers.
        assert re.findall(r"holds (\d+)", visit["say"]) == [str(values[index])]

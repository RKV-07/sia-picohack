# Launch domain & templates

Generation quality depends on scope. We launch with **one domain we can curate hard: Computer
Science & Algorithms**. CS concepts are procedural, so they map naturally to routes through space,
and their correctness can be checked, which suits a validator and judges who know the material.

## The 8 templates

| Concept family | Template | Target week | Spatial metaphor |
|---|---|---|---|
| Recursion & the call stack | `stack_tower` · Stack Tower | W2 | Each call is a floor you climb; base case is the roof; returns carry values back down. |
| Binary search | `halving_hall` · Halving Hall | W2 | A corridor of sorted doors; every comparison dims the half you no longer need. |
| Graph search (BFS / DFS) | `room_network` · Room Network | W2 | Rooms light up ring by ring (BFS) or one deep corridor at a time (DFS). |
| Merge sort | `split_merge_plaza` · Split & Merge Plaza | W6 | Blocks split onto ever-smaller platforms, then merge back in order. |
| Hash tables | `locker_wall` · Locker Wall | W6 | Keys hash to lockers; collisions hang on a chain beneath the same door. |
| Linked lists & pointers | `stepping_stones` · Stepping Stones | W6 | Nodes are stones, pointers are bridges; insertion re-routes one bridge. |
| Binary search trees | `branching_garden` · Branching Garden | W6 | Walk down paths, turning left or right at each node to find a key. |
| Big-O growth | `growth_valley` · Growth Valley | W6 | Complexity curves as terrain; the path steepens as *n* grows. |

For exact anchor lists, `required_anchors`, tour paths, exemplars, and status, see the
[Template catalog](templates.md) (generated from `templates/*/manifest.json`).

## Reliability targets (verify by Jan 26)

| Target | Meaning |
|---|---|
| **100 %** | of prompts end in a walkable scene (generated *or* fallback) |
| **≤ 6** | stations per scene, so each tour fits 30 s |
| **0** | camera or room-scan dependencies |
| **Offline** | showcase scenes ship with cached assets and audio |

!!! info "Roadmap, not scope"
    Cell biology, personal finance and astrophysics are post-competition. Each needs its own template pack.

**Previous:** [User experience](experience.md) · **Next:** [Template catalog](templates.md)

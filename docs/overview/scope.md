# Launch domain & templates

Generation quality depends on scope. We launch with **one domain we can curate hard: Computer
Science & Algorithms**. CS concepts are procedural, so they map naturally to routes through space,
and their correctness can be checked, which suits a validator and judges who know the material.

## The 8 templates

| Concept family | Template id | Template | Spatial metaphor |
|---|---|---|---|
| Recursion & the call stack | `stack_tower` | Stack Tower | Each call is a floor you climb; base case is the roof; returns carry values back down. |
| Binary search | `halving_hall` | Halving Hall | A corridor of sorted doors; every comparison eliminates about half of the remaining search range. |
| Merge sort | `split_merge_plaza` | Split & Merge Plaza | Blocks split onto ever-smaller platforms, then merge back in order. |
| Graph search (BFS / DFS) | `room_network` | Room Network | Rooms light up ring by ring (BFS) or one deep corridor at a time (DFS). |
| Hash tables | `locker_wall` | Locker Wall | Keys hash to lockers; collisions hang on a chain beneath the same door. |
| Linked lists & pointers | `stepping_stones` | Stepping Stones | Nodes are stones, pointers are bridges; insertion re-routes one bridge. |
| Binary search trees | `branching_garden` | Branching Garden | Walk down paths, turning left or right at each node to find a key. |
| Big-O growth | `growth_valley` | Growth Valley | Complexity curves as terrain; the path steepens as *n* grows. |

W2 hand-authors **Stack Tower, Halving Hall and Room Network**; the other five land in W6.

## W2 template catalog

The manifests in `schema/templates/` are the source of truth. **Bold** anchors are required.

| Template id | Anchors | Tour paths | Max stations | Gold fixture |
|---|---|---|---|---|
| `stack_tower` | `floor_1` to `floor_5`, **`roof`** | `ascend_then_descend` | 6 | `stack_tower.recursion_fact4.json` |
| `halving_hall` | **`entrance`**, `door_1` to `door_8` | `walk_halving` | 6 | `halving_hall.binary_search_23.json` (find 23 in 8 doors) |
| `room_network` | **`start_room`**, `room_b` to `room_f` | `ring_by_ring`, `depth_first` | 6 | `room_network.bfs_rooms.json` (BFS over A-B, A-C, B-D, B-E, C-F) |

The room connections are told in the narration only: the v0 manifest has no field for edges.

## Reliability targets (verify by Jan 26)

| Target | Meaning |
|---|---|
| **100 %** | of prompts end in a walkable scene (generated *or* fallback) |
| **≤ 6** | stations per scene, so each tour fits 30 s |
| **0** | camera or room-scan dependencies |
| **Offline** | showcase scenes ship with cached assets and audio |

!!! info "Roadmap, not scope"
    Cell biology, personal finance and astrophysics are post-competition. Each needs its own template pack.

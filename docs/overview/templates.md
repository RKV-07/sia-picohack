# Template catalog

Reference for all 8 CS & Algorithms launch templates. Source of truth: `templates/<id>/manifest.json`
and `templates/<id>/exemplars/*.json`. See [Launch domain & templates](scope.md) for why these
eight were chosen.

**Bold** anchors are listed in `required_anchors` and must appear in every valid scene using that
template. Every template allows at most `6` stations in DSL v0.

| Template ID | Title | Anchors (**required**) | Tour path(s) | Default exemplar | Week | Status |
|---|---|---|---|---|---|---|
| `stack_tower` | Stack Tower | `floor_1`, `floor_2`, `floor_3`, `floor_4`, `floor_5`, **`roof`** | `ascend_then_descend` | `factorial_4.json` | W2 | `scaffold` |
| `halving_hall` | Halving Hall | **`entry`**, `mid_1`, `mid_2`, `mid_3`, `mid_4`, **`target_door`** | `corridor_narrow_in` | `binary_search_23.json` | W2 | `scaffold` |
| `room_network` | Room Network | **`start_room`**, `ring_1_a`, `ring_1_b`, `ring_2_a`, `ring_2_b`, **`goal_room`** | `bfs_rings`, `dfs_corridor` | `bfs_shortest_path.json` | W2 | `scaffold` |
| `split_merge_plaza` | Split & Merge Plaza | **`full_array`**, `split_left`, `split_right`, `base_singles`, `merge_pairs`, **`sorted_plaza`** | `split_down_merge_up` | `merge_sort_4.json` | W6 | `scaffold` |
| `locker_wall` | Locker Wall | **`hash_desk`**, `locker_a`, `locker_b`, `chain_1`, `chain_2`, `lookup_slot` | `hash_and_chain` | `hash_collision_chain.json` | W6 | `scaffold` |
| `stepping_stones` | Stepping Stones | **`head_stone`**, `node_1`, `node_2`, `new_stone`, `node_3`, **`tail_null`** | `head_to_tail_walk` | `linked_list_insert.json` | W6 | `scaffold` |
| `branching_garden` | Branching Garden | **`root_gate`**, `left_branch`, `right_branch`, `left_leaf`, `right_leaf`, `found_bench` | `root_to_leaf_search` | `bst_search_17.json` | W6 | `scaffold` |
| `growth_valley` | Growth Valley | **`trailhead_o1`**, `ridge_ologn`, `plain_on`, `hill_onlogn`, `cliff_on2`, **`overlook`** | `valley_ascent` | `big_o_comparison.json` | W6 | `scaffold` |

## Lifecycle states

- `scaffold` — Manifest and exemplar pass schema and validator tests; client 3D geometry is not built yet.
- `authored` — Hand-authored PICO scene geometry and camera path run in the emulator with matching anchor IDs.
- `polished` — Visual pass, cached props, pre-rendered narration, and soak test are complete.

!!! tip "Props are decoration, never meaning"
    Every exemplar above stays understandable if every `tripo:` or `lib:` prop renders as a
    placeholder primitive.

Changing anchors, `required_anchors`, or `tour_paths` is a
[cross-cutting contract change](../team/index.md#cross-cutting-contracts).

**Previous:** [Launch domain & templates](scope.md) · **Next:** [Hard constraints](constraints.md) · **Contract:** [Scene DSL](../architecture/scene-dsl.md)

# `<Component / Stage Name>`

One- or two-sentence summary of what this stage owns, which pipeline step(s) it covers, and where
it runs (`service/` or `client/`).

- **Pipeline stage:** `<e.g. Stage 3>`
- **Owner area:** `` `area:<name>` ``
- **Contract(s):** `` `schema/<file>.schema.json` `` · [Scene DSL](../architecture/scene-dsl.md)

## Responsibilities

- Bullet list of what this component **does**.
- Explicitly call out one or two things it does **not** do.

## Flow

```mermaid
flowchart LR
  IN[Input] --> STEP[This component] --> OUT[Output]
```

## Interfaces & contracts

| Input / Output | Format | Notes |
|---|---|---|
| Input | `<type / schema>` | `<constraints>` |
| Output | `<type / schema>` | `<guarantees>` |

## Failure modes & fallbacks

| Failure | Behavior | User impact |
|---|---|---|
| `<condition>` | `<retry / fallback / warning>` | `<what the learner sees>` |

## Testing & verification

- Unit / contract tests: `<path or command>`
- Manual / emulator check: `<steps>`

## Open questions

- [ ] `<question — link the tracking issue #NN>`

## Related pages

- Previous: `[<upstream page>](../architecture/index.md)`
- Next: `[<downstream page>](../architecture/index.md)`

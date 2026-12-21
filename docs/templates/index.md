# Doc templates

Reusable Markdown blueprints so humans and AI agents produce consistent, scannable documentation
that fits the site's reading flow.

## Which template to use

| Document type | Template | Typical location |
|---|---|---|
| Subsystem or pipeline stage | [Architecture page](architecture-page.md) | `docs/architecture/` |
| Individual CS & Algorithms scene template | [Scene template doc](scene-template-doc.md) | `docs/architecture/` (or a dedicated nav group) |
| Time-boxed `type:spike` findings | [Spike note](spike-note.md) | `docs/project/` |
| Setup or contributor how-to | [Feature guide](feature-guide.md) | `docs/team/` or `docs/project/` |
| Architecture or contract decision (ADR) | [ADR template](../decisions/template.md) | `docs/decisions/NNNN-short-title.md` |

## How to use a template

1. Copy the blueprint to its target folder under `docs/`.
2. Replace every `TODO` / placeholder section and delete instructions you do not need.
3. Add the new page to `nav:` in `mkdocs.yml` (repo root).
4. Link **from** its parent index page and **to** related pages using relative links inside `docs/`.
5. Run `pytest -v service/tests` and `mkdocs build --strict` before opening the PR.

See [Writing docs](../team/writing-docs.md) for MkDocs Material syntax snippets, and `AGENTS.md`
(at the repo root) for the full documentation outline and link-hygiene rules.

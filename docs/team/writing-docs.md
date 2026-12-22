# Writing docs

This site is built with [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) from the
`docs/` folder. **Every push to `main` redeploys it** via `.github/workflows/docs.yml`; every PR
builds it with `--strict`, so broken links fail CI.

## Preview locally

```bash
pip install -r requirements-docs.txt
mkdocs serve        # http://127.0.0.1:8000, reloads on save
mkdocs build --strict   # same check CI runs
```

## Adding a page

1. Create `docs/<section>/<page>.md`.
2. Add it to `nav:` in `mkdocs.yml` (otherwise `--strict` will warn and fail).
3. Link with relative paths: `[Scene DSL](../architecture/scene-dsl.md)`.

## Useful syntax

=== "Admonition"

    ```markdown
    !!! warning "Title"
        Indented body.
    ```

=== "Mermaid diagram"

    ````markdown
    ```mermaid
    flowchart LR
      A --> B
    ```
    ````

=== "Tabs"

    ```markdown
    === "Python"
        code here
    === "Kotlin"
        code here
    ```

## Rules of thumb

- Document **contracts and decisions**, not things the code already says.
- A PR that changes the DSL, an endpoint, or a template manifest updates the docs in the same PR.
- Mark unfinished design as **Open questions** with checkboxes, and open an issue for each.

"""Offline checks for mkdocs.yml nav coverage, orphan docs, and local Markdown links."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

# Strip fenced code blocks and inline code spans before scanning Markdown links.
FENCED_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


class _IgnorePythonTagLoader(yaml.SafeLoader):
    """SafeLoader subclass that ignores MkDocs' !!python/name tags in mkdocs.yml."""


_IgnorePythonTagLoader.add_multi_constructor(
    "tag:yaml.org,2002:python/",
    lambda loader, suffix, node: None,
)


def _extract_nav_pages(node: Any) -> list[str]:
    pages: list[str] = []
    if isinstance(node, str):
        pages.append(node)
    elif isinstance(node, list):
        for item in node:
            pages.extend(_extract_nav_pages(item))
    elif isinstance(node, dict):
        for value in node.values():
            pages.extend(_extract_nav_pages(value))
    return pages


def test_mkdocs_nav_matches_all_docs_pages(repo_root: Path) -> None:
    config = yaml.load((repo_root / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_IgnorePythonTagLoader)
    nav_pages = set(_extract_nav_pages(config["nav"]))
    docs_dir = repo_root / "docs"
    disk_pages = {p.relative_to(docs_dir).as_posix() for p in docs_dir.rglob("*.md")}

    missing_on_disk = sorted(nav_pages - disk_pages)
    orphans_not_in_nav = sorted(disk_pages - nav_pages)

    assert missing_on_disk == [], f"Nav references missing files: {missing_on_disk}"
    assert orphans_not_in_nav == [], f"Docs files missing from mkdocs.yml nav: {orphans_not_in_nav}"


def test_no_broken_relative_links_in_docs_and_root_guides(repo_root: Path) -> None:
    docs_dir = repo_root / "docs"
    markdown_files = list(docs_dir.rglob("*.md")) + [
        repo_root / "README.md",
        repo_root / "AGENTS.md",
        repo_root / "CLAUDE.md",
        repo_root / "schema" / "README.md",
        repo_root / "templates" / "README.md",
        repo_root / "service" / "README.md",
        repo_root / "client" / "README.md",
    ]
    broken: list[str] = []
    escaped_docs: list[str] = []

    for md_file in markdown_files:
        text = FENCED_BLOCK_RE.sub("", md_file.read_text(encoding="utf-8"))
        text = INLINE_CODE_RE.sub("", text)
        for raw_target in MD_LINK_RE.findall(text):
            target = raw_target.strip()
            if (
                not target
                or target.startswith("#")
                or target.startswith(("http://", "https://", "mailto:"))
            ):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (md_file.parent / path_part).resolve()
            if not resolved.exists():
                broken.append(f"{md_file.relative_to(repo_root)} -> {target}")
            elif md_file.is_relative_to(docs_dir) and not resolved.is_relative_to(docs_dir):
                escaped_docs.append(f"{md_file.relative_to(repo_root)} -> {target}")

    assert broken == [], f"Broken local markdown links: {broken}"
    assert escaped_docs == [], f"Docs links escape docs/ (breaks mkdocs --strict): {escaped_docs}"


def test_template_catalog_lists_every_template_id(repo_root: Path, registry: Any) -> None:
    catalog_text = (repo_root / "docs" / "overview" / "templates.md").read_text(encoding="utf-8")
    missing = [m.id for m in registry.list_manifests() if f"`{m.id}`" not in catalog_text]
    assert missing == [], f"docs/overview/templates.md is missing template IDs: {missing}"

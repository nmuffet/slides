#!/usr/bin/env python3
"""Generate the root index.html from nested slide index.html files."""

from __future__ import annotations

import html
import pathlib
import re
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT_FILE = ROOT / "index.html"
IGNORED_TOP_DIRS = {".git", ".github", "scripts", "node_modules"}
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def format_slug(slug: str, *, allow_acronym: bool = False) -> str:
    if allow_acronym and re.fullmatch(r"[a-z0-9]{1,4}", slug):
        return slug.upper()
    parts = [p for p in re.split(r"[-_]+", slug.strip()) if p]
    return " ".join(p.capitalize() for p in parts) if parts else slug


def extract_label(index_path: pathlib.Path) -> str:
    try:
        content = index_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        content = ""

    match = TITLE_RE.search(content)
    if match:
        raw_title = " ".join(match.group(1).split())
        if raw_title and raw_title.lower() not in {"document", "index"}:
            if " " in raw_title or any(c.isupper() for c in raw_title):
                return raw_title
            return format_slug(raw_title)

    folder_name = index_path.parent.name
    if folder_name.endswith("_web") and len(folder_name) > 4:
        folder_name = folder_name[:-4]
    return format_slug(folder_name)


def collect_groups() -> list[tuple[str, list[tuple[str, str]]]]:
    groups: dict[str, list[tuple[str, str]]] = {}

    for index_path in sorted(ROOT.rglob("index.html")):
        if index_path == OUTPUT_FILE:
            continue
        rel = index_path.relative_to(ROOT)
        if len(rel.parts) < 2:
            continue
        top_dir = rel.parts[0]
        if top_dir in IGNORED_TOP_DIRS or top_dir.startswith("."):
            continue

        label = extract_label(index_path)
        href = "./" + "/".join(quote(part) for part in rel.parts)
        groups.setdefault(top_dir, []).append((label, href))

    result: list[tuple[str, list[tuple[str, str]]]] = []
    for top_dir in sorted(groups, key=str.casefold):
        items = sorted(groups[top_dir], key=lambda item: (item[0].casefold(), item[1]))
        result.append((format_slug(top_dir, allow_acronym=True), items))
    return result


def render_html(groups: list[tuple[str, list[tuple[str, str]]]]) -> str:
    if groups:
        sections = []
        for idx, (group_name, items) in enumerate(groups):
            open_attr = " open" if idx == 0 else ""
            links = "\n".join(
                f'          <li><a href="{html.escape(href, quote=True)}">{html.escape(label)}</a></li>'
                for label, href in items
            )
            sections.append(
                f"""      <details class="accordion"{open_attr}>
        <summary class="accordion-trigger">
          <span>{html.escape(group_name)}</span>
          <svg class="chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="M6 8l4 4 4-4" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </summary>
        <ul class="slide-list">
{links}
        </ul>
      </details>"""
            )
        content_html = "\n".join(sections)
    else:
        content_html = '      <p class="empty">No presentations found.</p>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Slides</title>
  <style>
    *, *::before, *::after {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      padding: 3rem 1.5rem;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      font-size: 16px;
      line-height: 1.5;
      color: #0f172a;
      background-color: #f8fafc;
      -webkit-font-smoothing: antialiased;
    }}

    main {{
      max-width: 720px;
      margin: 0 auto;
    }}

    h1 {{
      margin: 0 0 1.75rem;
      font-size: 1.75rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      color: #0f172a;
    }}

    .accordions {{
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}

    .accordion {{
      background-color: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      overflow: hidden;
    }}

    .accordion-trigger {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      padding: 1.125rem 1.375rem;
      font-size: 1.0625rem;
      font-weight: 600;
      color: #0f172a;
      cursor: pointer;
      list-style: none;
      user-select: none;
      transition: background-color 0.15s ease;
    }}

    .accordion-trigger::-webkit-details-marker {{
      display: none;
    }}

    .accordion-trigger:hover {{
      background-color: #f1f5f9;
    }}

    .accordion-trigger:focus-visible {{
      outline: 2px solid #2563eb;
      outline-offset: -2px;
    }}

    .chevron {{
      width: 1.25rem;
      height: 1.25rem;
      color: #64748b;
      flex-shrink: 0;
      transition: transform 0.2s ease;
    }}

    .accordion[open] .chevron {{
      transform: rotate(180deg);
    }}

    .slide-list {{
      margin: 0;
      padding: 0.375rem 0;
      list-style: none;
      border-top: 1px solid #e2e8f0;
    }}

    .slide-list a {{
      display: block;
      padding: 0.875rem 1.375rem;
      font-size: 1.0625rem;
      font-weight: 450;
      color: #1e293b;
      text-decoration: none;
      transition: background-color 0.15s ease, color 0.15s ease;
    }}

    .slide-list a:hover {{
      background-color: #f1f5f9;
      color: #1d4ed8;
    }}

    .slide-list a:focus-visible {{
      outline: 2px solid #2563eb;
      outline-offset: -2px;
      background-color: #f1f5f9;
      color: #1d4ed8;
    }}

    .empty {{
      color: #64748b;
      margin: 0;
    }}
  </style>
</head>
<body>
  <main>
    <h1>Slides</h1>
    <div class="accordions">
{content_html}
    </div>
  </main>
</body>
</html>
"""


def main() -> None:
    groups = collect_groups()
    OUTPUT_FILE.write_text(render_html(groups), encoding="utf-8")
    total = sum(len(items) for _, items in groups)
    print(f"Generated {OUTPUT_FILE.name} with {len(groups)} group(s) and {total} slide(s).")


if __name__ == "__main__":
    main()

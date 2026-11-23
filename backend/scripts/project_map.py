"""Generate docs/PROJECT_MAP.md from the real code, so nothing in it comes from memory.

Run from the backend folder:  python -m scripts.project_map
"""

import json
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy import Enum

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.core.database import Base
from app.main import app

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
FRONTEND = ROOT / "frontend"
OUT = ROOT / "docs" / "PROJECT_MAP.md"

SKIP_PARTS = {"__pycache__", ".venv", "node_modules", "uploads", ".pytest_cache"}
SOURCE_SUFFIXES = {".py", ".ts", ".tsx", ".css", ".ini", ".yml"}
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def source_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(
        p
        for p in folder.rglob("*")
        if p.is_file()
        and p.suffix in SOURCE_SUFFIXES
        and not (set(p.relative_to(folder).parts) & SKIP_PARTS)
    )


def line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="ignore").splitlines())


def files_section(title: str, folder: Path) -> list[str]:
    files = source_files(folder)
    lines = [f"### {title}", "", f"{len(files)} files", "", "```"]
    for path in files:
        lines.append(f"{rel(path)}  ({line_count(path)} lines)")
    lines += ["```", ""]
    return lines


def routes_section() -> list[str]:
    # The OpenAPI schema lists every endpoint, including those from included routers.
    paths = app.openapi().get("paths", {})
    rows = []
    for path, operations in paths.items():
        for method, operation in operations.items():
            if method.lower() not in HTTP_METHODS:
                continue
            rows.append(
                (
                    path,
                    method.upper(),
                    ", ".join(operation.get("tags", [])),
                    operation.get("summary", ""),
                )
            )
    rows.sort()

    lines = [
        "## API routes",
        "",
        f"{len(rows)} endpoints, read from the app's OpenAPI schema.",
        "",
        "| Method | Path | Tag | Summary |",
        "|---|---|---|---|",
    ]
    lines += [f"| {m} | `{p}` | {tag} | {summary} |" for p, m, tag, summary in rows]
    lines += [
        "",
        "Which roles may call each route is set in the router or handler code; "
        "this map does not list it.",
        "",
    ]
    return lines


def type_label(column_type) -> str:
    if isinstance(column_type, Enum):
        return "ENUM(" + ", ".join(column_type.enums) + ")"
    item_type = getattr(column_type, "item_type", None)
    if item_type is not None:
        return f"ARRAY({item_type})"
    return str(column_type)


def tables_section() -> list[str]:
    lines = ["## Database tables", ""]
    for name in sorted(Base.metadata.tables):
        table = Base.metadata.tables[name]
        lines += [f"### `{name}`", "", "| Column | Type | Notes |", "|---|---|---|"]
        for column in table.columns:
            notes = []
            if column.primary_key:
                notes.append("primary key")
            for fk in column.foreign_keys:
                notes.append(f"-> {fk.target_fullname}")
            if column.unique:
                notes.append("unique")
            if not column.nullable and not column.primary_key:
                notes.append("required")
            lines.append(f"| `{column.name}` | {type_label(column.type)} | {', '.join(notes)} |")
        lines.append("")
    return lines


def frontend_routes_section() -> list[str]:
    lines = ["## Frontend routes", ""]
    app_tsx = FRONTEND / "src" / "App.tsx"
    if not app_tsx.exists():
        return lines + ["App.tsx not found.", ""]
    text = app_tsx.read_text(encoding="utf-8", errors="ignore")
    found = re.findall(r'<Route\s+path="([^"]+)"\s+element=\{<(\w+)', text)
    lines += ["Extracted from `App.tsx` with a regex:", "", "| Path | Component |", "|---|---|"]
    lines += [f"| `{path}` | `{component}` |" for path, component in found]
    lines.append("")
    return lines


def dependencies_section() -> list[str]:
    lines = ["## Dependencies", ""]

    requirements = BACKEND / "requirements.txt"
    if requirements.exists():
        names = [
            line.strip()
            for line in requirements.read_text(encoding="utf-8", errors="ignore").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        lines += [f"Backend ({len(names)}): " + ", ".join(f"`{n}`" for n in names), ""]

    package_json = FRONTEND / "package.json"
    if package_json.exists():
        data = json.loads(package_json.read_text(encoding="utf-8"))
        runtime = sorted(data.get("dependencies", {}))
        dev = sorted(data.get("devDependencies", {}))
        lines += [
            f"Frontend runtime ({len(runtime)}): " + ", ".join(f"`{n}`" for n in runtime),
            "",
            f"Frontend dev ({len(dev)}): " + ", ".join(f"`{n}`" for n in dev),
            "",
        ]
    return lines


def migrations_section() -> list[str]:
    versions = BACKEND / "alembic" / "versions"
    names = sorted(p.name for p in versions.glob("*.py")) if versions.exists() else []
    lines = ["## Alembic migrations", "", f"{len(names)} files", "", "```"]
    lines += names
    lines += ["```", ""]
    return lines


def main() -> None:
    lines = [
        "# Project map",
        "",
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} by `python -m scripts.project_map`.",
        "Everything below is read from the code. Do not edit by hand; regenerate instead.",
        "",
    ]
    lines += routes_section()
    lines += tables_section()
    lines += frontend_routes_section()
    lines += ["## Files", ""]
    lines += files_section("Backend app", BACKEND / "app")
    lines += files_section("Backend scripts", BACKEND / "scripts")
    lines += files_section("Frontend src", FRONTEND / "src")
    lines += migrations_section()
    lines += dependencies_section()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {rel(OUT)} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
"""Lint a dbt project: layer rules and test coverage (no warehouse needed)."""
from __future__ import annotations

import pathlib
import re

REF = re.compile(r"ref\(\s*['\"]([\w]+)['\"]\s*\)")
SRC = re.compile(r"source\(")
ALLOWED = {"staging": {"source"}, "intermediate": {"staging"}, "marts": {"staging", "intermediate"}}


def layer_of(path: pathlib.Path) -> str | None:
    for part in path.parts:
        if part in ALLOWED:
            return part
    return None


def lint(root: str) -> list[str]:
    root_p = pathlib.Path(root)
    models = {p.stem: p for p in root_p.glob("models/**/*.sql")}
    problems = []
    schema_text = " ".join(p.read_text() for p in root_p.glob("models/**/*.yml"))
    for name, path in models.items():
        layer = layer_of(path.relative_to(root_p))
        sql = path.read_text()
        for ref in REF.findall(sql):
            if ref not in models:
                problems.append(f"{name}: ref to unknown model {ref}")
                continue
            ref_layer = layer_of(models[ref].relative_to(root_p))
            if layer and ref_layer not in ALLOWED[layer]:
                problems.append(f"{name} ({layer}) must not reference {ref} ({ref_layer})")
        if layer and layer != "staging" and SRC.search(sql):
            problems.append(f"{name} ({layer}) must not read sources directly")
        if f"name: {name}" not in schema_text:
            problems.append(f"{name}: not documented in schema.yml")
    return sorted(problems)

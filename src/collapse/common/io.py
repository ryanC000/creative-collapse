"""File helpers shared by every task: JSONL, JSON score files, YAML configs."""

from __future__ import annotations

import json
import os
import warnings
from pathlib import Path
from typing import Any, Iterable

import yaml

PathLike = str | os.PathLike


def read_jsonl(path: PathLike) -> list[dict]:
    """Read one JSON object per line. Blank lines are skipped.

    A malformed *last* line (a crash mid-append) is skipped with a warning, so a
    resumable run can pick up where it stopped. A malformed line anywhere else raises.
    """
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    records: list[dict] = []
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            if all(not rest.strip() for rest in lines[i + 1 :]):
                warnings.warn(f"{path}: skipping partial last line {i + 1}")
                break
            raise
    return records


def write_jsonl(path: PathLike, records: Iterable[dict]) -> None:
    """Overwrite `path` with one JSON object per line (atomic: temp file + rename)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def append_jsonl(path: PathLike, record: dict) -> None:
    """Append one record and flush it to disk immediately (append-safe for long runs)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def read_json(path: PathLike) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: PathLike, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def update_json(path: PathLike, sections: dict[str, Any]) -> dict[str, Any]:
    """Merge top-level `sections` into the JSON object at `path` (created if missing).

    Tasks 3 and 4 both write to data/scores/{model}.metrics.json; use this so neither
    overwrites the other's sections.
    """
    path = Path(path)
    current = read_json(path) if path.exists() else {}
    current.update(sections)
    write_json(path, current)
    return current


def load_yaml(path: PathLike) -> Any:
    with Path(path).open(encoding="utf-8") as f:
        return yaml.safe_load(f)

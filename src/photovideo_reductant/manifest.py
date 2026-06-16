from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class PhotoDecision:
    photo_index: int
    output_file: str
    timestamp_seconds: float | None
    source_frame: int | None
    source_pts: str | None
    detector: str
    confidence: float
    scene_score: float | None
    similarity_group: int
    sharpness_score: float | None
    notes: str


FIELDNAMES = [
    "photo_index",
    "output_file",
    "timestamp_seconds",
    "source_frame",
    "source_pts",
    "detector",
    "confidence",
    "scene_score",
    "similarity_group",
    "sharpness_score",
    "notes",
]


def write_manifest_csv(path: Path, decisions: Iterable[PhotoDecision]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        for decision in decisions:
            writer.writerow(asdict(decision))


def write_manifest_json(path: Path, decisions: Iterable[PhotoDecision]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(decision) for decision in decisions]
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

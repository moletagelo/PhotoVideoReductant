import csv
import json

from photovideo_reductant.manifest import PhotoDecision, write_manifest_csv, write_manifest_json
from photovideo_reductant.report import write_report


def test_manifest_writers_create_csv_and_json(tmp_path):
    decisions = [
        PhotoDecision(
            photo_index=1,
            output_file="frames/photo_000001.jpg",
            timestamp_seconds=0.0,
            source_frame=0,
            source_pts="0",
            detector="scene_change",
            confidence=1.0,
            scene_score=0.0,
            similarity_group=1,
            sharpness_score=0.0,
            notes="first frame",
        )
    ]

    csv_path = tmp_path / "manifest.csv"
    json_path = tmp_path / "manifest.json"

    write_manifest_csv(csv_path, decisions)
    write_manifest_json(json_path, decisions)

    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["output_file"] == "frames/photo_000001.jpg"

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload[0]["detector"] == "scene_change"


def test_report_mentions_gpu_and_counts(tmp_path):
    report_path = tmp_path / "report.md"

    write_report(
        report_path,
        video_path="input.mp4",
        profile_name="slideshow",
        gpu_mode="cuda",
        exported_count=4515,
        warnings=["low confidence segment"],
    )

    text = report_path.read_text(encoding="utf-8")
    assert "slideshow" in text
    assert "cuda" in text
    assert "4515" in text
    assert "low confidence segment" in text

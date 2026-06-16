# PhotoVideo Reductant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Python CLI that restores distinct source photos from photo-stitch videos with FFmpeg and NVIDIA CUDA acceleration.

**Architecture:** The first implementation uses a modular Python package around FFmpeg. Pure Python modules own profile configuration, command construction, manifests, reports, and candidate reduction; FFmpeg owns probing, decoding, scene detection, and image export. The first GPU path uses `-hwaccel cuda`, with a clean fallback policy for `--gpu auto`.

**Tech Stack:** Python 3, pytest, FFmpeg/ffprobe, NVIDIA CUDA/NVDEC through FFmpeg.

---

## File Map

- `pyproject.toml`: package metadata, console script, pytest configuration.
- `README.md`: usage, GPU requirements, examples, output layout.
- `src/photovideo_reductant/__init__.py`: package version.
- `src/photovideo_reductant/__main__.py`: `python -m photovideo_reductant` entrypoint.
- `src/photovideo_reductant/cli.py`: argparse CLI for `analyze` and `extract`.
- `src/photovideo_reductant/config.py`: profiles, GPU modes, export options.
- `src/photovideo_reductant/ffmpeg.py`: subprocess wrapper and command builders.
- `src/photovideo_reductant/probe.py`: video metadata and CUDA availability detection.
- `src/photovideo_reductant/pipeline.py`: analyze/extract orchestration.
- `src/photovideo_reductant/manifest.py`: manifest row model plus CSV/JSON writing.
- `src/photovideo_reductant/report.py`: Markdown report writing.
- `tests/test_config.py`: profile and option behavior tests.
- `tests/test_ffmpeg_commands.py`: command construction tests.
- `tests/test_manifest_report.py`: manifest and report serialization tests.
- `tests/test_pipeline.py`: pipeline behavior with fake FFmpeg runner.

## Task 1: Project Skeleton And Profile Configuration

**Files:**
- Create: `pyproject.toml`
- Create: `src/photovideo_reductant/__init__.py`
- Create: `src/photovideo_reductant/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for profiles and options**

```python
from photovideo_reductant.config import ExportOptions, get_profile


def test_slideshow_profile_defaults_to_noah_friendly_threshold():
    profile = get_profile("slideshow")

    assert profile.name == "slideshow"
    assert profile.scene_threshold == 0.02
    assert profile.min_gap_frames == 1
    assert profile.dedupe_window_frames == 3


def test_auto_profile_is_conservative_for_general_use():
    profile = get_profile("auto")

    assert profile.scene_threshold == 0.02
    assert profile.extra_candidates is True


def test_export_options_reject_unsupported_format():
    try:
        ExportOptions(image_format="webp")
    except ValueError as exc:
        assert "image_format" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `rtk pytest tests/test_config.py -v`

Expected: fails because `photovideo_reductant` does not exist.

- [ ] **Step 3: Implement minimal package metadata and config**

Create `pyproject.toml` with setuptools packaging and pytest config. Implement `Profile`, `ExportOptions`, and `get_profile` in `config.py`.

- [ ] **Step 4: Run tests and verify they pass**

Run: `rtk pytest tests/test_config.py -v`

Expected: 3 passed.

## Task 2: FFmpeg Command Construction

**Files:**
- Create: `src/photovideo_reductant/ffmpeg.py`
- Test: `tests/test_ffmpeg_commands.py`

- [ ] **Step 1: Write failing tests for command builders**

```python
from pathlib import Path

from photovideo_reductant.config import ExportOptions, get_profile
from photovideo_reductant.ffmpeg import build_extract_command, build_scene_scan_command


def test_scene_scan_command_uses_cuda_when_requested():
    command = build_scene_scan_command(Path("input.mp4"), get_profile("slideshow"), gpu="cuda")

    assert command[:4] == ["ffmpeg", "-hide_banner", "-hwaccel", "cuda"]
    assert "showinfo" in command
    assert "gt(scene,0.02)" in command


def test_extract_command_writes_numbered_jpgs_with_quality():
    command = build_extract_command(
        Path("input.mp4"),
        Path("out/frames/photo_%06d.jpg"),
        get_profile("slideshow"),
        ExportOptions(image_format="jpg", quality=95),
        gpu="cuda",
    )

    assert "-vsync" in command
    assert "vfr" in command
    assert "-q:v" in command
    assert "2" in command
    assert str(Path("out/frames/photo_%06d.jpg")) in command
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `rtk pytest tests/test_ffmpeg_commands.py -v`

Expected: fails because command builders are missing.

- [ ] **Step 3: Implement command builders**

Implement command construction as pure functions. Use FFmpeg `select='eq(n,0)+gt(scene,threshold)'` so the first frame is always included. Use `-hwaccel cuda` only when GPU mode is `cuda`.

- [ ] **Step 4: Run tests and verify they pass**

Run: `rtk pytest tests/test_ffmpeg_commands.py -v`

Expected: 2 passed.

## Task 3: Manifest And Report Serialization

**Files:**
- Create: `src/photovideo_reductant/manifest.py`
- Create: `src/photovideo_reductant/report.py`
- Test: `tests/test_manifest_report.py`

- [ ] **Step 1: Write failing tests for manifest/report output**

```python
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
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `rtk pytest tests/test_manifest_report.py -v`

Expected: fails because manifest/report modules are missing.

- [ ] **Step 3: Implement manifest and report writers**

Use dataclasses and standard-library CSV/JSON/Markdown generation.

- [ ] **Step 4: Run tests and verify they pass**

Run: `rtk pytest tests/test_manifest_report.py -v`

Expected: 2 passed.

## Task 4: Probe And Pipeline Orchestration

**Files:**
- Create: `src/photovideo_reductant/probe.py`
- Create: `src/photovideo_reductant/pipeline.py`
- Test: `tests/test_pipeline.py`

- [ ] **Step 1: Write failing tests with a fake FFmpeg runner**

```python
import json
from pathlib import Path

from photovideo_reductant.pipeline import analyze_video, extract_photos


class FakeRunner:
    def __init__(self):
        self.commands = []

    def run(self, command):
        self.commands.append(command)
        if command[0] == "ffprobe":
            return json.dumps({
                "streams": [
                    {
                        "index": 0,
                        "codec_name": "h264",
                        "codec_type": "video",
                        "width": 1280,
                        "height": 720,
                        "r_frame_rate": "24000/1001",
                        "avg_frame_rate": "24000/1001",
                        "duration": "10.0",
                        "nb_frames": "240",
                    }
                ],
                "format": {"duration": "10.0", "size": "1000", "bit_rate": "800"},
            })
        if command[:2] == ["ffmpeg", "-hide_banner"] and "-hwaccels" in command:
            return "Hardware acceleration methods:\\ncuda\\n"
        return ""


def test_analyze_video_writes_profile_json(tmp_path):
    runner = FakeRunner()
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"video")

    result = analyze_video(input_path, tmp_path / "out", profile_name="auto", gpu="auto", runner=runner)

    assert result.video_profile["video"]["codec_name"] == "h264"
    assert (tmp_path / "out" / "video_profile.json").exists()
    assert result.gpu_mode == "cuda"


def test_extract_photos_invokes_ffmpeg_and_writes_manifests(tmp_path):
    runner = FakeRunner()
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"video")

    result = extract_photos(input_path, tmp_path / "out", profile_name="slideshow", gpu="cuda", runner=runner)

    assert any(command[0] == "ffmpeg" and "-hwaccel" in command for command in runner.commands)
    assert (tmp_path / "out" / "frames").exists()
    assert (tmp_path / "out" / "manifest.csv").exists()
    assert (tmp_path / "out" / "manifest.json").exists()
    assert (tmp_path / "out" / "report.md").exists()
    assert result.exported_count == 0
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `rtk pytest tests/test_pipeline.py -v`

Expected: fails because pipeline modules are missing.

- [ ] **Step 3: Implement probe and pipeline**

Implement `CommandRunner`, `probe_video`, `detect_gpu_mode`, `analyze_video`, and `extract_photos`. The pipeline should call FFmpeg for extraction, then scan the frames directory to write manifest rows for exported files.

- [ ] **Step 4: Run tests and verify they pass**

Run: `rtk pytest tests/test_pipeline.py -v`

Expected: 2 passed.

## Task 5: CLI And Documentation

**Files:**
- Create: `src/photovideo_reductant/cli.py`
- Create: `src/photovideo_reductant/__main__.py`
- Create: `README.md`
- Test: extend `tests/test_pipeline.py` or add CLI smoke checks if needed.

- [ ] **Step 1: Write failing CLI smoke test**

```python
import subprocess
import sys


def test_cli_help_runs():
    result = subprocess.run(
        [sys.executable, "-m", "photovideo_reductant", "--help"],
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert "analyze" in result.stdout
    assert "extract" in result.stdout
```

- [ ] **Step 2: Run the CLI test and verify it fails**

Run: `rtk pytest tests/test_cli.py -v`

Expected: fails because CLI entrypoint is missing.

- [ ] **Step 3: Implement CLI and README**

Implement argparse commands:

- `analyze input --output output-dir --profile auto --gpu auto`
- `extract input --output output-dir --profile auto --gpu auto --format jpg --quality 95 --dry-run`

Document GPU requirements and sample commands in `README.md`.

- [ ] **Step 4: Run all tests**

Run: `rtk pytest -q`

Expected: all tests pass.

## Task 6: Local Noah Sample Verification

**Files:**
- No new files required beyond generated `output/`.

- [ ] **Step 1: Run analysis with CUDA auto detection**

Run:

```powershell
rtk python -m photovideo_reductant analyze "Noah takes a photo of himself every day for 12.5 years-1280x720-mp4a.mp4" --output output/noah --profile slideshow --gpu auto
```

Expected: `output/noah/video_profile.json` exists and report shows CUDA if available.

- [ ] **Step 2: Run dry-run extraction**

Run:

```powershell
rtk python -m photovideo_reductant extract "Noah takes a photo of himself every day for 12.5 years-1280x720-mp4a.mp4" --output output/noah-dry --profile slideshow --gpu cuda --dry-run
```

Expected: no frame export, but profile/report files are written.

- [ ] **Step 3: Run real extraction smoke test**

Run:

```powershell
rtk python -m photovideo_reductant extract "Noah takes a photo of himself every day for 12.5 years-1280x720-mp4a.mp4" --output output/noah --profile slideshow --gpu cuda --format jpg --quality 95
```

Expected: `output/noah/frames` contains extracted JPG files, and manifests/report exist.

## Self-Review

- Spec coverage: The plan covers CLI, FFmpeg/CUDA probing, profile configuration, extraction, manifests, report, and Noah sample verification.
- Scope: The first implementation delivers the modular FFmpeg-first tool. Advanced PyNvVideoCodec/VPF backends remain future work behind the GPU boundary described in the design.
- Placeholder scan: No `TBD`, `TODO`, or unspecified implementation steps remain.
- Type consistency: Public names are consistent across tests and implementation tasks.

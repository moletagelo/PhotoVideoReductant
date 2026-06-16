from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .config import ExportOptions, get_profile
from .ffmpeg import CommandRunner, build_extract_command, build_scene_scan_command
from .manifest import PhotoDecision, write_manifest_csv, write_manifest_json
from .probe import probe_video, resolve_gpu_mode
from .report import write_report


@dataclass(frozen=True)
class PipelineResult:
    output_dir: Path
    video_profile: dict
    gpu_mode: str
    exported_count: int
    warnings: list[str]


_SHOWINFO_RE = re.compile(r" n:\s*(?P<n>\d+).*?pts:\s*(?P<pts>-?\d+).*?pts_time:\s*(?P<pts_time>-?\d+(?:\.\d+)?)")


def analyze_video(
    input_path: Path,
    output_dir: Path,
    *,
    profile_name: str = "auto",
    gpu: str = "auto",
    runner: CommandRunner | None = None,
) -> PipelineResult:
    runner = runner or CommandRunner()
    _validate_input(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    profile = get_profile(profile_name)
    video_profile = probe_video(input_path, runner)
    gpu_mode, warnings = resolve_gpu_mode(gpu, runner)
    video_profile["selected_profile"] = {
        "name": profile.name,
        "scene_threshold": profile.scene_threshold,
        "min_gap_frames": profile.min_gap_frames,
        "dedupe_window_frames": profile.dedupe_window_frames,
        "extra_candidates": profile.extra_candidates,
    }
    video_profile["gpu_mode"] = gpu_mode
    _write_profile(output_dir / "video_profile.json", video_profile)
    write_report(
        output_dir / "report.md",
        video_path=str(input_path),
        profile_name=profile.name,
        gpu_mode=gpu_mode,
        exported_count=0,
        warnings=warnings,
        dry_run=True,
    )
    return PipelineResult(output_dir, video_profile, gpu_mode, 0, warnings)


def extract_photos(
    input_path: Path,
    output_dir: Path,
    *,
    profile_name: str = "auto",
    gpu: str = "auto",
    image_format: str = "jpg",
    quality: int = 95,
    dry_run: bool = False,
    runner: CommandRunner | None = None,
) -> PipelineResult:
    runner = runner or CommandRunner()
    _validate_input(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    profile = get_profile(profile_name)
    options = ExportOptions(image_format=image_format, quality=quality)
    video_profile = probe_video(input_path, runner)
    gpu_mode, warnings = resolve_gpu_mode(gpu, runner)
    video_profile["selected_profile"] = {
        "name": profile.name,
        "scene_threshold": profile.scene_threshold,
        "min_gap_frames": profile.min_gap_frames,
        "dedupe_window_frames": profile.dedupe_window_frames,
        "extra_candidates": profile.extra_candidates,
    }
    video_profile["gpu_mode"] = gpu_mode
    _write_profile(output_dir / "video_profile.json", video_profile)

    candidates = scan_candidates(input_path, profile, gpu_mode, runner)
    if dry_run:
        decisions = _decisions_from_candidates(candidates, [])
    else:
        output_pattern = frames_dir / f"photo_%06d.{options.image_format}"
        runner.run(build_extract_command(input_path, output_pattern, profile, options, gpu_mode))
        exported = sorted(frames_dir.glob(f"*.{options.image_format}"))
        decisions = _decisions_from_candidates(candidates, exported)

    write_manifest_csv(output_dir / "manifest.csv", decisions)
    write_manifest_json(output_dir / "manifest.json", decisions)
    write_report(
        output_dir / "report.md",
        video_path=str(input_path),
        profile_name=profile.name,
        gpu_mode=gpu_mode,
        exported_count=len(decisions),
        warnings=warnings,
        dry_run=dry_run,
    )
    return PipelineResult(output_dir, video_profile, gpu_mode, len(decisions), warnings)


def scan_candidates(input_path: Path, profile, gpu_mode: str, runner: CommandRunner) -> list[dict]:
    output = runner.run(build_scene_scan_command(input_path, profile, gpu_mode))
    candidates: list[dict] = []
    for match in _SHOWINFO_RE.finditer(output):
        candidates.append(
            {
                "source_frame": int(match.group("n")),
                "source_pts": match.group("pts"),
                "timestamp_seconds": float(match.group("pts_time")),
            }
        )
    return candidates


def _decisions_from_candidates(candidates: list[dict], exported_files: list[Path]) -> list[PhotoDecision]:
    count = len(exported_files) if exported_files else len(candidates)
    decisions: list[PhotoDecision] = []
    for index in range(count):
        candidate = candidates[index] if index < len(candidates) else {}
        output_file = ""
        if exported_files:
            output_file = str(Path("frames") / exported_files[index].name)
        decisions.append(
            PhotoDecision(
                photo_index=index + 1,
                output_file=output_file,
                timestamp_seconds=candidate.get("timestamp_seconds"),
                source_frame=candidate.get("source_frame"),
                source_pts=candidate.get("source_pts"),
                detector="scene_change",
                confidence=1.0,
                scene_score=None,
                similarity_group=index + 1,
                sharpness_score=None,
                notes="first frame or scene threshold candidate",
            )
        )
    return decisions


def _validate_input(input_path: Path) -> None:
    if not input_path.exists():
        raise FileNotFoundError(f"Input video does not exist: {input_path}")
    if not input_path.is_file():
        raise ValueError(f"Input path is not a file: {input_path}")


def _write_profile(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

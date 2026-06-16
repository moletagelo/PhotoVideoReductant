from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ffmpeg import CommandRunner, build_hwaccels_command, build_probe_command


def probe_video(input_path: Path, runner: CommandRunner) -> dict[str, Any]:
    payload = json.loads(runner.run(build_probe_command(input_path)))
    video_stream = next((stream for stream in payload.get("streams", []) if stream.get("codec_type") == "video"), None)
    if not video_stream:
        raise ValueError(f"No video stream found in {input_path}")
    return {
        "input": str(input_path),
        "video": video_stream,
        "format": payload.get("format", {}),
    }


def cuda_available(runner: CommandRunner) -> bool:
    output = runner.run(build_hwaccels_command())
    return any(line.strip().lower() == "cuda" for line in output.splitlines())


def resolve_gpu_mode(requested: str, runner: CommandRunner) -> tuple[str, list[str]]:
    requested = requested.lower()
    if requested not in {"auto", "cuda", "off"}:
        raise ValueError("gpu must be 'auto', 'cuda', or 'off'")
    if requested == "off":
        return "off", []
    available = cuda_available(runner)
    if requested == "cuda" and not available:
        raise RuntimeError("CUDA was requested, but FFmpeg does not list cuda in -hwaccels")
    if requested == "cuda":
        return "cuda", []
    if available:
        return "cuda", []
    return "off", ["CUDA was not available; using CPU decoding because --gpu auto was selected."]

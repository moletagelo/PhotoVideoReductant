from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Sequence

from .config import ExportOptions, Profile


class CommandError(RuntimeError):
    def __init__(self, command: Sequence[str], returncode: int, stderr: str) -> None:
        rendered = " ".join(str(part) for part in command)
        super().__init__(f"Command failed with exit code {returncode}: {rendered}\n{stderr}")
        self.command = list(command)
        self.returncode = returncode
        self.stderr = stderr


class CommandRunner:
    def run(self, command: Sequence[str]) -> str:
        completed = subprocess.run(command, text=True, capture_output=True, check=False)
        if completed.returncode != 0:
            raise CommandError(command, completed.returncode, completed.stderr)
        return completed.stdout + completed.stderr


def _gpu_args(gpu: str) -> list[str]:
    if gpu == "cuda":
        return ["-hwaccel", "cuda"]
    return []


def select_filter(profile: Profile, include_first_frame: bool = True) -> str:
    scene_expr = f"gt(scene,{profile.scene_threshold:g})"
    if include_first_frame:
        return f"select='eq(n,0)+{scene_expr}'"
    return f"select='{scene_expr}'"


def build_probe_command(input_path: Path) -> list[str]:
    return [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration,size,bit_rate",
        "-show_entries",
        "stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,duration,pix_fmt",
        "-of",
        "json",
        str(input_path),
    ]


def build_hwaccels_command() -> list[str]:
    return ["ffmpeg", "-hide_banner", "-hwaccels"]


def build_scene_scan_command(input_path: Path, profile: Profile, gpu: str = "off") -> list[str]:
    return [
        "ffmpeg",
        "-hide_banner",
        *_gpu_args(gpu),
        "-i",
        str(input_path),
        "-vf",
        f"{select_filter(profile)},showinfo",
        "-an",
        "-f",
        "null",
        "-",
    ]


def build_extract_command(
    input_path: Path,
    output_pattern: Path,
    profile: Profile,
    options: ExportOptions,
    gpu: str = "off",
) -> list[str]:
    command = [
        "ffmpeg",
        "-hide_banner",
        "-y",
        *_gpu_args(gpu),
        "-i",
        str(input_path),
        "-vf",
        select_filter(profile),
        "-vsync",
        "vfr",
    ]
    if options.image_format == "jpg":
        command.extend(["-q:v", _jpeg_qscale(options.quality)])
    command.append(str(output_pattern))
    return command


def _jpeg_qscale(quality: int) -> str:
    # FFmpeg JPEG qscale is inverted: 2 is high quality, 31 is low quality.
    if quality >= 95:
        return "2"
    if quality >= 90:
        return "3"
    if quality >= 80:
        return "5"
    return "8"

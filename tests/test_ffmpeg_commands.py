from pathlib import Path

from photovideo_reductant.config import ExportOptions, get_profile
from photovideo_reductant.ffmpeg import build_extract_command, build_scene_scan_command


def test_scene_scan_command_uses_cuda_when_requested():
    command = build_scene_scan_command(Path("input.mp4"), get_profile("slideshow"), gpu="cuda")

    assert command[:4] == ["ffmpeg", "-hide_banner", "-hwaccel", "cuda"]
    assert any("showinfo" in part for part in command)
    assert any("gt(scene,0.02)" in part for part in command)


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

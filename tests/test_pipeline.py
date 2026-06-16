import json

from photovideo_reductant.pipeline import analyze_video, extract_photos


class FakeRunner:
    def __init__(self):
        self.commands = []

    def run(self, command):
        self.commands.append(command)
        if command[0] == "ffprobe":
            return json.dumps(
                {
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
                }
            )
        if command[:2] == ["ffmpeg", "-hide_banner"] and "-hwaccels" in command:
            return "Hardware acceleration methods:\ncuda\n"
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

# PhotoVideo Reductant

PhotoVideo Reductant restores distinct source photos from videos made by stitching photos together. It is designed for daily-photo videos, slideshows, timelapses, and similar exports where exporting every encoded frame would create duplicates.

## Features

- FFmpeg-based video probing and source-photo extraction.
- NVIDIA CUDA/NVDEC hardware decoding through FFmpeg when available.
- Profiles for `auto`, `slideshow`, `timelapse`, and `aggressive` workflows.
- Dry-run mode for estimating extraction count before writing images.
- CSV, JSON, and Markdown reports for auditability.

## Requirements

- Python 3.10 or newer
- FFmpeg and ffprobe on `PATH`
- NVIDIA GPU with FFmpeg `cuda` hardware acceleration for GPU mode

Check local GPU support:

```powershell
ffmpeg -hide_banner -hwaccels
```

## Usage

Install the package in editable mode from the repository root:

```powershell
python -m pip install -e .
```

Analyze a video:

```powershell
python -m photovideo_reductant analyze "input.mp4" --output output/input --profile auto --gpu auto
```

Dry-run extraction:

```powershell
python -m photovideo_reductant extract "input.mp4" --output output/input-dry --profile slideshow --gpu cuda --dry-run
```

Extract photos:

```powershell
python -m photovideo_reductant extract "input.mp4" --output output/input --profile slideshow --gpu cuda --format jpg --quality 95
```

## Example

For a real-world example, see [example.md](example.md), which uses Noah Kalina's long-running daily-photo video as a reference case.

It shows:

- why a daily-photo montage is a strong fit for this project
- which profile to start with
- what extraction commands to run
- what the recovered photo output should look like

## Profiles

- `slideshow`: hard cuts and daily-photo videos.
- `timelapse`: short photo durations and lower scene threshold.
- `aggressive`: fade, light zoom/pan, and noisy videos.
- `auto`: conservative default favoring recall.

## Output

```text
output/<video-stem>/
  frames/
    photo_000001.jpg
    photo_000002.jpg
  video_profile.json
  manifest.csv
  manifest.json
  report.md
```

The first implementation uses FFmpeg scene-change extraction with CUDA decoding when available. The package structure leaves room for stronger transition-aware and GPU-native reducers.

## License

This project is licensed under the Apache License 2.0. See [LICENSE](LICENSE) for the full text.

## Repository Layout

```text
.github/                 GitHub issue templates, PR template, and CI workflow
assets/                  Images embedded by repository documents
docs/                    Design notes and implementation plans
example.md               End-to-end example based on a daily-photo video
src/photovideo_reductant Core Python package
tests/                   Unit and CLI smoke tests
```

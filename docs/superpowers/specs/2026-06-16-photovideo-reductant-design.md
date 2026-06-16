# PhotoVideo Reductant Design

Date: 2026-06-16

## Purpose

PhotoVideo Reductant is a local tool for restoring the original photo sequence from videos made by stitching photos together. The first target sample is `Noah takes a photo of himself every day for 12.5 years-1280x720-mp4a.mp4`, but the product direction is general-purpose: it should work across hard-cut slideshows, timelapse videos, faded transitions, light zoom/pan effects, and compressed social-media exports.

The tool should not blindly export every encoded frame. It should infer the distinct source photos, select one representative still image for each source photo, and write an auditable manifest explaining what was extracted.

## Local Baseline

The current workspace contains the target MP4 and no existing implementation. The directory is not a git repository.

Observed sample video profile:

- Codec: H.264 video with AAC audio
- Resolution: 1280x720
- Duration: about 467.56 seconds
- Video frames: 11209
- Average frame rate: about 23.98 fps
- Local GPU: NVIDIA GeForce RTX 5060 Ti, driver 581.80, 16 GB VRAM
- FFmpeg hardware acceleration includes `cuda`

Initial scene-threshold probing on the sample selected about 4515 frames with `scene > 0.02`, which is close to the expected daily-photo count for 12.5 years. This makes FFmpeg scene detection a good baseline, but the general tool needs more than one strategy.

## Open Source Tools Reviewed

### FFmpeg

FFmpeg is the primary dependency. It provides video probing, NVIDIA CUDA/NVDEC hardware decoding, frame filtering, scene-change scoring through the `select` filter, and image export through image muxers.

Relevant references:

- FFmpeg filters documentation: https://ffmpeg.org/ffmpeg-filters.html
- NVIDIA FFmpeg GPU acceleration guide: https://docs.nvidia.com/video-technologies/video-codec-sdk/13.0/ffmpeg-with-nvidia-gpu/index.html

Why use it:

- Mature, widely available, and reliable for video IO.
- Already available locally with CUDA hardware acceleration.
- Strong enough to extract the Noah sample with a simple baseline.

Limitations:

- A single `scene` threshold is not enough for fades, slow zooms, panning, and noisy/compressed videos.
- FFmpeg alone does not produce a rich manifest or high-level photo-restoration decisions.

### PySceneDetect

PySceneDetect is a mature open-source scene detection tool. It can be used as a reference implementation or optional backend for scene boundary detection.

Relevant references:

- Documentation: https://www.scenedetect.com/docs/latest/cli.html
- GitHub: https://github.com/Breakthrough/PySceneDetect

Why consider it:

- Good CLI and Python APIs for scene detection.
- Useful benchmark against the internal candidate detector.

Limitations:

- It is scene-detection oriented rather than photo-restoration oriented.
- GPU acceleration is not the primary workflow.

### NVIDIA VideoProcessingFramework and PyNvVideoCodec

NVIDIA VideoProcessingFramework and PyNvVideoCodec are candidate advanced backends for deeper GPU-native decoding and frame processing.

Relevant references:

- VideoProcessingFramework: https://github.com/NVIDIA/VideoProcessingFramework
- PyNvVideoCodec: https://developer.nvidia.com/pynvvideocodec

Why consider them:

- They can support more GPU-native pipelines when FFmpeg subprocess workflows become limiting.
- They preserve a path for future high-throughput batch processing.

Limitations:

- More installation complexity than FFmpeg.
- Not needed for the first reliable implementation if FFmpeg CUDA decoding performs well.

## Product Scope

The first version should support:

- Single-video CLI processing.
- Dry-run analysis before export.
- NVIDIA GPU acceleration by default where available.
- Automatic profile selection for common photo-video styles.
- Manual profile overrides for `slideshow`, `timelapse`, `auto`, and `aggressive`.
- JPG or PNG export.
- A CSV and JSON manifest.
- A Markdown report summarizing decisions and warnings.

The first version does not need:

- A graphical UI.
- Cloud processing.
- Perfect recovery from videos with heavy animated effects, filters, captions covering the photo, or re-encoded low-resolution sources.
- Machine-learning super-resolution or face alignment.

## Architecture

The tool is organized as a four-stage pipeline: probe, candidate detection, reduction, and export.

### 1. Probe

The probe stage reads the input video and records technical metadata:

- Container and streams.
- Codec, pixel format, resolution, frame rate, duration, and frame count.
- Hardware acceleration availability.
- Audio presence, though audio is ignored for extraction.
- A small sample of frame-difference statistics for automatic profile selection.

Output:

- `video_profile.json`
- In-memory `VideoProfile` object used by later stages.

### 2. Candidate Detection

The candidate stage generates possible source-photo representatives. It should support multiple detectors and combine their proposals.

Detectors:

- `SceneChangeDetector`: uses FFmpeg scene score thresholds for hard cuts.
- `StillSegmentDetector`: identifies runs of nearly identical frames and proposes the most stable frame from each run.
- `TransitionAwareDetector`: avoids fade/transition middle frames by looking for gradually changing windows and selecting the stable frame after transition settles.
- `MotionTolerantDetector`: handles light pan/zoom by comparing downscaled perceptual features rather than raw pixel equality.

The first implementation can start with FFmpeg-generated candidate frames and CPU-side image metrics, while keeping detector boundaries clear enough to move pieces to GPU later.

### 3. Reduction

The reducer turns overlapping candidates into final photos.

Reduction rules:

- Merge candidates that are visually near-duplicates.
- Preserve chronological order.
- Prefer the center or most stable frame inside a still segment.
- Prefer sharper frames when multiple candidates represent the same photo.
- Drop transition frames when a cleaner adjacent still frame exists.

Similarity metrics:

- Perceptual hash distance for robust near-duplicate grouping.
- Histogram distance for color/layout changes.
- Optional SSIM-like comparison on downscaled grayscale frames.
- Blur/sharpness score for representative selection.

Output:

- Ordered `PhotoDecision` records with timestamps, frame indices if available, score details, and selected output path.

### 4. Export

The export stage writes final images and metadata.

Default output layout:

```text
output/
  <video-stem>/
    frames/
      photo_000001.jpg
      photo_000002.jpg
    video_profile.json
    manifest.csv
    manifest.json
    report.md
```

Manifest fields:

- `photo_index`
- `output_file`
- `timestamp_seconds`
- `source_frame`
- `source_pts`
- `detector`
- `confidence`
- `scene_score`
- `similarity_group`
- `sharpness_score`
- `notes`

## CLI Design

Example commands:

```powershell
python -m photovideo_reductant analyze "input.mp4"
python -m photovideo_reductant extract "input.mp4" --profile auto --gpu cuda --format jpg --quality 95
python -m photovideo_reductant extract "input.mp4" --profile slideshow --threshold 0.02 --dry-run
```

Important options:

- `--profile auto|slideshow|timelapse|aggressive`
- `--gpu cuda|auto|off`
- `--threshold <float>`
- `--format jpg|png`
- `--quality <1-100>`
- `--output <dir>`
- `--dry-run`
- `--min-gap-frames <int>`
- `--dedupe-threshold <int>`

## GPU Strategy

The first implementation should use FFmpeg CUDA hardware decoding where possible:

```text
ffmpeg -hwaccel cuda -i input.mp4 ...
```

If CUDA decoding is unavailable, the tool should either:

- fail clearly when `--gpu cuda` is explicitly requested, or
- fall back to CPU when `--gpu auto` is used.

GPU acceleration is required as a first-class feature, but the architecture should avoid locking all logic into a single backend. Frame selection logic should work with frames produced by FFmpeg first, then allow later backends such as PyNvVideoCodec or VideoProcessingFramework.

## Profiles

### `slideshow`

For hard-cut photo videos. Uses scene thresholding and strict near-duplicate grouping. This is the best profile for the Noah sample.

### `timelapse`

For photo-every-day or photo-over-time videos where each source photo may last only a few frames. Uses lower scene thresholds and smaller minimum gaps.

### `aggressive`

For faded, zoomed, panned, or heavily compressed videos. Produces more candidates, then relies on reduction to remove duplicates and transition frames.

### `auto`

Runs a short probe pass, estimates frame-difference distributions, and chooses a starting profile. It should report the selected profile and allow the user to override it.

## Error Handling

The tool should fail with actionable messages for:

- Missing input file.
- Unsupported video or unreadable stream.
- FFmpeg not installed or not on PATH.
- Requested CUDA mode unavailable.
- Output directory cannot be created or written.

The tool should warn, not fail, for:

- Very low confidence candidate groups.
- Huge difference between expected and extracted frame counts.
- Possible captions, borders, or animation-heavy segments.
- CPU fallback under `--gpu auto`.

## Testing And Validation

Validation should include:

- A smoke test against the Noah sample.
- Dry-run count close to the earlier probe result of about 4515 candidate source photos for the Noah sample using slideshow/timelapse settings.
- Manifest rows matching exported image count.
- Output files readable as images.
- CUDA path exercised on the local RTX 5060 Ti.
- CPU fallback tested only as a secondary path.

Future test fixtures can include synthetic videos generated from known image sets:

- Hard cuts.
- Duplicate still segments.
- Fade transitions.
- Zoom/pan effects.
- Compression noise.

## Implementation Notes

The recommended first implementation language is Python because it can coordinate FFmpeg subprocesses, parse manifests, compute image similarity metrics, and remain portable. FFmpeg remains responsible for decoding and image extraction.

Suggested package structure:

```text
src/
  photovideo_reductant/
    __init__.py
    __main__.py
    cli.py
    ffmpeg.py
    probe.py
    detectors/
      scene_change.py
      still_segment.py
      transition_aware.py
    reduce.py
    export.py
    manifest.py
    report.py
tests/
```

## Acceptance Criteria For Version 1

- The CLI can analyze and extract from the Noah sample.
- The default `auto` or `slideshow` profile produces approximately the expected source-photo count, not all 11209 encoded frames.
- The tool uses NVIDIA CUDA decoding when requested and available.
- The tool writes images, CSV manifest, JSON manifest, and Markdown report.
- The design keeps detector and reducer logic modular so stronger GPU or transition-aware strategies can be added later.

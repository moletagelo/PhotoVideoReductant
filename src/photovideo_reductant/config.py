from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    name: str
    scene_threshold: float
    min_gap_frames: int
    dedupe_window_frames: int
    extra_candidates: bool
    description: str


@dataclass(frozen=True)
class ExportOptions:
    image_format: str = "jpg"
    quality: int = 95

    def __post_init__(self) -> None:
        normalized = self.image_format.lower()
        if normalized == "jpeg":
            normalized = "jpg"
        if normalized not in {"jpg", "png"}:
            raise ValueError("image_format must be 'jpg' or 'png'")
        if not 1 <= self.quality <= 100:
            raise ValueError("quality must be between 1 and 100")
        object.__setattr__(self, "image_format", normalized)


PROFILES: dict[str, Profile] = {
    "slideshow": Profile(
        name="slideshow",
        scene_threshold=0.02,
        min_gap_frames=1,
        dedupe_window_frames=3,
        extra_candidates=False,
        description="Hard-cut photo slideshow or daily-photo sequence.",
    ),
    "timelapse": Profile(
        name="timelapse",
        scene_threshold=0.018,
        min_gap_frames=1,
        dedupe_window_frames=2,
        extra_candidates=True,
        description="Fast photo-over-time videos with short still durations.",
    ),
    "aggressive": Profile(
        name="aggressive",
        scene_threshold=0.012,
        min_gap_frames=1,
        dedupe_window_frames=5,
        extra_candidates=True,
        description="Fades, light pan/zoom, compression noise, and uncertain transitions.",
    ),
    "auto": Profile(
        name="auto",
        scene_threshold=0.02,
        min_gap_frames=1,
        dedupe_window_frames=4,
        extra_candidates=True,
        description="General default that favors recall before reduction.",
    ),
}


def get_profile(name: str) -> Profile:
    try:
        return PROFILES[name.lower()]
    except KeyError as exc:
        choices = ", ".join(sorted(PROFILES))
        raise ValueError(f"Unknown profile '{name}'. Expected one of: {choices}") from exc

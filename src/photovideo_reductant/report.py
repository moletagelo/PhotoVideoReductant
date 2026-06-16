from __future__ import annotations

from pathlib import Path


def write_report(
    path: Path,
    *,
    video_path: str,
    profile_name: str,
    gpu_mode: str,
    exported_count: int,
    warnings: list[str] | None = None,
    dry_run: bool = False,
) -> None:
    warnings = warnings or []
    lines = [
        "# PhotoVideo Reductant Report",
        "",
        f"- Input: `{video_path}`",
        f"- Profile: `{profile_name}`",
        f"- GPU mode: `{gpu_mode}`",
        f"- Exported photos: `{exported_count}`",
        f"- Dry run: `{'yes' if dry_run else 'no'}`",
        "",
        "## Warnings",
        "",
    ]
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None")
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import analyze_video, extract_photos


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="photovideo-reductant",
        description="Restore distinct source photos from photo-stitch videos.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="Probe a video and write profile metadata.")
    _add_common_options(analyze)

    extract = subparsers.add_parser("extract", help="Extract distinct source photos.")
    _add_common_options(extract)
    extract.add_argument("--format", choices=["jpg", "png"], default="jpg", help="Output image format.")
    extract.add_argument("--quality", type=int, default=95, help="JPEG quality from 1 to 100.")
    extract.add_argument("--dry-run", action="store_true", help="Analyze candidates without exporting images.")

    return parser


def _add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("input", type=Path, help="Input video path.")
    parser.add_argument("--output", type=Path, default=None, help="Output directory.")
    parser.add_argument(
        "--profile",
        choices=["auto", "slideshow", "timelapse", "aggressive"],
        default="auto",
        help="Detection profile.",
    )
    parser.add_argument("--gpu", choices=["auto", "cuda", "off"], default="auto", help="GPU decoding mode.")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output = args.output or Path("output") / args.input.stem

    if args.command == "analyze":
        result = analyze_video(args.input, output, profile_name=args.profile, gpu=args.gpu)
    elif args.command == "extract":
        result = extract_photos(
            args.input,
            output,
            profile_name=args.profile,
            gpu=args.gpu,
            image_format=args.format,
            quality=args.quality,
            dry_run=args.dry_run,
        )
    else:
        parser.error(f"Unsupported command: {args.command}")

    print(f"Output: {result.output_dir}")
    print(f"GPU mode: {result.gpu_mode}")
    print(f"Exported photos: {result.exported_count}")
    for warning in result.warnings:
        print(f"Warning: {warning}")
    return 0

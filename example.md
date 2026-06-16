# Example: Recovering Source Photos from a Daily-Photo Video

This project is a good fit for long-running photo montage videos such as [Noah takes a photo of himself every day for 12.5 years](https://www.youtube.com/watch?v=iPPzXlMdi7o).

![YouTube page for the Noah Kalina daily-photo video](assets/noah-youtube-page.png)

In that kind of video, each visible frame is usually derived from a still photo, but the exported video contains many repeated encoded frames between cuts. If you extract every video frame, you get a large number of duplicates. `PhotoVideo Reductant` is designed to reduce that output back to the distinct source-photo moments.

## Why This Example Matters

The Noah Kalina video is a strong example because it matches the exact pattern this tool targets:

- a long sequence of still photos
- hard cuts between images
- one meaningful photo per visual change
- a final deliverable exported as a normal video file

That makes it a practical example of "video to original photo set" recovery.

## Example Workflow

Assume you already have a local copy of the video, for example:

```text
samples/noah-everyday.mp4
```

First, analyze the video:

```powershell
python -m photovideo_reductant analyze "samples/noah-everyday.mp4" --output output/noah-everyday --profile slideshow --gpu auto
```

Then extract the distinct photos:

```powershell
python -m photovideo_reductant extract "samples/noah-everyday.mp4" --output output/noah-everyday --profile slideshow --gpu auto --format jpg --quality 95
```

## Why `slideshow` Is the Right Profile Here

This video behaves more like a slideshow than a natural timelapse:

- each shot is a still portrait
- changes happen at photo boundaries
- motion mostly comes from editing, not camera movement

The `slideshow` profile is therefore the best starting point for a daily-photo compilation like this one.

## Expected Result

After extraction, the output directory should look like this:

```text
output/noah-everyday/
  frames/
    photo_000001.jpg
    photo_000002.jpg
    photo_000003.jpg
    ...
  video_profile.json
  manifest.csv
  manifest.json
  report.md
```

The `frames/` folder should contain one exported image per detected source-photo change, instead of thousands of near-identical video frames.

Here is the kind of recovered photo sequence this workflow is meant to produce:

![Grid view of recovered daily-photo images](assets/noah-extracted-photos-grid.png)

## Practical Use Case

This is useful when:

- the original photo archive is missing
- only the final montage video survives
- you want to rebuild a usable photo set for review, indexing, or re-editing

For a daily-self-portrait project like Noah Kalina's, that means the tool can help reconstruct a clean sequence of milestone photos from the compiled video alone.

## Notes

- Start with `analyze` if you want to inspect the chosen profile and GPU mode before writing images.
- Use `extract --dry-run` if you want an estimate before exporting files.
- Make sure you only process video files that you are allowed to use locally.

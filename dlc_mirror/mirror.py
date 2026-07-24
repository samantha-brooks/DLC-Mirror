"""
mirror.py

Preps a folder of raw videos for the DLC labeling pipeline. The labeling
model expects horses travelling left-to-right; footage travelling
right-to-left is mirrored horizontally so it matches. Which videos need
mirroring is not auto-detected — the caller identifies them with a filename
key (a substring or regex), decided by manual review of the source footage.
If no key is given, every video in the input folder is mirrored — useful
when an entire batch is right-to-left.

Every video in the input folder is copied through to the output folder:
matched (mirror-needed) videos are mirrored and written with a "_mirrored"
suffix (keeping the subject ID at the front of the filename); everything
else is copied unchanged. A mirror_manifest.csv is written alongside the
output recording, per source video, whether it was mirrored and what its
output filename is. dlc_mirror.relabel reads this manifest to know which DLC
output files need their left/right bodypart labels swapped back.
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

import cv2

VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".wmv"}

MANIFEST_FILENAME = "mirror_manifest.csv"
MANIFEST_FIELDS = ["source_filename", "output_filename", "mirrored"]


def list_videos(folder: Path) -> list[Path]:
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    )


def needs_mirror(filename: str, key: str | None, use_regex: bool = False) -> bool:
    """True if filename matches the key identifying right-to-left footage.

    A key of None means every filename matches — used when the caller
    already knows the whole batch needs mirroring.
    """
    if key is None:
        return True
    if use_regex:
        return re.search(key, filename) is not None
    return key.lower() in filename.lower()


def mirror_video(src: Path, dst: Path, report_every: int = 100) -> None:
    """
    Write a horizontally mirrored copy of src to dst using OpenCV.
    Prints a progress line every `report_every` frames so long videos don't
    look stalled — pass report_every=0 to disable.
    """
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise IOError(f"Could not open video: {src}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    total_frames = total_frames if total_frames > 0 else None
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    writer = cv2.VideoWriter(str(dst), fourcc, fps, (width, height))
    if not writer.isOpened():
        cap.release()
        raise IOError(f"Could not open video writer for: {dst}")

    frame_count = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            writer.write(cv2.flip(frame, 1))
            frame_count += 1
            if report_every and frame_count % report_every == 0:
                if total_frames:
                    print(f"    ...{frame_count}/{total_frames} frames ({frame_count / total_frames:.0%})", flush=True)
                else:
                    print(f"    ...{frame_count} frames", flush=True)
    finally:
        cap.release()
        writer.release()

    if frame_count == 0:
        dst.unlink(missing_ok=True)
        raise IOError(f"No frames could be read from {src} — the file may be corrupt or use an unsupported codec.")


def prep_folder(
    input_folder: Path,
    output_folder: Path,
    key: str | None = None,
    use_regex: bool = False,
    verbose: bool = True,
) -> list[dict]:
    """
    Mirror every video in input_folder matching key, copy the rest unchanged,
    into output_folder. If key is None, every video is mirrored. Writes
    mirror_manifest.csv there and returns its rows.
    """
    if not input_folder.is_dir():
        raise FileNotFoundError(f"Input folder does not exist: {input_folder}")

    videos = list_videos(input_folder)
    if not videos:
        raise FileNotFoundError(
            f"No video files found in {input_folder} "
            f"(looked for: {', '.join(sorted(VIDEO_EXTENSIONS))})."
        )

    output_folder.mkdir(parents=True, exist_ok=True)
    manifest_rows: list[dict] = []

    for i, video in enumerate(videos, start=1):
        mirrored = needs_mirror(video.name, key, use_regex)
        if mirrored:
            out_name = f"{video.stem}_mirrored{video.suffix}"
            out_path = output_folder / out_name
            if verbose:
                print(f"[{i}/{len(videos)}] Mirroring {video.name} -> {out_name} ...", flush=True)
            mirror_video(video, out_path, report_every=100 if verbose else 0)
        else:
            out_name = video.name
            out_path = output_folder / out_name
            if verbose:
                print(f"[{i}/{len(videos)}] Copying {video.name} (no mirror needed) ...", flush=True)
            shutil.copy2(video, out_path)

        manifest_rows.append({
            "source_filename": video.name,
            "output_filename": out_name,
            "mirrored": mirrored,
        })

    manifest_path = output_folder / MANIFEST_FILENAME
    with open(manifest_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(manifest_rows)

    return manifest_rows


def read_manifest(manifest_path: Path) -> list[dict]:
    with open(manifest_path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["mirrored"] = row["mirrored"] in ("True", "true", "1")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mirror right-to-left videos to prep them for the DLC labeling pipeline."
    )
    parser.add_argument("--input", required=True, type=Path, help="Folder of raw videos.")
    parser.add_argument("--output", required=True, type=Path, help="Folder to write prepped videos + manifest.")
    parser.add_argument(
        "--key", default=None,
        help="Substring (or regex, with --regex) identifying filenames that need mirroring. "
             "If omitted, every video in --input is mirrored.",
    )
    parser.add_argument("--regex", action="store_true", help="Treat --key as a regex instead of a plain substring.")
    args = parser.parse_args()

    print(f"Looking for videos in {args.input} ...", flush=True)
    try:
        rows = prep_folder(args.input, args.output, args.key, args.regex)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr, flush=True)
        sys.exit(1)
    except IOError as e:
        print(f"Error: {e}", file=sys.stderr, flush=True)
        sys.exit(1)

    n_mirrored = sum(1 for r in rows if r["mirrored"])
    print(f"Processed {len(rows)} video(s): {n_mirrored} mirrored, {len(rows) - n_mirrored} copied unchanged.", flush=True)
    print(f"Manifest written to {args.output / MANIFEST_FILENAME}", flush=True)


if __name__ == "__main__":
    main()

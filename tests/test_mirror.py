from pathlib import Path

import cv2
import numpy as np
import pytest

from dlc_mirror.mirror import mirror_video, needs_mirror, prep_folder, read_manifest


def _write_tiny_video(path: Path, width=8, height=6, n_frames=3) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 10.0, (width, height))
    for i in range(n_frames):
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:, : width // 2] = (255, 0, 0)  # left half blue, right half black
        writer.write(frame)
    writer.release()


def test_needs_mirror_substring_case_insensitive():
    assert needs_mirror("horse123_R2L_trot.mp4", "r2l")
    assert not needs_mirror("horse123_L2R_trot.mp4", "r2l")


def test_needs_mirror_regex():
    assert needs_mirror("horse123_R2L_trot.mp4", r"_R2L_", use_regex=True)
    assert not needs_mirror("horse123_L2R_trot.mp4", r"_R2L_", use_regex=True)


def test_mirror_video_mirrors_frame(tmp_path):
    src = tmp_path / "src.mp4"
    dst = tmp_path / "dst.mp4"
    _write_tiny_video(src)

    mirror_video(src, dst)
    assert dst.exists()

    cap = cv2.VideoCapture(str(dst))
    ok, frame = cap.read()
    cap.release()
    assert ok
    # source had blue on the left half; mirrored output should have it on the right half
    h, w, _ = frame.shape
    left_pixel = frame[h // 2, 0]
    right_pixel = frame[h // 2, w - 1]
    assert right_pixel[0] > left_pixel[0]  # blue (channel 0 in BGR) moved to the right


def test_prep_folder_mirrors_matched_and_copies_rest(tmp_path):
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    input_dir.mkdir()

    _write_tiny_video(input_dir / "horse1_R2L.mp4")
    _write_tiny_video(input_dir / "horse2_L2R.mp4")

    rows = prep_folder(input_dir, output_dir, key="R2L")

    by_source = {r["source_filename"]: r for r in rows}
    assert by_source["horse1_R2L.mp4"]["mirrored"] is True
    assert by_source["horse1_R2L.mp4"]["output_filename"] == "horse1_R2L_mirrored.mp4"
    assert by_source["horse2_L2R.mp4"]["mirrored"] is False
    assert by_source["horse2_L2R.mp4"]["output_filename"] == "horse2_L2R.mp4"

    assert (output_dir / "horse1_R2L_mirrored.mp4").exists()
    assert (output_dir / "horse2_L2R.mp4").exists()

    manifest_rows = read_manifest(output_dir / "mirror_manifest.csv")
    assert len(manifest_rows) == 2
    mirrored_flags = {r["source_filename"]: r["mirrored"] for r in manifest_rows}
    assert mirrored_flags["horse1_R2L.mp4"] is True
    assert mirrored_flags["horse2_L2R.mp4"] is False

"""
relabel.py

Fixes left/right bodypart labels in DeepLabCut output files that came from
mirrored video (see dlc_mirror.mirror). A mirrored video shows the
horse's true left where the model sees "right" and vice versa, so every DLC
output produced from a mirrored video needs its bodyparts row swapped back
before it's trusted downstream (e.g. in DLC-Analyst).

Two-step, human-in-the-loop workflow:

  propose  - reads mirror_manifest.csv + a folder of DLC output files, finds
             the file(s) matching each mirrored video, and writes a
             mapping.csv proposing an old_name -> new_name swap for every
             bodypart (see dlc_mirror.lr_mapping for the rules). Nothing is
             modified yet.

  apply    - reads a reviewed/approved mapping.csv and rewrites the
             bodyparts row of each matched DLC output file, writing
             "<name>_LRcorrected.csv" (or .xlsx) to the output folder.
             Rows in the mapping with matched=False are left unchanged
             unless you edited proposed_new_name yourself.

Only the bodyparts row (row 1 of DLC's 3-row header) is touched — all
coordinate data passes through untouched.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

from dlc_mirror.mirror import MANIFEST_FILENAME, read_manifest
from dlc_mirror.lr_mapping import MappingRow, propose_mapping

DLC_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAPPING_FIELDS = ["bodypart", "proposed_new_name", "rule", "matched"]


# ---------------------------------------------------------------------------
# Raw DLC file I/O — read/write the 3-row header verbatim as strings so no
# data is reformatted, only the bodyparts row is edited.
# ---------------------------------------------------------------------------

def _read_raw(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, header=None, dtype=str, keep_default_na=False)
    elif path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path, header=None, dtype=str)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def _write_raw(df: pd.DataFrame, path: Path) -> None:
    if path.suffix.lower() == ".csv":
        df.to_csv(path, header=False, index=False)
    elif path.suffix.lower() in (".xlsx", ".xls"):
        df.to_excel(path, header=False, index=False)
    else:
        raise ValueError(f"Unsupported file type: {path.suffix}")


def bodyparts_row(df: pd.DataFrame) -> list[str]:
    """Row 1 (bodyparts) excluding the leading label cell."""
    if len(df) < 3 or str(df.iloc[1, 0]).strip().lower() != "bodyparts":
        raise ValueError("File does not look like a raw DLC output (expected row 1 = 'bodyparts').")
    return df.iloc[1, 1:].tolist()


# ---------------------------------------------------------------------------
# Matching mirrored videos to their DLC output file
# ---------------------------------------------------------------------------

LRCORRECTED_SUFFIX = "_LRcorrected"


def find_dlc_files_for_stem(dlc_folder: Path, stem: str) -> list[Path]:
    """
    DLC names outputs '<video_stem><model_suffix>.csv' — match by prefix.
    Excludes this tool's own "_LRcorrected" output, so if it's ever asked to
    write into the same folder it reads from (e.g. --output defaulting to
    --dlc-folder), re-running 'apply' won't pick up and re-relabel its own
    previous output.
    """
    return sorted(
        p for p in dlc_folder.iterdir()
        if p.is_file()
        and p.suffix.lower() in DLC_EXTENSIONS
        and p.name.startswith(stem)
        and LRCORRECTED_SUFFIX not in p.stem
    )


def mirrored_video_stems(manifest_rows: list[dict]) -> list[str]:
    return [Path(r["output_filename"]).stem for r in manifest_rows if r["mirrored"]]


# ---------------------------------------------------------------------------
# Mapping CSV I/O
# ---------------------------------------------------------------------------

def write_mapping_csv(rows: list[MappingRow], path: Path) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MAPPING_FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "bodypart": r.bodypart,
                "proposed_new_name": r.proposed_new_name,
                "rule": r.rule,
                "matched": r.matched,
            })


def read_mapping_csv(path: Path) -> dict[str, str]:
    """Read a (possibly hand-edited) mapping.csv into {old_name: new_name}, matched rows only."""
    mapping: dict[str, str] = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["matched"] in ("True", "true", "1"):
                mapping[row["bodypart"]] = row["proposed_new_name"]
    return mapping


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def propose(manifest_path: Path, dlc_folder: Path, out_mapping_path: Path) -> list[MappingRow]:
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Manifest not found: {manifest_path} "
            "(this is written by 'mirror' — pass --manifest if it's elsewhere)."
        )
    if not dlc_folder.is_dir():
        raise FileNotFoundError(f"DLC output folder does not exist: {dlc_folder}")

    print(f"Reading manifest {manifest_path} ...", flush=True)
    manifest_rows = read_manifest(manifest_path)
    stems = mirrored_video_stems(manifest_rows)
    if not stems:
        raise ValueError("No mirrored videos found in manifest — nothing to propose.")

    print(f"Looking for DLC output for {len(stems)} mirrored video(s) in {dlc_folder} ...", flush=True)
    all_bodyparts: list[str] = []
    missing: list[str] = []
    for stem in stems:
        matches = find_dlc_files_for_stem(dlc_folder, stem)
        if not matches:
            missing.append(stem)
            continue
        all_bodyparts.extend(bodyparts_row(_read_raw(matches[0])))

    if missing:
        print(f"Warning: no DLC output found for {len(missing)} mirrored video(s): {missing}", flush=True)
    if not all_bodyparts:
        raise ValueError("Found mirrored videos in the manifest but no matching DLC output files.")

    rows = propose_mapping(all_bodyparts)
    write_mapping_csv(rows, out_mapping_path)

    n_matched = sum(1 for r in rows if r.matched)
    print(f"Proposed {n_matched}/{len(rows)} bodypart swaps -> {out_mapping_path}", flush=True)
    print("Review (and edit if needed) before running 'apply'.", flush=True)
    return rows


def apply(manifest_path: Path, dlc_folder: Path, mapping_path: Path, output_folder: Path) -> list[Path]:
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Manifest not found: {manifest_path} "
            "(this is written by 'mirror' — pass --manifest if it's elsewhere)."
        )
    if not dlc_folder.is_dir():
        raise FileNotFoundError(f"DLC output folder does not exist: {dlc_folder}")
    if not mapping_path.is_file():
        raise FileNotFoundError(f"Mapping file not found: {mapping_path} (run 'propose' first).")

    manifest_rows = read_manifest(manifest_path)
    stems = mirrored_video_stems(manifest_rows)
    mapping = read_mapping_csv(mapping_path)
    output_folder.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for stem in stems:
        matches = find_dlc_files_for_stem(dlc_folder, stem)
        for src in matches:
            print(f"Relabeling {src.name} ...", flush=True)
            df = _read_raw(src)
            df.iloc[1, 1:] = [mapping.get(bp, bp) for bp in df.iloc[1, 1:]]
            dst = output_folder / f"{src.stem}_LRcorrected{src.suffix}"
            _write_raw(df, dst)
            written.append(dst)

    print(f"Wrote {len(written)} relabeled file(s) to {output_folder}", flush=True)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Propose and apply left/right bodypart relabeling for DLC output from mirrored videos."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_propose = sub.add_parser("propose", help="Generate a mapping.csv for review.")
    p_propose.add_argument(
        "--manifest", type=Path, default=None,
        help=f"Path to {MANIFEST_FILENAME}. Defaults to {MANIFEST_FILENAME} inside --dlc-folder.",
    )
    p_propose.add_argument("--dlc-folder", required=True, type=Path)
    p_propose.add_argument(
        "--mapping-out", type=Path, default=None,
        help="Where to write the review mapping. Defaults to mapping.csv inside --dlc-folder.",
    )

    p_apply = sub.add_parser("apply", help="Apply a reviewed mapping.csv to the matching DLC files.")
    p_apply.add_argument(
        "--manifest", type=Path, default=None,
        help=f"Path to {MANIFEST_FILENAME}. Defaults to {MANIFEST_FILENAME} inside --dlc-folder.",
    )
    p_apply.add_argument("--dlc-folder", required=True, type=Path)
    p_apply.add_argument("--mapping", required=True, type=Path)
    p_apply.add_argument(
        "--output", type=Path, default=None,
        help="Where to write relabeled files. Defaults to writing directly into --dlc-folder, "
             "alongside the original DLC output.",
    )

    args = parser.parse_args()
    manifest = args.manifest if args.manifest is not None else args.dlc_folder / MANIFEST_FILENAME
    try:
        if args.command == "propose":
            mapping_out = args.mapping_out if args.mapping_out is not None else args.dlc_folder / "mapping.csv"
            propose(manifest, args.dlc_folder, mapping_out)
        elif args.command == "apply":
            output = args.output if args.output is not None else args.dlc_folder
            apply(manifest, args.dlc_folder, args.mapping, output)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

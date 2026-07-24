# DLC-Mirror

Prepares horse gait videos for the DLC labeling pipeline, and fixes up
DeepLabCut's output afterwards so it's correctly labeled for
[DLC-Analyst](../dlc-analyst).

## Why this exists

The labeling model expects footage travelling **left-to-right**. Video shot
travelling right-to-left is mirrored before labeling so it matches.
But mirroring the video also mirrors the horse's anatomy in the frame — DLC's
"left"/"right" landmark calls on the mirrored footage are backwards relative
to the real animal. This tool tracks which videos were mirrored, and swaps
the `left`/`right` bodypart names back in DLC's output before you trust the
numbers.

Which videos need mirroring is **not auto-detected** — you tell it with a
filename key, based on your own review of the footage.

See [QUICKSTART.md](QUICKSTART.md) for a plain-language, step-by-step walkthrough.

## Install

```bash
pip install .
```

This installs `dlc_mirror` as a proper package into your active environment,
so `python -m dlc_mirror ...` works from **any** directory afterward — not
just from inside this folder. (If you see `No module named dlc_mirror`,
this install step was skipped, or you're using a different Python
environment than the one you installed into.)

## Workflow

### 1. Mirror right-to-left videos

```bash
python -m dlc_mirror mirror --input raw_videos/ --output prepped_videos/ --key R2L
```

- Every video in `raw_videos/` whose filename contains `R2L` (case-insensitive
  substring match; pass `--regex` to use a regex instead) is mirrored
  horizontally and written as `<name>_mirrored.<ext>` (subject ID stays at
  the front of the filename).
- Every other video is copied through unchanged.
- Omit `--key` entirely to mirror every video in `raw_videos/` — useful when
  the whole batch is right-to-left.
- `prepped_videos/mirror_manifest.csv` records, per source video, whether it
  was mirrored and what its output filename is. **Keep this file** — step 3
  needs it.

Progress prints per video (and per-frame while mirroring, so large files
don't look stalled). A missing/empty `--input` folder, a missing manifest,
or a missing mapping file all fail fast with an `Error:` message and a
non-zero exit code rather than exiting silently.

Run DeepLabCut's labeling + analysis on the videos in `prepped_videos/` as
normal.

### 2. Propose a left/right relabeling

Once DeepLabCut has produced `.csv`/`.xlsx` output for the prepped videos:

```bash
python -m dlc_mirror relabel propose --dlc-folder dlc_output/ --mapping-out mapping.csv
```

(uses `mirror_manifest.csv` from the current directory by default; pass
`--manifest path/to/mirror_manifest.csv` if it's elsewhere)

This writes `mapping.csv` — one row per bodypart name found in the DLC
output for mirrored videos, with a proposed swapped name and which rule
matched it (`prefix`, `code`, `embedded`, or `unchanged`). **Open and check
it** before applying:

| bodypart | proposed_new_name | rule | matched |
|---|---|---|---|
| leftFhoof | rightFhoof | prefix | True |
| handlerLfoot | handlerRfoot | embedded | True |
| nostril | nostril | unchanged | False |

Bodyparts with no detected side (midline points like `nostril`, `poll`,
`withers`) are left unmatched on purpose — edit `proposed_new_name` and set
`matched` to `True` by hand if one of them actually needs a swap.

### 3. Apply the reviewed mapping

```bash
python -m dlc_mirror relabel apply --dlc-folder dlc_output/ --mapping mapping.csv --output relabeled/
```

For each mirrored video, finds its matching DLC output file(s) (matched by
filename prefix, DLC's own convention) and writes
`<name>_LRcorrected.csv` (or `.xlsx`) with the bodyparts row swapped
per your approved mapping. Coordinate data is untouched — only the
bodypart labels change. These corrected files are what should go into
DLC-Analyst.

## Tests

```bash
pytest
```

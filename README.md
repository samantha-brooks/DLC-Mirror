# DLC-Mirror

Prepares horse gait videos for the DLC labeling pipeline, and fixes up
DeepLabCut's output afterwards so it's correctly labeled for
[DLC-Analyst](../dlc-analyst).

## Why this exists

The labeling model expects footage travelling **left-to-right**. Video shot
travelling right-to-left is mirror-flipped before labeling so it matches.
But flipping the video also flips the horse's anatomy in the frame — DLC's
"left"/"right" landmark calls on the flipped footage are backwards relative
to the real animal. This tool tracks which videos were flipped, and swaps
the `left`/`right` bodypart names back in DLC's output before you trust the
numbers.

Which videos need flipping is **not auto-detected** — you tell it with a
filename key, based on your own review of the footage.

See [QUICKSTART.md](QUICKSTART.md) for a plain-language, step-by-step walkthrough.

## Install

```bash
pip install -r requirements.txt
```

## Workflow

### 1. Flip right-to-left videos

```bash
python -m dlc_mirror flip --input raw_videos/ --output prepped_videos/ --key R2L
```

- Every video in `raw_videos/` whose filename contains `R2L` (case-insensitive
  substring match; pass `--regex` to use a regex instead) is mirror-flipped
  and written as `<name>_flipped.<ext>`.
- Every other video is copied through unchanged.
- `prepped_videos/flip_manifest.csv` records, per source video, whether it
  was flipped and what its output filename is. **Keep this file** — step 3
  needs it.

Run DeepLabCut's labeling + analysis on the videos in `prepped_videos/` as
normal.

### 2. Propose a left/right relabeling

Once DeepLabCut has produced `.csv`/`.xlsx` output for the prepped videos:

```bash
python -m dlc_mirror relabel propose --dlc-folder dlc_output/ --mapping-out mapping.csv
```

(uses `flip_manifest.csv` from the current directory by default; pass
`--manifest path/to/flip_manifest.csv` if it's elsewhere)

This writes `mapping.csv` — one row per bodypart name found in the DLC
output for flipped videos, with a proposed swapped name and which rule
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

For each flipped video, finds its matching DLC output file(s) (matched by
filename prefix, DLC's own convention) and writes
`<name>_LRcorrected.csv` (or `.xlsx`) with the bodyparts row swapped
per your approved mapping. Coordinate data is untouched — only the
bodypart labels change. These corrected files are what should go into
DLC-Analyst.

## Tests

```bash
pytest
```

# DLC-Mirror — Quickstart Guide

Welcome to **DLC-Mirror**, a small helper tool that preps your videos before
DeepLabCut labeling, and cleans up the output afterwards. This guide walks
through the whole workflow in plain terms — no coding experience required,
just comfort typing a couple of commands into a terminal window.

---

## Why this tool exists

Our DeepLabCut labeling model was trained on horses walking **left to
right** across the frame. If a video you filmed shows the horse walking
**right to left**, the model won't track it well — so before labeling, we
mirror that video, so the horse appears to walk left to right too.

That fix creates a side effect: mirroring the picture also mirrors the
horse. What was the horse's **left** leg is now on the **right** side of the
mirrored frame, and vice versa. DeepLabCut doesn't know the video was
mirrored — it will happily label a mirrored right leg and call it "left."

**DLC-Mirror does two things:**

1. **Mirrors** the right-to-left videos you tell it to mirror (and leaves
   the rest alone), so everything is ready for labeling.
2. **Fixes the labels afterwards** — once DeepLabCut has produced its
   output file for a mirrored video, DLC-Mirror swaps `left` ↔ `right` in
   the column names so the data correctly describes the real horse again.

You always get to double-check step 2 before anything is changed — nothing
is relabeled silently.

---

## What You Need

- A folder of raw videos to label
- Python installed via the same conda environment used for DeepLabCut /
  DLC-Analyst (see [DLC-Analyst's QUICKSTART](../dlc-analyst/QUICKSTART.md)
  if you don't have this set up yet)
- A way to open `.csv` files to review them — Excel works fine

---

## The Interface at a Glance

DLC-Mirror doesn't have a window like DLC-Analyst or DeepLabCut-Display —
you run it by typing short commands into a terminal (Anaconda Prompt on
Windows). That sounds intimidating, but you'll really only ever type three
commands, and this guide gives you the exact text to copy each time.

---

## Step-by-Step Workflow

### 0. Open a terminal and get to the right folder

Open **Anaconda Prompt** (Windows) and activate your DeepLabCut environment,
then move into wherever the `DLC-Mirror` folder is saved on your computer:

```
conda activate deeplabcut
cd "path\to\DLC-Mirror"
```

### 1. Decide which videos need mirroring

Watch your raw videos (or just the first few seconds of each) and note
which ones show the horse walking **right to left**. DLC-Mirror doesn't
detect this for you — you tell it, using a piece of text ("key") that
appears in the filenames of the videos that need mirroring.

**Tip:** it's much easier if you build this into your filenames up front —
e.g. name right-to-left videos `horse042_R2L_trial1.mp4` and left-to-right
ones `horse042_L2R_trial1.mp4`. Then your key is simply `R2L`.

### 2. Mirror the right-to-left videos

Run:

```
python -m dlc_mirror mirror --input "raw_videos" --output "prepped_videos" --key R2L
```

- `--input` — the folder holding your raw videos
- `--output` — a new folder DLC-Mirror will create for you, containing
  every video ready for labeling
- `--key` — the text that identifies which filenames need mirroring (from
  Step 1)

What happens:

- Videos matching the key are mirrored and saved with `_mirrored`
  added to the end of the name, right before the file extension (e.g.
  `horse042_R2L_trial1_mirrored.mp4`) — so the subject ID still leads the
  filename and everything still sorts and searches the way you expect.
- All other videos are copied over unchanged.
- A file called `mirror_manifest.csv` is created in the output folder — this
  is DLC-Mirror's memory of what it mirrored. **Don't delete or rename it**
  — you'll need it again in Step 4.

Now hand the videos in `prepped_videos` off to DeepLabCut for labeling and
analysis, exactly as you normally would.

### 3. Review the proposed left/right label fix

Once DeepLabCut has produced its `.csv` or `.xlsx` output files for your
videos, ask DLC-Mirror to propose the label fix:

```
python -m dlc_mirror relabel propose --dlc-folder "path\to\DLC_output" --mapping-out "mapping.csv"
```

- `--dlc-folder` — the folder containing DeepLabCut's output files
- `--mapping-out` — the review file DLC-Mirror will create for you

Open `mapping.csv` in Excel. Each row is one landmark name from your data:

| bodypart | proposed_new_name | rule | matched |
|---|---|---|---|
| leftFhoof | rightFhoof | prefix | True |
| handlerLfoot | handlerRfoot | embedded | True |
| nostril | nostril | unchanged | False |

- **matched = True** means DLC-Mirror is confident this landmark has a
  side and proposes swapping it.
- **matched = False** means DLC-Mirror couldn't tell whether the landmark
  has a side (e.g. `nostril`, `poll`, `withers` sit on the midline of the
  horse and don't need swapping) — these are listed so you can double-check
  nothing was missed, not because something is wrong.

**Check the table.** If everything looks right, move to Step 4 as-is. If
you spot a mistake — a landmark that should swap but didn't, or shouldn't
have swapped but did — edit that row directly in Excel: change
`proposed_new_name` to the correct name, and set `matched` to `True` (to
apply it) or `False` (to leave it alone). Save the file as `.csv` when
you're done (Excel may ask — choose "Keep Current Format").

### 4. Apply the fix

Once you're happy with `mapping.csv`, run:

```
python -m dlc_mirror relabel apply --dlc-folder "path\to\DLC_output" --mapping "mapping.csv" --output "relabeled"
```

DLC-Mirror finds the DeepLabCut output file(s) matching each mirrored video
(using `mirror_manifest.csv` from Step 2) and writes a corrected copy —
`<original name>_LRcorrected.csv` — into the `relabeled` folder. Nothing
about your original files changes; only the copies in `relabeled` are
touched, and only the landmark names change — the actual coordinate numbers
are untouched.

**These `_LRcorrected` files are the ones to load into DLC-Analyst.** Files
that were never mirrored don't need this step — use DeepLabCut's original
output for those directly.

---

## Tips for Best Results

- **Name your videos with the mirror key in mind.** A consistent naming
  convention (like `_R2L_` / `_L2R_`) makes Step 1 painless and prevents
  mix-ups later.
- **Keep `mirror_manifest.csv` next to your prepped videos.** If you move
  files around, keep the manifest with them, or point `--manifest`
  explicitly at wherever it ended up.
- **Always skim `mapping.csv` before applying it**, even if you trust the
  tool — it takes thirty seconds and it's your safety net against a
  landmark being mislabeled in every stride of every trial.
- **Only mirrored videos need Step 3 and 4.** Videos that were already
  left-to-right go straight from DeepLabCut into DLC-Analyst.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python -m dlc_mirror` says command not found | Make sure you ran `conda activate deeplabcut` and that you're in the `DLC-Mirror` folder (Step 0). |
| No videos got mirrored | Double-check your `--key` actually appears in the filenames you expect — the match is case-insensitive but must be an exact substring. |
| "No DLC output found for mirrored video" warning during `propose` | The DeepLabCut output filename doesn't start with the mirrored video's name. DeepLabCut normally names output files `<video_name><model_details>.csv` — make sure `--dlc-folder` points at the right folder. |
| A landmark I expected to swap shows `matched = False` | Its name doesn't contain a recognizable `left`/`right` pattern. Edit that row in `mapping.csv` by hand (see Step 3) — it will still be applied correctly. |
| I applied the mapping but need to redo it | Just re-run `propose` and `apply` — nothing is modified in place, so it's safe to repeat. |

---

*DLC-Mirror was built to complement [DLC-Analyst](../dlc-analyst) and [DeepLabCut-Display](../DeepLabCut-Display). DeepLabCut is developed by the Mathis Lab: https://github.com/DeepLabCut/DeepLabCut*

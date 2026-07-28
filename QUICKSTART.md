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

> **⚠ If any folder in your path has a space in it, quote the whole path.**
> This trips people up constantly — even the example folder this project
> lives in, `DLC Code Workspace`, has a space in it. Windows folder names
> often do: `My Videos`, `OneDrive - University of Florida`,
> `DLC Code Workspace`, etc.
>
> Every command below shows paths wrapped in double quotes
> (`"path\to\thing"`) — **always keep those quotes**, even when you swap in
> your own path. If you drop them, the terminal reads everything after the
> first space as a separate, unrelated argument, and you'll get a
> confusing "path not found"-style error that doesn't obviously point back
> to the missing quotes.
>
> ✅ `--input "C:\Users\you\Desktop\DLC Code Workspace\raw_videos"`
> ❌ `--input C:\Users\you\Desktop\DLC Code Workspace\raw_videos`
>
> **Tip:** you don't have to type paths by hand — drag the folder from File
> Explorer and drop it into the terminal window; it will paste in
> correctly quoted automatically.

### 0. Open a terminal and get to the right folder

When you download or unzip DLC-Mirror, you'll see **two folders with
almost-identical names**, one inside the other:

```
DLC-Mirror/  (or DLC-Mirror-main/, see note below)
    README.md
    QUICKSTART.md
    requirements.txt
    setup.py
    dlc_mirror/           <- NOT this one (note the underscore, lowercase)
        mirror.py
        relabel.py
        ...
    tests/
```

You always want the **outer** folder — the one that directly contains
`README.md`, `requirements.txt`, and `setup.py`. The inner `dlc_mirror`
folder (lowercase, with an underscore) is just supporting code the tool
reads on its own; you never need to open it or `cd` into it.

> **Note on folder names:** if you got the code by clicking GitHub's green
> **Code → Download ZIP** button (rather than `git clone`), the outer
> folder will be named **`DLC-Mirror-main`**, not `DLC-Mirror` — GitHub
> always appends the branch name for ZIP downloads. That's completely
> normal and doesn't affect anything; just look for the folder containing
> `README.md`, whatever it's called, and use that name in the `cd` command
> below. Feel free to rename the folder to plain `DLC-Mirror` afterward if
> you'd like it to match this guide exactly — that's just a name and won't
> break anything either.

Open **Anaconda Prompt** (Windows) and activate your DeepLabCut environment,
then move into that outer folder (adjust the name if yours ended up as
`DLC-Mirror-main`):

```
conda activate deeplabcut
cd "path\to\DLC-Mirror"
```

**How to check you're in the right place:** type `dir` and press Enter. If
you see `README.md` and `requirements.txt` in the list, you're good. If
instead you see files like `mirror.py` and `relabel.py`, you're one folder
too deep — run `cd ..` to step back out.

**One-time setup:** the very first time you use DLC-Mirror in a given conda
environment, install it with:

```
pip install .
```

(You only need to do this once per environment — not every time you open a
terminal.) If you ever see the error `No module named dlc_mirror`, it means
either this install step hasn't been run yet in the environment you're
using, or you're in a different conda environment than the one you
installed into — re-run `conda activate deeplabcut` and `pip install .` to
fix it.

### 1. Decide which videos need mirroring

Watch your raw videos (or just the first few seconds of each) and note
which ones show the horse walking **right to left**. DLC-Mirror doesn't
detect this for you — you tell it, using a piece of text ("key") that
appears in the filenames of the videos that need mirroring.

**Tip:** it's much easier if you build this into your filenames up front —
e.g. name right-to-left videos `horse042_R2L_trial1.mp4` and left-to-right
ones `horse042_L2R_trial1.mp4`. Then your key is simply `R2L`.

**If every video in the folder needs mirroring** (e.g. you're processing a
batch that's all right-to-left), you can skip the key entirely — see Step 2.

### 2. Mirror the right-to-left videos

Run:

```
python -m dlc_mirror mirror --input "raw_videos" --output "prepped_videos" --key R2L
```

- `--input` — the folder holding your raw videos
- `--output` — a new folder DLC-Mirror will create for you, containing
  every video ready for labeling
- `--key` — the text that identifies which filenames need mirroring (from
  Step 1). **Leave this out entirely** if every video in the folder needs
  mirroring — then all of them will be mirrored, none copied through as-is.

What happens:

- Videos matching the key are mirrored and saved with `_mirrored`
  added to the end of the name, right before the file extension (e.g.
  `horse042_R2L_trial1_mirrored.mp4`) — so the subject ID still leads the
  filename and everything still sorts and searches the way you expect.
- All other videos are copied over unchanged.
- A file called `mirror_manifest.csv` is created in the output folder — this
  is DLC-Mirror's memory of what it mirrored. **Don't delete or rename it**
  — you'll need it again in Steps 3 and 4.

Now hand the videos in `prepped_videos` off to DeepLabCut for labeling and
analysis, exactly as you normally would.

> **Important — keep the manifest with the videos.** If you upload the
> videos elsewhere for labeling (e.g. to a cluster like HiPerGator) and
> then download the DLC output back down, bring `mirror_manifest.csv`
> along too and keep it in that same downloaded folder. Steps 3 and 4 both
> need to read it, and by default they look for `mirror_manifest.csv` right
> next to wherever you run the command — if it ended up somewhere else,
> you'll need to point `--manifest` at it explicitly.

### 3. Review the proposed left/right label fix

Once DeepLabCut has produced its `.csv` or `.xlsx` output files for your
videos, ask DLC-Mirror to propose the label fix:

```
python -m dlc_mirror relabel propose --dlc-folder "path\to\DLC_output"
```

- `--dlc-folder` — the folder containing DeepLabCut's output files. By
  default, DLC-Mirror looks for `mirror_manifest.csv` right inside this
  folder, and writes `mapping.csv` there too — so as long as you kept the
  manifest with the videos (see the note above), you don't need to specify
  anything else. If you ever need to point at a manifest or mapping file
  living somewhere else, add `--manifest "path\to\mirror_manifest.csv"` or
  `--mapping-out "path\to\mapping.csv"`.

Open `mapping.csv` (now sitting inside your DLC output folder) in Excel.
Each row is one landmark name from your data:

| bodypart | proposed_new_name | rule | matched |
|---|---|---|---|
| leftFhoof | LRcorrected_rightFhoof | prefix | True |
| handlerLfoot | LRcorrected_handlerRfoot | embedded | True |
| nostril | nostril | unchanged | False |

- **matched = True** means DLC-Mirror is confident this landmark has a
  side and proposes swapping it. Notice every swapped name is stamped with
  `LRcorrected_` at the front — that's on purpose, so a corrected column
  stands out from a column that was already `right` and never touched. It's
  a built-in changelog: anyone looking at the final spreadsheet can tell
  exactly which landmarks were flipped back.
- **matched = False** means DLC-Mirror couldn't tell whether the landmark
  has a side (e.g. `nostril`, `poll`, `withers` sit on the midline of the
  horse and don't need swapping) — these are listed so you can double-check
  nothing was missed, not because something is wrong. Unmatched names are
  never tagged.

**Check the table.** If everything looks right, move to Step 4 as-is. If
you spot a mistake — a landmark that should swap but didn't, or shouldn't
have swapped but did — edit that row directly in Excel: change
`proposed_new_name` to the correct name, and set `matched` to `True` (to
apply it) or `False` (to leave it alone). Save the file as `.csv` when
you're done (Excel may ask — choose "Keep Current Format").

### 4. Apply the fix

Once you're happy with `mapping.csv`, run:

```
python -m dlc_mirror relabel apply --dlc-folder "path\to\DLC_output" --mapping "mapping.csv"
```

DLC-Mirror finds the DeepLabCut output file(s) matching each mirrored video
(using `mirror_manifest.csv` from Step 2) and writes a corrected copy —
`<original name>_LRcorrected.csv` — **right back into that same DLC output
folder**, alongside the originals, so everything for a given video ends up
in one place. Nothing about your original files changes; only the new
`_LRcorrected` copies are added, and only the landmark names change — the
actual coordinate numbers are untouched. (If you'd rather send the
corrected files somewhere else instead, add `--output "path\to\somewhere"`.)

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

## What Normal Output Looks Like

DLC-Mirror prints as it works, so you can tell it's running rather than
wondering if it's stuck. Mirroring a folder looks like this:

```
Looking for videos in raw_videos ...
[1/3] Mirroring horse042_R2L_trial1.mp4 -> horse042_R2L_trial1_mirrored.mp4 ...
    ...100/450 frames (22%)
    ...200/450 frames (44%)
    ...300/450 frames (67%)
    ...400/450 frames (89%)
[2/3] Copying horse043_L2R_trial1.mp4 (no mirror needed) ...
[3/3] Mirroring horse044_R2L_trial1.mp4 -> horse044_R2L_trial1_mirrored.mp4 ...
    ...100/380 frames (26%)
    ...
Processed 3 video(s): 2 mirrored, 1 copied unchanged.
Manifest written to prepped_videos\mirror_manifest.csv
```

If a run fails, it now always prints a line starting with `Error:` and the
terminal returns to a plain prompt — it should never look like it's just
sitting there doing nothing. If you ever see the cursor blink with no
`Error:` line and no progress for several minutes on a very large or
high-resolution video, that one file may just be slow — but any missing
folder, empty folder, or missing file is now reported immediately.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python -m dlc_mirror` says command not found | Make sure you ran `conda activate deeplabcut` and that you're in the `DLC-Mirror` folder (Step 0). |
| `No module named dlc_mirror` | The one-time `pip install .` (Step 0) hasn't been run in this conda environment yet, or you're in a different environment than the one you installed into. Run `conda activate deeplabcut` then `pip install .` from the outer DLC-Mirror folder (the one with `setup.py` in it). |
| My folder is named `DLC-Mirror-main`, not `DLC-Mirror` | Normal — that's what GitHub's "Download ZIP" button produces (see the note in Step 0). It works exactly the same; just use that folder's actual name in your `cd` command. |
| `Error: Input folder does not exist` (but the folder is definitely there) | Almost always a missing quote around a path with a space in it (e.g. `DLC Code Workspace`, `My Videos`). Re-run the command with the whole path wrapped in double quotes — see the warning at the top of this section. |
| `Error: Input folder does not exist` | Double-check the path you passed to `--input` — copy it from File Explorer's address bar to be safe, and keep it in double quotes. |
| `Error: No video files found in ...` | DLC-Mirror looked in that folder for `.mp4`, `.avi`, `.mov`, `.mkv`, or `.wmv` files and found none — check you pointed `--input` at the folder that actually contains the videos, not a parent folder. |
| No videos got mirrored (but no error either) | Double-check your `--key` actually appears in the filenames you expect — the match is case-insensitive but must be an exact substring. Omit `--key` entirely to mirror everything in the folder. |
| `Error: Manifest not found` during `propose` or `apply` | You're not pointing `--manifest` at the `mirror_manifest.csv` that Step 2 created — pass `--manifest path\to\mirror_manifest.csv` explicitly. |
| `Error: DLC output folder does not exist` | Check the path you passed to `--dlc-folder`. |
| "No DLC output found for mirrored video" warning during `propose` | The DeepLabCut output filename doesn't start with the mirrored video's name. DeepLabCut normally names output files `<video_name><model_details>.csv` — make sure `--dlc-folder` points at the right folder. |
| `Error: Mapping file not found` during `apply` | Run `propose` first (Step 3) to generate `mapping.csv`, or check the path you passed to `--mapping`. |
| A landmark I expected to swap shows `matched = False` | Its name doesn't contain a recognizable `left`/`right` pattern. Edit that row in `mapping.csv` by hand (see Step 3) — it will still be applied correctly. |
| I applied the mapping but need to redo it | Just re-run `propose` and `apply` — nothing is modified in place, so it's safe to repeat. |

---

*DLC-Mirror was built to complement [DLC-Analyst](../dlc-analyst) and [DeepLabCut-Display](../DeepLabCut-Display). DeepLabCut is developed by the Mathis Lab: https://github.com/DeepLabCut/DeepLabCut*

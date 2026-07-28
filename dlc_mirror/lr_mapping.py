"""
lr_mapping.py

Proposes left/right-swapped bodypart names for DeepLabCut output columns,
for use after a video was mirrored before labeling. A video shot
travelling right-to-left gets mirrored horizontally so it matches the
left-to-right labeling model; DLC's "left"/"right" landmark calls on the
mirrored footage are therefore anatomically backwards and need to be swapped
back before the file is trusted downstream (e.g. in DLC-Analyst).

Three independent rules are tried, in order, for each bodypart name. The
first rule that matches wins:

  1. prefix    - name starts with "left" or "right" (case-insensitive),
                 e.g. "leftFhoof" -> "rightFhoof", "righthock" -> "lefthock".
  2. code      - a bounded 2-letter limb code LF/LH/RF/RH anywhere in the
                 name (not part of a longer run of letters),
                 e.g. "LF_hoof" -> "RF_hoof".
  3. embedded  - a single capital L or R sitting between two lowercase runs,
                 i.e. glued onto a preceding word and followed by another,
                 e.g. "handlerLfoot" -> "handlerRfoot".

Names that match none of the rules (e.g. "nostril", "poll", "withers") are
left unchanged and reported separately so nothing is silently mismapped.

Every matched (swapped) name is tagged with a fixed "LRcorrected_" prefix —
e.g. "leftFhoof" -> "LRcorrected_rightFhoof" — so a corrected column is
visibly distinguishable, at a glance, from a column that was already
"right" and never touched. It's an audit trail baked directly into the
exported name, matching the "_LRcorrected" suffix already used on the
corrected file itself. Unmatched (unchanged) names are never tagged.

This module never writes files — it only proposes a mapping for a human to
review before dlc_mirror.relabel applies it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

TAG = "LRcorrected_"

_PREFIX_RE = re.compile(r"^(left|right)", re.IGNORECASE)

# Bounded so "RLHF" or "shoulder" don't false-positive: the code must not be
# glued to another letter on either side.
_CODE_RE = re.compile(r"(?<![A-Za-z])(LF|LH|RF|RH)(?![A-Za-z])", re.IGNORECASE)

# A single capital L/R glued between two lowercase runs, e.g. "handlerLfoot".
_EMBEDDED_RE = re.compile(r"(?<=[a-z])([LR])(?=[a-z])")

_OPPOSITE_WORD = {"left": "right", "right": "left"}
_OPPOSITE_CODE = {"LF": "RF", "RF": "LF", "LH": "RH", "RH": "LH"}
_OPPOSITE_LETTER = {"L": "R", "R": "L"}


@dataclass
class MappingRow:
    bodypart: str
    proposed_new_name: str
    rule: str          # "prefix" | "code" | "embedded" | "unchanged"
    matched: bool


def _match_case(sample: str, replacement: str) -> str:
    if sample.isupper():
        return replacement.upper()
    if sample.islower():
        return replacement.lower()
    if sample[0].isupper():
        return replacement.capitalize()
    return replacement


def _try_prefix(name: str) -> str | None:
    m = _PREFIX_RE.match(name)
    if not m:
        return None
    old = m.group(1)
    new = _match_case(old, _OPPOSITE_WORD[old.lower()])
    return new + name[len(old):]


def _try_code(name: str) -> str | None:
    m = _CODE_RE.search(name)
    if not m:
        return None
    old = m.group(1)
    new = _match_case(old, _OPPOSITE_CODE[old.upper()])
    return name[: m.start()] + new + name[m.end():]


def _try_embedded(name: str) -> str | None:
    m = _EMBEDDED_RE.search(name)
    if not m:
        return None
    old = m.group(1)
    new = _OPPOSITE_LETTER[old.upper()]
    return name[: m.start()] + new + name[m.end():]


def _core_swap(name: str) -> tuple[str, str] | None:
    """Return (swapped_name, rule) from the first matching rule, untagged."""
    for rule, fn in (("prefix", _try_prefix), ("code", _try_code), ("embedded", _try_embedded)):
        new_name = fn(name)
        if new_name is not None:
            return new_name, rule
    return None


def propose_one(bodypart: str) -> MappingRow:
    """Propose a swapped name for a single bodypart, trying each rule in order."""
    result = _core_swap(bodypart)
    if result is None:
        return MappingRow(bodypart, bodypart, "unchanged", False)
    new_name, rule = result
    return MappingRow(bodypart, TAG + new_name, rule, True)


def propose_mapping(bodyparts: list[str]) -> list[MappingRow]:
    """
    Propose a left/right swap for each unique bodypart name, preserving
    first-seen order. Returns one MappingRow per unique bodypart.
    """
    seen: dict[str, MappingRow] = {}
    for bp in bodyparts:
        if bp not in seen:
            seen[bp] = propose_one(bp)
    return list(seen.values())


def mapping_dict(rows: list[MappingRow]) -> dict[str, str]:
    """Collapse approved rows into {old_name: new_name}, matched rows only."""
    return {r.bodypart: r.proposed_new_name for r in rows if r.matched}

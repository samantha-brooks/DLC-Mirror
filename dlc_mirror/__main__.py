"""
Entry point for `python -m dlc_mirror <command> ...`.

Commands:
  flip              Mirror-flip right-to-left videos, write flip_manifest.csv.
  relabel propose   Propose a left/right bodypart mapping.csv for review.
  relabel apply     Apply a reviewed mapping.csv to the matching DLC files.
"""

from __future__ import annotations

import sys

from dlc_mirror import flip, relabel


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("flip", "relabel"):
        print(__doc__)
        sys.exit(1)

    command = sys.argv.pop(1)
    if command == "flip":
        flip.main()
    elif command == "relabel":
        relabel.main()


if __name__ == "__main__":
    main()

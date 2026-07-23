"""
Entry point for `python -m dlc_mirror <command> ...`.

Commands:
  mirror            Mirror right-to-left videos, write mirror_manifest.csv.
  relabel propose   Propose a left/right bodypart mapping.csv for review.
  relabel apply     Apply a reviewed mapping.csv to the matching DLC files.
"""

from __future__ import annotations

import sys

from dlc_mirror import mirror, relabel


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("mirror", "relabel"):
        print(__doc__)
        sys.exit(1)

    command = sys.argv.pop(1)
    if command == "mirror":
        mirror.main()
    elif command == "relabel":
        relabel.main()


if __name__ == "__main__":
    main()

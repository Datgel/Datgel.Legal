#!/usr/bin/env python3
"""Is a product repo's pin of Datgel.Legal the suite's current main? (ZR-2555)

    python <suite>/pin_status.py <submodule-path>        # run from the product repo root

Compares the gitlink the product repo RECORDS for the submodule (HEAD's tree, not
whatever happens to be checked out) with refs/heads/main on the submodule's remote.

Exit codes and the shape of the answer follow Zen Reader's CI convention -- a measured
defect fails, "could not ask" does not:

  0  CURRENT       the pin is main's tip
  1  STALE         measured: the pin is not main's tip (behind, or a commit main lacks)
  0  INCONCLUSIVE  the remote could not be asked (no network, no key); a ::warning::
                   says so. This is NOT a pass, and the log says that too.

A stale pin means this product renders its legal pages from an older clause set than
every other product -- exactly the drift the shared repo exists to stop. Fix:

    git -C <submodule-path> fetch origin main && git -C <submodule-path> checkout origin/main
    python <submodule-path>/build.py <product-dir>        # re-render
    git add <submodule-path> <rendered pages>
"""
from __future__ import annotations

import subprocess
import sys


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    path = sys.argv[1].rstrip("/")
    entry = git("ls-tree", "HEAD", path).split()
    if len(entry) < 3 or entry[1] != "commit":
        print(f"::error::{path} is not a submodule in HEAD (ls-tree: {entry!r})")
        return 1
    pinned = entry[2]
    try:
        out = subprocess.run(["git", "-C", path, "ls-remote", "origin", "refs/heads/main"],
                             check=True, capture_output=True, text=True, timeout=60).stdout.split()
        main_sha = out[0] if out else ""
    except Exception as e:  # noqa: BLE001 -- every way of not getting an answer is the same answer
        main_sha = ""
        why = getattr(e, "stderr", "") or str(e)
        print(f"ls-remote failed: {why.strip()[:300]}")
    if not main_sha:
        print(f"::warning::Datgel.Legal pin check INCONCLUSIVE: could not read main from "
              f"{path}'s remote. This is NOT a pass; pinned {pinned[:12]}.")
        return 0
    if pinned == main_sha:
        print(f"CURRENT: {path} pins Datgel.Legal main ({pinned[:12]}).")
        return 0
    print(f"::error::STALE: {path} pins {pinned[:12]} but Datgel.Legal main is {main_sha[:12]}. "
          f"Bump the submodule to main and re-render the legal pages (see pin_status.py).")
    return 1


if __name__ == "__main__":
    sys.exit(main())

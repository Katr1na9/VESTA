from __future__ import annotations

import argparse
import sys
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from vesta_pids_hi4f_fx1_r1.driver import build, finalize


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["build", "finalize"], required=True)
    parser.add_argument("--a1-passed", type=int, default=0)
    parser.add_argument("--authorized-passed", type=int, default=0)
    args = parser.parse_args()
    if args.mode == "build":
        build()
    else:
        finalize(args.a1_passed, args.authorized_passed)


if __name__ == "__main__":
    main()

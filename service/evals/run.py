#!/usr/bin/env python3
"""CLI wrapper for the eval harness: python evals/run.py [--mode fake|live] [--json out.json]."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sia_service.evals import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())

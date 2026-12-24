"""Run the bundled Open Tutor CLI from a checkout."""

import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    path = (
        Path(__file__).resolve().parent / ".agents/skills/open-tutor/scripts/teach.py"
    )
    runpy.run_path(str(path), run_name="__main__")

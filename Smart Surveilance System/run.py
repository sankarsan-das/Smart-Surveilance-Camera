"""Root-level launcher for Smart Surveillance System."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from surveillance.main import main

if __name__ == "__main__":
    raise SystemExit(main())

"""Source launcher kept for existing Windows startup entries and packaging."""
from pathlib import Path
import sys

if __name__ == "__main__":
    if not getattr(sys, "frozen", False):
        sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

    from jarvis.__main__ import main

    sys.exit(main())

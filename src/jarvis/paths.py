"""Resource paths shared by source runs and PyInstaller builds."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT)) / "assets"
SOURCE_ENTRY = PROJECT_ROOT / "jarvis_gui.py"

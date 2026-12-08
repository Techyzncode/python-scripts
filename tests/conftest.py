# pytest loads this file automatically before running tests.
# We add the scripts/ folder to Python's import path so tests can do
# `import uptime_monitor` exactly like the scripts are written.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

"""Run the rendering owner's saved-popup recovery regression."""
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from dev_paths import checkout

runpy.run_path(str(checkout('renderview') / 'tests/saved_settings_cleanup.py'), run_name='__main__')

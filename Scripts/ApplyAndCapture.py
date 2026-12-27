"""Apply the current lit arena pass and capture one presentation preview."""
import os
import runpy

script_dir = os.path.dirname(__file__)
runpy.run_path(os.path.join(script_dir, "ApplyArenaVisuals.py"), run_name="__main__")
runpy.run_path(os.path.join(script_dir, "CaptureArenaPreview.py"), run_name="__main__")

"""Run the saved arena and visual-state checks in one UE command session."""
import os
import runpy

script_dir = os.path.dirname(__file__)
for filename in ("ValidatePlayableArena.py", "ValidateVisualState.py"):
    runpy.run_path(os.path.join(script_dir, filename), run_name="__main__")

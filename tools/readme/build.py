"""Regenerate every animated SVG in assets/ used by the profile README."""
import runpy
import os

HERE = os.path.dirname(os.path.abspath(__file__))

for script in ("hero_ascii.py", "stack_ascii.py", "projects_ascii.py"):
    runpy.run_path(os.path.join(HERE, script), run_name="__main__")

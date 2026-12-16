"""Regenerate every animated SVG in assets/ used by the profile README."""
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))

for script in ("hero_dense.py", "focus.py", "skills.py", "projects_dense.py", "city.py"):   # city.py needs network
    runpy.run_path(os.path.join(HERE, script), run_name="__main__")

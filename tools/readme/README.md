# README animation generators

Python scripts that write the animated SVGs in `assets/` used by the profile README.
Standard library only, Python 3.8+.

```sh
python tools/readme/build.py
```

| Script | Writes |
| --- | --- |
| `hero_dense.py` | `weld-cell-hero.svg`: a ceiling arm welds DOMINIC while a floor arm spray-paints the signature |
| `focus.py` | `focus.svg`: the current-focus panel, six modules with pictograms and status lamps |
| `skills.py` | `skills.svg`: every tool logo as coloured dense ASCII, one row per category |
| `projects_dense.py` | `project-housing.svg`, `project-traffic.svg` |
| `city.py` | `city.svg`: the last year of contributions as an isometric 3D city (vector blocks, not ASCII) (needs network; refreshed daily by `.github/workflows/city.yml`) |

Shared helpers: `dense.py` (the shading model: signed-distance shapes lit from the top left, mapped to the
character ramp ` .,:-=+*#%@` and a few colour tiers), `asc.py` (discrete frame timing) and `common.py`
(palette, `svg_open`, the `Track` keyframe helper, `write`).

## Common edits

- **Tools in the skills image:** edit `ROWS` in `icons.py` and add the devicon SVG to `icons/`. Then
  re-sample the logos: run `python -m http.server` from the repo root, open
  `http://localhost:8000/tools/readme/raster.html`, run `await rasterize()` in the browser console, and save
  the result over `icons_grid.json`. Also add the new name to `icons/index.json`.
- **Project cards:** titles, tags and descriptions are in `projects_dense.py`.
- **Current focus:** the six entries are `ITEMS` at the top of `focus.py`.
- **Hero text:** `NAME` and `SIG` near the top of `hero_dense.py`. New letters need glyphs in `FONT5`
  (name) or `FONT7` (signature).

GitHub renders these through `<img>`, so they use only CSS and SMIL animation: no scripts, web fonts or
external images. Each SVG shows a static final frame when the viewer prefers reduced motion.

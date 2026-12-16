# README animation generators

Python scripts that write the animated SVGs in `assets/` used by the profile README.
Standard library only, Python 3.8+.

```sh
python tools/readme/build.py
```

| Script | Writes |
| --- | --- |
| `hero_ascii.py` | `weld-cell-hero.svg`: the character-drawn arm welding DOMINIC and the signature |
| `stack_ascii.py` | `stack-*.svg`: logo tiles sliding along an ASCII belt |
| `projects_ascii.py` | `project-housing.svg`, `project-traffic.svg` |

Shared helpers: `common.py` (palette, `svg_open`, the `Track` keyframe helper, `write`) and
`asc.py` (the monospace cell grid and text-run rendering).

## Common edits

- **Tools in the stack rows:** edit `ROWS` in `icons.py`. Add the matching devicon SVG to `icons/`
  (for example `icons/rust-original.svg` from devicon).
- **Project cards:** the titles, tags and descriptions are at the bottom of `projects_ascii.py`.
- **Hero text:** the name letters and the signature line are near the top of `hero_ascii.py`.

GitHub renders these through `<img>`, so they use only CSS and SMIL animation: no scripts, web fonts or
external images. Each SVG shows a static final frame when the viewer prefers reduced motion.

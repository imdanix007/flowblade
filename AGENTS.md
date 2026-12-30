---
description: Flowblade project overview, entry point, tech stack, and key source directories
---

# Flowblade Project Guidelines

- **Entry point**: The executable is located at `flowblade-trunk/flowblade` (can be run directly via `./flowblade-trunk/flowblade` for fast testing without reinstalling).
- **Tech stack**: Python 3, PyGObject (GTK3), and MLT (`python3-mlt`).
- **Key directories and files** inside `flowblade-trunk/Flowblade/`:
  - `res/filters/` & `src/mlt/mltfilters.py` — XML definitions and Python wrappers for MLT/frei0r video and audio filters.
  - `res/mediaplugins/` — Scriptable media generators (animated titles, backgrounds).
  - `src/tools/` — Standalone tools like the Titler (`titler.py`), G'MIC tool (`gmic.py`), and Batch Render (`batchrendering.py`).
  - `src/window/editorwindow.py`, `src/widgets/tlinewidgets.py`, & `src/corelogic/menuactions.py` — Main GTK3 UI, timeline rendering, and keyboard shortcuts.

# Working in this repository

- To make or change a video, use the `explainer-video` skill in `.claude/skills/`.
- Setup: `bash .claude/skills/explainer-video/scripts/setup.sh`, then `source ~/.venvs/explainer/bin/activate`.
- New videos go in `videos/<name>` (`explainer new videos/<name>`); `videos/` is yours, `examples/` is the reference.
- After changing the engine: `python -m pytest`, then `explainer check --project examples/gallery` and look at the contact sheets.
- `src/explainer/build.py` hashes the engine's own source, so changing the engine redraws all scenes. Do not edit it while a render runs.
- Do not copy code from `3b1b/videos` (CC BY-NC-SA). See `CREDITS.md`.
- `build/` folders, voices and rendered videos are never committed.

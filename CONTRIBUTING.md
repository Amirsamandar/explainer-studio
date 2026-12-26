# Contributing

Bug reports, new components, simulations and example videos are all welcome. For anything large, open an issue first.

## Set up

```bash
bash .claude/skills/explainer-video/scripts/setup.sh
source ~/.venvs/explainer/bin/activate
```

## Before a pull request

```bash
ruff check .
python -m pytest                                   # add -m "not slow" to skip rendering
explainer check --silent --project examples/gallery
```

Then look at the contact sheets in `examples/gallery/build/check/`. The checks cannot tell whether a figure is ugly.

## What makes a change easy to accept

- **A new component** comes with a scene in `examples/gallery` and a line in the [component reference](.claude/skills/explainer-video/references/components.md), so that people and assistants can find it.
- **A new simulation** comes with a test against an exact or independently known result. A video must not animate wrong physics.
- **An example video** passes `explainer check` without errors, cites its sources on screen, and does not commit rendered files.

## Licences

Do not add code from [3b1b/videos](https://github.com/3b1b/videos). It is CC BY-NC-SA, which would change the terms of this whole repository. Code from [3b1b/manim](https://github.com/3b1b/manim) and [ytdeepia/DDPM](https://github.com/ytdeepia/DDPM) is MIT and fine; record it in [CREDITS.md](CREDITS.md).

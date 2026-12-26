# Explainer Studio

Long, narrated science videos from code: equations, derivations, plots, live simulations, code walkthroughs and voice, from physics to machine learning. Built so that an AI assistant can do most of the work and check its own results.

It turns the code behind Deepia's [DDPM video](https://github.com/ytdeepia/DDPM) into a reusable engine, adds effects ported from 3Blue1Brown's [ManimGL](https://github.com/3b1b/manim), and supplies what the original left out: the voice, the timing and the pipeline for videos of 10 minutes and more. See [CREDITS.md](CREDITS.md).

**Proof that it works:** [`examples/magnets-to-attention`](examples/magnets-to-attention) is a complete 11½-minute video, *How Magnets Learned to Remember*, from the Ising model through Hopfield networks to transformer attention. Every experiment in it is really computed.

## Install

```bash
git clone <this repo> && cd explainer-studio
bash .claude/skills/explainer-video/scripts/setup.sh
source ~/.venvs/explainer/bin/activate
```

The script installs ffmpeg, LaTeX and Pango (Ubuntu/Debian, or Homebrew on macOS), the Python package, and the 190 MB voice model. No GPU, account or API key is needed. `explainer doctor` tells you what is missing.

## Make a video

**With Claude.** Open this folder in Claude Code and ask: *"Make a 12-minute video on the renormalisation group for physics undergraduates."* The skill in `.claude/skills/explainer-video` is picked up by itself. To use it elsewhere, run `python tools/build_skill.py` and install `dist/explainer-video.skill`; the engine is packed inside.

**By hand.**

```bash
explainer new my-topic && cd my-topic
explainer check               # seconds per scene: stills, layout problems, exact timing
explainer render -q draft     # 480p, whole video
explainer render              # 1080p30; also: -q high60, -q 4k
```

A scene looks like this. `[[flip]]` ties an animation to a spoken word:

```python
from common import *

class Descent(ExplainerScene):
    def construct(self):
        with self.say("Flip one spin, [[flip]] and the energy can only go down.") as v:
            self.play(FadeIn(spins))
            v.at("flip")
            self.play(Write(eq(r"\Delta E = -2\,|h_i| \le 0")))
```

You get an `.mp4` with chapters and subtitles, an `.srt`, and a chapter list for YouTube.

## Why it holds up at length

| Problem in long videos | What happens here |
|---|---|
| Voice and picture drift apart | Everything is timed from the frame count of the finished clips. A test plays 40 clicks through joined scenes and requires each within 30 ms. |
| Animations miss the word they belong to | Word times come from the voice model's own phoneme timing. |
| One change means rendering all over | One clip per scene; only changed scenes are drawn, only changed lines are spoken. |
| Layout mistakes surface after an hour of rendering | `explainer check` finds overlaps, text off screen or crossed by lines, late cues, black screens and dead air, and makes a contact sheet to look at. |
| The narration claims something untrue | Simulations are tested against exact results (Onsager, Ornstein-Uhlenbeck, energy conservation), and scenes can `assert` what the voice says. |

## Contents

```
src/explainer/     the engine: scene, voice, equations, charts, diagrams, effects, sim, lint, build, cli
examples/gallery   every component in two minutes
examples/magnets-to-attention   the full example video
.claude/skills/explainer-video  the skill: workflow, story and style guide, component reference
tests/             python -m pytest   (add -m "not slow" to skip rendering)
```

## Voices

The default, Kokoro, is free and runs offline. Switch in `video.yaml` to ElevenLabs, to your own recordings (`explainer script` prints the lines to read), or to any program that writes a wav file. ElevenLabs support is written to their documented interface and tested against a stand-in, not yet against the live service.

## Limits

- Drawing is on the CPU: 1080p takes about as long as the video on two cores, 3D scenes about five times longer.
- There is no live preview window; `check` and `strip` take its place.
- Tested on Linux with Python 3.12 and Manim 0.22. macOS should work; Windows needs WSL.

MIT licence.

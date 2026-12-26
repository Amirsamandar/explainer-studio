# Explainer Studio

[![tests](https://github.com/Amirsamandar/explainer-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Amirsamandar/explainer-studio/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

**Make long, narrated science videos from code**, from physics to machine learning: equations, derivations, plots, live simulations, code walkthroughs, voice, captions and chapters. Designed so that an AI assistant can do most of the work and check its own results.

![Scenes from the example video](docs/media/demo.gif)

*From [How Magnets Learned to Remember](examples/magnets-to-attention), an 11½-minute example video made entirely with this repository: the Ising model, Hopfield networks, and transformer attention. Every experiment in it is computed, not drawn.* The finished video is under [Releases](https://github.com/Amirsamandar/explainer-studio/releases).

## How it works

You write scenes with [Manim](https://www.manim.community). Narration sits next to the animation it belongs to, and `[[marks]]` tie an animation to a spoken word:

```python
from common import *

class Descent(ExplainerScene):
    def construct(self):
        spins = Field(np.random.default_rng(0).choice([-1, 1], (16, 16)), height=4, cmap="spins")
        law = eq(r"\Delta E = -2\,|h_i| \le 0").next_to(spins, DOWN)
        with self.say("Flip one spin, [[law]] and the energy can only go down.") as v:
            self.play(FadeIn(spins))
            v.at("law")                  # waits for the word
            self.play(Write(law))
```

The engine speaks the text, times the animation, checks the layout, renders scenes in parallel and joins them into one video.

## Install

```bash
git clone https://github.com/Amirsamandar/explainer-studio.git
cd explainer-studio
bash .claude/skills/explainer-video/scripts/setup.sh
source ~/.venvs/explainer/bin/activate
```

The script installs ffmpeg, LaTeX and Pango (with apt or Homebrew), the Python package, and a 190 MB voice model. No GPU, account or API key is needed. Run `explainer doctor` if something seems missing.

## Make a video

### With an AI assistant

Open this folder in Claude Code and ask, for example:

> Make a 12-minute video on the renormalisation group for physics undergraduates.

The [skill](.claude/skills/explainer-video/SKILL.md) in this repository loads by itself. It has the assistant agree on a scene plan with you, write the scenes, run the checks, look at the frames, and render. To use it outside this folder, run `python tools/build_skill.py` and install `dist/explainer-video.skill`; the engine is packed inside.

### By hand

```bash
explainer new videos/my-topic && cd videos/my-topic
explainer check               # seconds per scene: stills, layout problems, exact timing
explainer render -q draft     # 480p, to judge the motion
explainer render              # 1080p30; also -q high60 and -q 4k
```

The result is an `.mp4` with chapters and subtitles, an `.srt`, and a chapter list to paste into a YouTube description.

| Command | What it does |
|---|---|
| `explainer new NAME` | start a video from a small working template |
| `explainer check [SCENES]` | report layout and timing problems, make contact sheets |
| `explainer render [SCENES]` | render what changed and build the video |
| `explainer say "TEXT"` | show how the voice will pronounce something |
| `explainer script` | export the narration, to proofread or to record yourself |
| `explainer strip VIDEO` | evenly spaced frames of a video in one picture |
| `explainer doctor` | check the installation |

## Components

![Twelve components](docs/media/components.png)

All of these are used in [`examples/gallery`](examples/gallery) and described in the [component reference](.claude/skills/explainer-video/references/components.md). The [story and style guide](.claude/skills/explainer-video/references/story-and-style.md) is about teaching rather than code, and is worth reading even if you never use the engine.

## Why it holds up at length

| Problem in long videos | What happens here |
|---|---|
| Voice and picture drift apart | Everything is timed from the frame count of the finished clips. A test plays 40 clicks through joined scenes and requires each within 30 ms. |
| Animations miss the word they belong to | Word times come from the voice model's own phoneme timing. |
| One change means rendering everything again | Each scene is its own clip. Only changed scenes are drawn and only changed lines are spoken. |
| Layout mistakes surface after a long render | `explainer check` finds text that overlaps, leaves the frame or is crossed by a line, late cues, black screens and dead air. |
| The narration claims something untrue | Simulations are tested against exact results (Onsager, Ornstein-Uhlenbeck, energy conservation), and scenes can `assert` what the voice says. |

## Voices

The default voice, Kokoro, is free and runs offline. In `video.yaml` you can switch to ElevenLabs, to your own recordings, or to any program that writes a wav file. See the [voice guide](.claude/skills/explainer-video/references/voice.md).

## Limits

- Rendering is on the CPU. On two cores, 1080p takes roughly as long as the video lasts, and 3D scenes about five times longer.
- There is no live preview window; `check` and `strip` take its place.
- Tested on Linux with Python 3.11 to 3.13 and Manim 0.22. macOS should work but is untested. On Windows, use WSL.
- ElevenLabs support follows their documented interface and is tested against a stand-in, not yet against the live service.

## Credits

The figures and visual language are adapted from the code of [Deepia's DDPM video](https://github.com/ytdeepia/DDPM) (MIT), and several effects are ported from [3Blue1Brown's ManimGL](https://github.com/3b1b/manim) (MIT). This project is not affiliated with either. [CREDITS.md](CREDITS.md) lists what came from where. The code and the example video were written with the help of Claude.

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT licence](LICENSE).

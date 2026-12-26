---
name: explainer-video
description: Make long (10 to 30 minute), narrated, code-animated science videos in the style of 3Blue1Brown and Deepia, with synced voice, equations, derivations, plots, live simulations, code walkthroughs, captions and chapters, using the Explainer Studio engine (Manim). Use it whenever the user wants an educational or explainer video, a Manim animation, a video lesson on physics, maths, statistics or machine learning, a video version of a paper, lecture or derivation, or wants to change, extend, re-voice or re-render one. Also for a single animated scene or a short clip of a concept.
---

# Explainer video

Turn a topic into a finished narrated video, entirely from code. The engine handles what goes wrong in long videos: voice sync, layout mistakes nobody saw, slow re-renders, drifting sound. Your job is the teaching: what to say, in what order, and what the viewer sees while hearing it.

## Setup

In a clone of the `explainer-studio` repo, or anywhere else, run once per machine or sandbox:

```bash
bash scripts/setup.sh        # from this skill's folder; finds or installs the engine, then runs `explainer doctor`
```

It prints how to activate the environment. The voice model (190 MB) comes from GitHub releases; everything else from PyPI and apt.

## Workflow

### 1. Agree on the story before writing code

Rendering is cheap and rewriting is not. Unless the user already gave this, settle: who is watching and what they already know, the one question the video answers, length, voice. Then show a **scene plan** as a table with one row per scene: what the viewer learns, what is on screen, the simulation or derivation if any, rough length. Let the user react to it. If nobody is there to answer, pick sensible defaults, state them, and go on.

Read `references/story-and-style.md` now: it holds the structure and visual habits that make the reference videos work.

Look up facts, dates and constants you are not certain of, and collect references for the end card. A wrong claim in a video cannot be edited later.

### 2. Start the project

```bash
explainer new my-topic && cd my-topic
```

`video.yaml` lists the scenes, the voice and pronunciations. `scenes/common.py` holds what scenes share: symbol colours, helper figures, simulations. Keep one scene per idea, 40 to 100 seconds each, because a scene is the unit that gets re-rendered.

### 3. Write scenes, narration first

```python
from common import *

class Falling(ExplainerScene):
    def construct(self):
        e = eq(r"\Delta E = -2\,|h_i|")
        with self.say("Flip one spin, [[eq]] and the energy can only go down.") as v:
            self.play(FadeIn(spins))
            v.at("eq")                       # waits until just before that word is spoken
            self.play(Write(e))
        self.clear_stage()
```

- `[[mark]]` in the text plus `v.at("mark")` ties an animation to a word. This is what makes the result feel directed rather than like slides with a voice on top. Mark every moment something should appear.
- The block always lasts as long as the voice. Never tune `self.wait()` by hand to match speech.
- Pass `linger=True` when a simulation should play on after the voice stops.
- Write narration as speech: short sentences, no LaTeX, numbers and symbols as a person says them ("h i", "nineteen eighty-two"). Use `caption="..."` to show the proper written form in the subtitles.

Read `references/components.md` for every building block (equations, derivations, chains, gauges, live plots, fields, particle clouds, networks, code walks, 3D) before writing scenes. Use these before building your own; reach for raw Manim freely when they do not fit, since `from explainer import *` includes it.

- Test how names and symbols will sound: `explainer say "xi, Ramsauer, softmax"` prints phonemes. Fix wrong ones under `pronounce` in `video.yaml`. See `references/voice.md`.

**Simulate, don't fake.** If the narration says "watch it settle" or "it fails at 0.14", run the real computation, with a fixed seed, and put an `assert` next to it that would fail if the narration were untrue. In the bundled example such an assert caught a picture that did not in fact come back. For physics, compare with an exact result where one exists, and make sure a simulation is actually in equilibrium before claiming agreement with theory.

### 4. Check, look, fix

```bash
explainer check              # all scenes, or: explainer check 3 5-7   (add --silent while drafting)
```

This takes seconds per scene. It reports text that overlaps, leaves the frame, is too small or has a line through it; words spoken before their animation can start; animations that outrun the voice; black screens and long stills. It also writes `build/check/<scene>/sheet.jpg`, one still per spoken line with the words beneath.

**Open every contact sheet and look at it.** The report cannot tell whether a figure is ugly, a label sits next to the wrong curve, or a plot contradicts the narration. Fix, and check again, until the report is clean and you would be happy to watch it. `static` warnings usually mean the narration describes something the viewer cannot see: add that thing rather than decoration.

### 5. Render

```bash
explainer render -q draft    # 480p, a few minutes for a 10-minute video
explainer strip build/<title>-draft.mp4 --start 60 --end 120 -n 24    # frames in between the stills
explainer render             # 1080p30; only scenes that changed are drawn again
```

Look at strips of the draft: morphs, camera moves and simulations only show their problems in motion. 1080p takes roughly the length of the video on two cores; 3D scenes take several times longer. Run it in the background and wait for it to finish.

### 6. Deliver

`build/` holds the `.mp4` (with chapters and a subtitle track), a `.srt`, and a `-chapters.txt` to paste into a YouTube description. Give the user the video, its length, anything you assumed, and what you could not verify. Offer one next step at most.

## Changing an existing video

Edit the scene, `explainer check N`, then `explainer render N --join`. Changing narration re-synthesises only those lines. Editing `common.py` redraws all scenes, since any might use it.

## References

- `references/story-and-style.md`: story structure, pacing, colour, the recurring visual moves. Read before planning.
- `references/components.md`: the building blocks with examples. Read before writing scenes.
- `references/voice.md`: voices, pronunciation, the user's own voice, music. Read when the user asks about sound.
- `references/manim-notes.md`: Manim traps, speed, using ideas or code from 3b1b and Deepia, licences. Read when something breaks, or when porting code.

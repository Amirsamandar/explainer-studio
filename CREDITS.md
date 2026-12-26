# Where things come from

**[ytdeepia/DDPM](https://github.com/ytdeepia/DDPM)** (MIT, Deepia). The visual language and these figures were adapted from its scenes and turned into reusable parts:

| here | there |
|---|---|
| `Chain` (nodes, arcs, pictures on dashed lines) | `scene2.py`, `scene4.py`, `scene6.py` |
| `Gauge`, `density` | the KL-divergence bar and filled Gaussians, `scene5.py`, `scene6.py` |
| `Recap` | the numbered grid at the end of the derivation, `scene7.py` |
| `CodeWalk` | `scene8.py`, `scene9.py` |
| `boxed`, `underlined`, `framed`, `PaperStack` | `scene1.py`, `scene3.py` |
| `Contours` | `src/kde_density.py` |
| gallery scene `Diffusion` | `scene3.py`; the forward process now uses the exact marginal instead of 1,000 random draws per point |

The original states that voiceover and script were removed and that the scenes may not run. The voice layer, timing, checks and build pipeline here are new.

**[3b1b/manim](https://github.com/3b1b/manim)** (MIT, 3Blue1Brown LLC). `flash_along` / `flash_around` (after `VShowPassingFlash`, `FlashAround`), `TracingTail`, `glow_dot` (after `GlowDot`) and the matching idea in `Morph` (after `TransformMatchingStrings`) were ported to Manim Community.

**[3b1b/videos](https://github.com/3b1b/videos)** (CC BY-NC-SA 4.0). Studied for technique only. **No code from it is included**, because its licence would make this whole repository non-commercial. Keep it that way, or relicense knowingly.

**[Manim Community](https://www.manim.community)** (MIT) draws everything. **[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx)** speaks. It is an optional extra (`[voice]`); the model is downloaded on first use and is not part of this repository. It relies on `phonemizer` and eSpeak NG, which are under the GPL. That does not affect the videos you make, but matters if you redistribute a bundle that contains them.

# Manim notes

## Traps

- `Tex(..., tex_to_color_map=...)`, used all over the DDPM scenes, crashes in current Manim when the symbol is in a subscript or fraction. Use `eq(..., colors=)`.
- `Transform(a, b)` leaves `a` on screen; `ReplacementTransform(a, b)` leaves `b`. Mixing them up causes ghosts.
- `always_redraw` with a loop variable needs `lambda k=k: ...`.
- `Create` on filled shapes looks odd: use `FadeIn` or `DrawBorderThenFill`.
- Updaters driven by `dt` get one big step during `explainer check`. Drive simulations from a `ValueTracker` over stored results instead.
- Put titles with `:`, `?` or `,` in quotes in `video.yaml`.
- `lint_ignore = True` on a mobject silences layout checks for it when an overlap is intended.

## Speed

- Still pictures cost almost nothing. Cost comes from frames where things move, and from updaters left running.
- `Cloud` and `Field` replace thousands of `Dot` or `Square` objects.
- Redrawing `eq()` inside `always_redraw` compiles LaTeX for every new value. Round the number to one or two decimals so values repeat.
- `-j N` sets how many scenes render at once.

## Porting from ManimGL (3b1b/manim)

3Blue1Brown uses his own version, ManimGL. This engine uses Manim Community, as Deepia does, because it renders without a GPU or display. Most scenes translate:

| ManimGL | here |
|---|---|
| `Tex(R"...", t2c={...})` | `eq(r"...", colors={...})` |
| `ShowCreation` | `Create` |
| `self.frame.animate.reorient(...)` | `self.move_camera(phi=, theta=)` in 3D; `self.camera.frame.animate` in 2D |
| `mob.fix_in_frame()` | `self.pin(mob)` |
| `FlashAround`, `VShowPassingFlash` | `flash_around`, `flash_along` |
| `TransformMatchingStrings`, `TransformMatchingTex` | `Morph` |
| `GlowDot`, `TracingTail`, `DotCloud` | `glow_dot`, `TracingTail`, `Cloud` |
| `mob.f_always.move_to(f)` | `mob.add_updater(lambda m: m.move_to(f()))` |
| `mob.set_backstroke()` | `mob.set_stroke(BLACK, 5, background=True)` |
| `InteractiveScene`, `checkpoint_paste()` | `explainer check N` |

## Licences

- `ytdeepia/DDPM`: MIT. Code can be adapted; credit is appreciated.
- `3b1b/manim` (the library): MIT.
- `3b1b/videos` (the scenes): **CC BY-NC-SA 4.0**. Studying it for technique is fine. Copying or closely translating its code makes the result non-commercial and share-alike, which a monetised channel may not want. Write your own version of the idea, and tell the user before using any of that code.
- The pi creatures and the Deepia mascot belong to their channels. Do not draw them; design something original if the user wants a character.

# Story and style

What the reference videos do, from reading their code and watching them: Deepia's "Diffusion Models: DDPM" (32 min) and "Score-based Diffusion Models" (19 min), and recent 3Blue1Brown scenes.

## The arc of a long video

1. **A result you can see, in the first 20 seconds.** Not "today we will talk about". Show the phenomenon working or failing, then ask how it is possible.
2. **The plan in one sentence.** Then the title.
3. **The simplest system that has the property.** A magnet before a network, one pendulum before a field.
4. **A picture before the formula.** The viewer should already know what the equation will say when it appears.
5. **The derivation, one move per line.** Each line gets a reason. Collapse to the result at the end and box it.
6. **Prove it by running it.** Simulation, then the exact curve on top.
7. **Break it.** Limits create the need for the next idea; this is what keeps a 15-minute video moving. "It stores 138 pictures. Can we do better?"
8. **Code, once the idea is clear.** Under 15 lines on screen.
9. **Recap grid.** The whole path in one frame.
10. **References.** Leave them up 4 to 5 seconds.

Every scene should end by raising the question that the next one answers. If two scenes can be swapped without loss, the story is a list; find the missing "but" or "therefore".

## Length and pace

- About 150 spoken words per minute, less with simulations: 1,500 words make 11 minutes, 4,000 make 27.
- 40 to 100 seconds per scene, 3 to 7 spoken lines each, one idea per line.
- Something purposeful changes every 3 to 8 seconds. After a dense equation, let it stand for a breath.
- Silence is allowed when a simulation runs.

## Narration

- Talk to one person: "you", "let's", "watch what happens".
- Say what a symbol *means* when it appears: "the vote on unit i", not just "h sub i".
- Do not read equations aloud symbol by symbol. Say what they claim.
- Cut "as we can see", "basically", "it is important to note". Avoid promises like "surprisingly simple".
- Define a term before using it, or drop it.

## The look

- Black background, white Computer Modern, thin white frames.
- Two meaning-bearing colours, blue and red, plus yellow for "look here" and green for good outcomes. A colour means one thing from the first minute to the last; set it once with `set_symbol_colors`.
- One focus per frame. Whitespace is not waste. Text at 24 or larger, equations at 42 to 58.
- Consistent places: formula at the top or left, picture beside it, result boxed in the centre.
- No gradients, drop shadows, emoji, stock pictures or decorative motion.

## Moves worth reusing

| Move | When | With |
|---|---|---|
| Objects grow out of what they come from | a term, sample or curve that derives from another | `TransformFromCopy(source, target)` |
| Staggered arrival | anything with more than three parts | `LaggedStart(..., lag_ratio=0.1)` |
| Morph, don't replace | algebra, a formula specialised to a case | `Morph(a, b)` |
| Zoom into a detail and back | a plot inside a diagram | `self.zoom_to(m)`, `self.zoom_out()` |
| Live numbers | a parameter is swept | `always_redraw(lambda: eq(rf"\beta = {t.get_value():.1f}"))` |
| Point with light | naming a term while speaking | `flash_around(e.part("Z"))` |
| Quantity as a gauge | an abstract number the viewer must feel | `Gauge` |
| Chain with arcs | a process and its reverse | `Chain` |
| Collapse to the result | end of a derivation | `Derivation.collapse(box=True)` |
| Prediction, pause, reveal | before a result plays out | a line ending in a question, then the simulation |

The first four come mostly from 3Blue1Brown: in about 60,000 lines of its recent scenes, staggering, growing from copies and camera moves are the most used tools after plain waits. The rest are Deepia's. Use both.

## Before you call it done

- Would the first 20 seconds make a stranger stay?
- Mute it: can you still follow the argument? Listen without looking: same question.
- Is every number on screen computed or cited?
- Does the notation stay the same throughout?

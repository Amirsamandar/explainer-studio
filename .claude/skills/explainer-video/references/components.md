# Components

`from explainer import *` brings in all of this plus Manim Community. Working examples of nearly everything are in `examples/gallery` and `examples/magnets-to-attention`.

Contents: scenes and time · equations · derivations · plots · data and simulation displays · diagrams · code · networks and bars · 3D · simulations · camera · matplotlib and images

## Scenes and time

```python
class MyScene(ExplainerScene):          # or Explainer3DScene
    def construct(self):
        with self.say("Text with a [[mark]] in it.", caption=None, linger=False) as v:
            v.at("mark", lead=0.15)     # hold until just before the word
            self.play(..., run_time=v.until("next"))   # or stretch an animation to a mark
            v.left                      # seconds of speech remaining
        self.narrate("Speak over an unchanged picture.")
        self.clear_stage(keep_this)     # fade out all but the arguments
        self.title_card("Title", "subtitle")
        self.hold(0.5)                  # a silent pause
        self.snap("label")              # extra still for the contact sheet
```

Colours: `A` blue, `B` red, `KEY` yellow, `GOOD` green, `MUTED`, `FAINT`, `INK`. Sizes: `style.TITLE 52, HEADING 44, EQ 42, BODY 34, LABEL 30, TINY 24`.

## Equations

```python
set_symbol_colors({r"\theta": A, r"\beta": KEY})          # in common.py, for the whole video
e = eq(r"p_\theta(x) = \frac{e^{-\beta E(x)}}{Z}", size=50, colors={"Z": B})
e.part("Z"); e.part("x", 1)                               # glyphs of a substring; second occurrence
self.play(flash_around(e.part(r"\beta")))
self.play(Morph(e, eq(r"\log p_\theta(x) = -\beta E(x) - \log Z")))
words("Text with $x^2$ and a colour", colors={"colour": A}); paragraph("line 1", "line 2")
underlined("Heading"); boxed(e, title="Objective")
```

`part()` takes any substring with balanced braces, written exactly as in the source.

## Derivations

```python
d = Derivation(self, top=2.8, left=-6.1, size=44)
d.line(r"D = \int q \log \frac{q}{p}\,dx")
d.line(r"= \mathbb{E}_q[\log q] - \mathbb{E}_q[\log p]", why="split the logarithm", align="=")
d.become(r"= -H(q) + H(q,p)")          # rewrite the last line in place
d.collapse(box=True)                   # only the result stays, centred
```

It scrolls by itself when it reaches the bottom.

## Plots

```python
ax = axes((0, 4, 1), (0, 1, 0.5), width=7, height=4, x_label="T", y_label="m")
curve(ax, xs, ys, color=A); points(ax, xs, ys); density(ax, lambda x: gaussian(x, 0, 1), color=B)
threshold_line(ax, 0.138, "0.138")
p = ValueTracker(0); live = LivePlot(ax, xs, ys, p)       # draws itself as p goes 0 to 1
g = Gauge(r"$D_{KL}(q\|p)$", top=8); self.play(g.to(1.3))
sweep = always_redraw(lambda: density(ax, lambda x: gaussian(x, mu.get_value(), 1)))
```

Call `clear_updaters()` on anything driven by a tracker once it stops moving; otherwise every later frame is recomputed.

## Data and simulation displays

```python
f = Field(array2d, height=5, cmap="spins", vmin=-1, vmax=1)     # also "signed", "ink", "memory", any matplotlib name
f.follow(stack, p); self.play(p.animate.set_value(1), run_time=6, rate_func=linear); f.clear_updaters()
c = Cloud(xy, colors=labels, palette=[A, B]); c.follow(trajectory, p)      # thousands of particles
self.add(TracingTail(dot, time_traced=1.0)); glow_dot(point)
```

Share one tracker `p` between a `Field` and a `LivePlot` and they stay in step.

## Diagrams

```python
c = Chain(["x_0", "...", "x_{t-1}", "x_t", "...", "x_T"]); self.play(c.reveal())
c.arc(2, 3, r"q(x_t|x_{t-1})"); c.arc(3, 2, r"p_\theta(x_{t-1}|x_t)", below=True, color=A); c.picture(0, image)
r = Recap([("Name", r"formula"), ...]); self.play(r.reveal(i))
framed(image, height=2, label="x_0"); PaperStack([page_pngs], "Title", "2020"); Contours(samples)
flash_along(path); flash_under(mob); node("x_t")
```

## Code

```python
w = CodeWalk(SOURCE, height=6, width=7.4).to_edge(LEFT); self.play(w.show())
w.explain(self, 0, 5, "what these lines do")    # lines [0, 5), dims the rest, braces them to the note
```

Keep it under 15 short lines. Run the same code for the figures if you can.

## Networks and bars

```python
net = Network([3, 5, 5, 2]); self.play(net.reveal()); self.play(net.pulse()); net.weights(matrices)
b = Bars(probs, ["x_1", "x_2"], height=3); self.play(*b.to(new_probs))
```

## 3D

```python
class Surface3D(Explainer3DScene):
    def construct(self):
        self.set_camera_orientation(phi=60*DEGREES, theta=-65*DEGREES, zoom=0.9)
        s = Surface(lambda u, v: np.array([u, v, f(u, v)]), u_range=[-3, 3], v_range=[-2, 2], resolution=(28, 16))
        t = words("Caption"); t.to_edge(UP); self.pin(t)     # pin text before animating it
        self.begin_ambient_camera_rotation(rate=0.1); ...; self.stop_ambient_camera_rotation()
```

3D is drawn on the CPU and is the slowest thing here. Keep resolution at or below 40x32 and the scene short. `zoom_to` and `zoom_out` are for 2D scenes.

## Simulations (`sim.`)

`rk4`, `euler_maruyama`, `wave_2d`, `ising` (with `ISING_TC`, `onsager_magnetisation`), `hebb`, `hopfield_recall`, `hopfield_energy`, `modern_hopfield_step`, `softmax`, `gradient_descent`. All tested against exact results. Decorate your own slow ones with `@sim.cached`; pass a seed.

## Camera

`self.zoom_to(mob, margin=1)`, `self.zoom_out()`, or `self.play(self.camera.frame.animate.scale(0.5).move_to(mob))`.

## Matplotlib and images

`from_matplotlib(fig, height=5)` restyles any figure for the black background; good for complicated static plots. `ImageMobject("assets/x.png")` for pictures; files go in the project's `assets/`.

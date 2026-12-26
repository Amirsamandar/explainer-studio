from common import *

WELLS = [(-1.7, -1.0, 1.0), (1.6, -1.1, 0.9), (0.1, 1.3, 1.1), (2.3, 1.4, 0.7), (-2.2, 1.3, 0.75)]


def height(x, y):
    z = 0.05 * (x**2 + y**2)
    for a, b, d in WELLS:
        z = z - d * np.exp(-((x - a)**2 + (y - b)**2) / 0.55)
    return z


def slope(q, h=1e-4):
    x, y = q
    return np.array([(height(x + h, y) - height(x - h, y)) / (2 * h), (height(x, y + h) - height(x, y - h)) / (2 * h)])


class Valleys(Explainer3DScene):
    def construct(self):
        self.set_camera_orientation(phi=0, theta=-90 * DEGREES)
        ax = Axes(x_range=[-4, 4], y_range=[-2, 2], x_length=11, y_length=4.2, axis_config={"include_tip": False, "include_ticks": False,
                  "color": MUTED}).shift(0.5 * DOWN)
        ax.y_axis.set_opacity(0)
        ax.x_axis.shift(2.0 * DOWN)
        two = lambda x: 0.055 * (x**2 - 5)**2 - 1.4
        many = lambda x: 0.05 * x**2 - 0.95 * np.cos(2.9 * x) - 0.6
        land = ax.plot(two, x_range=[-3.6, 3.6], color=A, stroke_width=5)
        elab = words("energy", size=style.LABEL, color=MUTED).to_corner(UL, buff=0.7)
        xlab = words("all possible arrangements", size=style.LABEL, color=MUTED).next_to(ax.x_axis, DOWN, buff=0.2)

        def roll(g, x0, T=2.6):
            """Overdamped slide downhill, as positions along the curve."""
            d = lambda x: (g(x + 1e-4) - g(x - 1e-4)) / 2e-4
            t = np.linspace(0, T, 400)
            return sim.rk4(lambda s, x: -1.6 * d(x), x0, t)

        def ball_on(g, path, tr):
            def at():
                s = tr.get_value() * (len(path) - 1)
                x = float(np.interp(s, range(len(path)), path))
                return ax.c2p(x, g(x)) + 0.13 * UP
            return always_redraw(lambda: glow_dot(at(), radius=0.12))

        with self.say("There is a good way to picture this. Lay out every possible arrangement along a line, and let the height be its energy. "
                      "[[two]] A magnet makes a landscape with two valleys.") as v:
            self.play(Create(ax.x_axis), FadeIn(elab, xlab), run_time=1.5)
            v.at("two")
            self.play(Create(land), run_time=1.5)
        tr = ValueTracker(0)
        ball = ball_on(two, roll(two, 0.35), tr)
        with self.say("Put the system anywhere, and it rolls downhill until it cannot go any lower. "
                      "Wherever it starts, it ends in one of the valleys.") as v:
            self.play(FadeIn(ball), run_time=0.6)
            self.play(tr.animate.set_value(1), run_time=2.6, rate_func=linear)
            tr2 = ValueTracker(0)
            ball2 = ball_on(two, roll(two, -3.45), tr2)
            self.play(FadeIn(ball2), run_time=0.4)
            self.play(tr2.animate.set_value(1), run_time=2.2, rate_func=linear)

        with self.say("So here is Hopfield's question. [[carve]] What if we could carve the landscape ourselves, with as many valleys as we like, "
                      "and put something worth remembering at the bottom of each one?") as v:
            self.play(FadeOut(ball, ball2), run_time=0.6)
            v.at("carve")
            new = ax.plot(many, x_range=[-3.6, 3.6], color=GOOD, stroke_width=5)
            self.play(Transform(land, new), run_time=1.8)
            bottoms = [ax.c2p(x, many(x)) for x in (-2.1, 0.0, 2.1)]
            pics = Group(*[picture_field(p, 1.35, "memory") for p in list(pictures().values())[:3]])
            for im, b in zip(pics, bottoms):
                im.next_to(b, UP, buff=0.9)
            self.play(LaggedStart(*[FadeIn(p, shift=0.3 * DOWN) for p in pics], lag_ratio=0.4), run_time=1.8)
        self.clear_stage()

        self.set_camera_orientation(phi=52 * DEGREES, theta=-70 * DEGREES, zoom=0.95)
        surf = Surface(lambda u, w: np.array([u, w, 1.5 * height(u, w)]), u_range=[-3.3, 3.3], v_range=[-2.6, 2.6], resolution=(40, 32),
                       fill_opacity=0.9, stroke_width=0.4, stroke_color=BLUE_E, checkerboard_colors=[BLUE_E, BLUE_D]).shift(0.1 * IN)
        starts = [(-0.4, -0.9), (0.6, -1.9), (1.0, 0.9), (2.9, 0.6), (-1.2, 0.9)]
        paths = VGroup()
        for q in starts:
            path = sim.gradient_descent(slope, q, 0.06, 90)
            paths.add(VMobject(stroke_color=KEY, stroke_width=6).set_points_as_corners(
                [[x, y, 1.5 * height(x, y) - 0.05] for x, y in path]))
        cap = words("valley = memory \\qquad starting point = clue", size=style.BODY, colors={"memory": GOOD, "clue": KEY}).to_edge(UP, buff=0.45)
        self.pin(cap)
        with self.say("Then remembering would be nothing more than falling. [[clue]] A damaged picture is a point part of the way up a hillside. "
                      "Let go, and it slides to the nearest valley, [[done]] which is the picture you were trying to recall.") as v:
            self.play(FadeIn(surf), run_time=1.2)
            self.begin_ambient_camera_rotation(rate=0.07)
            v.at("clue")
            self.play(FadeIn(cap), LaggedStart(*[Create(p) for p in paths], lag_ratio=0.25), run_time=4)
        self.stop_ambient_camera_rotation()
        self.clear_stage(shift=0 * UP)

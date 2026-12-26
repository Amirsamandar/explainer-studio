from common import *


def spin(up: bool, size: float = 0.62):
    c = A if up else B
    return Arrow(size / 2 * (DOWN if up else UP), size / 2 * (UP if up else DOWN), buff=0, color=c, stroke_width=5,
                 max_tip_length_to_length_ratio=0.4)


class Magnets(ExplainerScene):
    def construct(self):
        rng = np.random.default_rng(4)
        vals = rng.random((6, 9)) < 0.62
        lattice = VGroup(*[spin(v).move_to([0.85 * (j - 4), 0.85 * (2.5 - i), 0]) for i, r in enumerate(vals) for j, v in enumerate(r)])

        with self.say("Start with a magnet, and zoom in. In the simplest model there is, a magnet is a grid of tiny arrows, called spins. "
                      "[[pm]] Each one points up or down, and we write that as plus one or minus one.") as v:
            self.play(LaggedStart(*[GrowFromCenter(a) for a in lattice], lag_ratio=0.03), run_time=2.5)
            v.at("pm")
            self.play(lattice.animate.scale(0.72).to_edge(LEFT, buff=0.7), run_time=0.8)
            key = VGroup(VGroup(spin(True), eq("s_i = +1")).arrange(RIGHT, buff=0.35),
                         VGroup(spin(False), eq("s_i = -1")).arrange(RIGHT, buff=0.35)).arrange(DOWN, buff=0.5).move_to(3.5 * RIGHT + 1.2 * UP)
            self.play(FadeIn(key[0], shift=0.2 * RIGHT))
            self.play(FadeIn(key[1], shift=0.2 * RIGHT))

        def pair(a, b, tex, col):
            box = VGroup(VGroup(spin(a), spin(b)).arrange(RIGHT, buff=0.45), eq(tex, color=col)).arrange(RIGHT, buff=0.7)
            return box
        good, bad = pair(True, True, "-J", GOOD), pair(True, False, "+J", B)
        VGroup(good, bad).arrange(DOWN, buff=0.7).move_to(3.5 * RIGHT + 0.7 * UP)
        with self.say("Neighbours like to agree. When two of them point the same way, [[same]] the energy drops by an amount J. "
                      "When they disagree, [[diff]] it rises by J.") as v:
            self.play(FadeOut(key), run_time=0.6)
            v.at("same")
            self.play(FadeIn(good[0]), Write(good[1]), run_time=1)
            v.at("diff")
            self.play(FadeIn(bad[0]), Write(bad[1]), run_time=1)

        e = eq(r"E(s) = -J \sum_{\langle i,j \rangle} s_i s_j", size=50).move_to(3.4 * RIGHT + 0.9 * UP)
        name = words("the Ising model", size=style.BODY, color=MUTED).next_to(e, DOWN, buff=0.5)
        with self.say("Add that up over every neighbouring pair, [[sum]] and you have the energy of the whole magnet. "
                      "[[name]] This is the Ising model.") as v:
            self.play(FadeOut(good, bad), Write(e), run_time=1.5)
            v.at("sum", lead=-0.2)
            self.play(flash_around(e.part(r"\sum_{\langle i,j \rangle}")))
            v.at("name")
            self.play(FadeIn(name, shift=0.2 * UP))

        p = eq(r"P(s) = \frac{1}{Z}\, e^{-E(s)/T}", size=50).next_to(e, DOWN, buff=1.0)
        with self.say("But heat shakes the arrows. At temperature T, each arrangement shows up with a probability [[boltz]] that falls "
                      "exponentially with its energy. This is Boltzmann's law, and everything in this video follows from it.") as v:
            v.at("boltz", lead=0.6)
            self.play(FadeOut(name), Write(p), run_time=1.6)
            box = SurroundingRectangle(p, color=INK, buff=0.25, stroke_width=2)
            self.play(Create(box))

        self.play(FadeOut(lattice), VGroup(p, box).animate.move_to(4.2 * LEFT + 2.6 * UP).scale(0.8), FadeOut(e), run_time=1)
        ax = axes((0, 4, 1), (0, 1.0, 0.5), width=6.6, height=3.6, x_label="E", y_label=r"e^{-E/T}").move_to(1.6 * RIGHT + 0.6 * DOWN)
        T = ValueTracker(0.5)
        fall = always_redraw(lambda: density(ax, lambda x: np.exp(-x / T.get_value()), color=KEY, opacity=0.35))
        lab = always_redraw(lambda: eq(rf"T = {T.get_value():.1f}", size=style.EQ).next_to(ax, RIGHT, buff=0.1).set_y(1.2).shift(0.9 * LEFT))
        with self.say("When it is cold, only the lowest energies have a chance. [[hot]] When it is hot, almost anything goes.") as v:
            self.play(Create(ax), FadeIn(fall, lab), run_time=1.2)
            v.at("hot")
            self.play(T.animate.set_value(6.0), run_time=2)
        self.clear_stage()


class Cooling(ExplainerScene):
    def construct(self):
        temps, frames, mag = heating()

        f = Field(frames[0], height=5.6, cmap="spins", vmin=-1, vmax=1).to_edge(LEFT, buff=0.7)
        ax = axes((1, 3.5, 0.5), (0, 1, 0.5), width=5.6, height=3.6, x_label="T").move_to(3.6 * RIGHT + 0.3 * UP)
        ylab = words("magnetisation", size=style.LABEL).next_to(ax.c2p(1, 1), UP, buff=0.4).shift(0.6 * RIGHT)
        p = ValueTracker(0)
        with self.say("Let's run it. This is a simulation of sixteen thousand spins, [[cold]] and it starts cold: almost every spin agrees.") as v:
            self.play(FadeIn(f), run_time=1)
            v.at("cold")
            self.play(Create(ax), FadeIn(ylab), run_time=1.5)
        live = LivePlot(ax, temps, mag, p, color=A)
        f.follow(frames, p)
        with self.say("Now we slowly turn up the heat. At first, not much happens. A few spins flip, and their neighbours pull them back. "
                      "[[patch]] Then patches of the other kind appear, grow, and spread, and near a temperature of two point two seven, "
                      "the agreement collapses.",
                      caption="Now we slowly turn up the heat. At first, not much happens. A few spins flip, and their neighbours pull them back. "
                              "Then patches of the other kind appear, grow, and spread, and near a temperature of 2.27, the agreement collapses.") as v:
            self.add(live)
            self.play(p.animate.set_value(1), run_time=v.duration + 1.0, rate_func=linear)
        f.clear_updaters()
        live.clear_updaters()
        t = np.linspace(1, 3.5, 900)
        exact = curve(ax, t, sim.onsager_magnetisation(t), color=KEY, width=3)
        lab = eq(r"T_c = \frac{2}{\ln(1+\sqrt{2})} \approx 2.269", size=style.BODY, colors={"T": INK}).next_to(ax, DOWN, buff=0.55)
        with self.say("Lars Onsager worked out the exact answer in the nineteen forties. [[line]] Here is his curve on top of our simulation.",
                      caption="Lars Onsager worked out the exact answer in the 1940s. Here is his curve on top of our simulation.") as v:
            v.at("line")
            self.play(Create(exact), Write(lab), run_time=2)
        self.play(FadeOut(ax, ylab, live, exact, lab), f.animate.move_to(ORIGIN), run_time=1)

        cold = np.ones((128, 128), int)
        rng = np.random.default_rng(5)
        cold[rng.random((128, 128)) < 0.25] = -1
        yy, xx = np.mgrid[0:128, 0:128]
        cold[(yy - 50)**2 + (xx - 70)**2 < 18**2] = -1
        heal, _, _ = sim.cached(sim.ising)(128, np.full(420, 1.2), seed=2, start=cold)
        with self.say("Below that temperature, though, a magnet does something remarkable. Damage it. [[hit]] Flip a quarter of its spins, "
                      "even punch a hole in it. [[wait]] And it repairs itself.", linger=True) as v:
            v.at("hit")
            f.show_array(cold)
            self.play(flash_around(f, color=B), run_time=1)
            v.at("wait")
            q = ValueTracker(0)
            f.follow(heal[::2], q)
            self.play(q.animate.set_value(1), run_time=5, rate_func=linear)
        f.clear_updaters()
        with self.say("In other words, a magnet has a memory. It is just not a very good one. It can remember exactly two things: "
                      "[[up]] all up, [[down]] or all down.") as v:
            self.play(f.animate.scale(0.55).move_to(1.9 * UP), run_time=1.0)  # the magnet above, its two memories below
            a, b = Field(np.ones((8, 8)), 2.2, "spins", -1, 1), Field(-np.ones((8, 8)), 2.2, "spins", -1, 1)
            Group(a, b).arrange(RIGHT, buff=2.4).move_to(1.9 * DOWN)
            arrows = [Arrow(f.get_bottom(), m.get_top(), buff=0.2, stroke_width=3, color=MUTED) for m in (a, b)]
            v.at("up")
            self.play(GrowArrow(arrows[0]), FadeIn(a, scale=0.9), run_time=0.6)
            v.at("down")
            self.play(GrowArrow(arrows[1]), FadeIn(b, scale=0.9), run_time=0.6)
        self.clear_stage()

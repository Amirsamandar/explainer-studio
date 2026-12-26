from common import *


class Descent(ExplainerScene):
    def construct(self):
        n = 9
        ring = [2.1 * np.array([np.cos(a), np.sin(a), 0]) for a in np.linspace(PI / 2, PI / 2 + TAU, n, endpoint=False)]
        rng = np.random.default_rng(1)
        s = rng.choice([-1, 1], n)
        links = VGroup(*[Line(ring[i], ring[j], stroke_width=1 + 3 * rng.random(), stroke_opacity=0.55, color=W_COLOR)
                         for i in range(n) for j in range(i)])
        nodes = VGroup(*[Circle(0.24, color=INK, stroke_width=2.5, fill_color=A if v > 0 else BLACK, fill_opacity=1).move_to(p)
                         for v, p in zip(s, ring)])
        net = VGroup(links, nodes).to_edge(LEFT, buff=1.0)
        e = eq(r"E(s) = -\frac{1}{2} \sum_{i,j} w_{ij}\, s_i s_j", size=48).move_to(2.9 * RIGHT + 1.5 * UP)
        with self.say("Hopfield changed one thing about the magnet. Instead of talking only to its neighbours, every unit talks to every other, "
                      "[[w]] and each pair gets its own strength, w i j.",
                      caption="Hopfield changed one thing about the magnet. Instead of talking only to its neighbours, every unit talks to every other, "
                              "and each pair gets its own strength, w_ij.") as v:
            self.play(LaggedStart(*[FadeIn(m, scale=0.6) for m in nodes], lag_ratio=0.1), run_time=1.2)
            self.play(Create(links, lag_ratio=0.03), run_time=2)
            self.bring_to_front(nodes)
            v.at("w", lead=0.8)
            self.play(Write(e), run_time=1.5)
            self.play(flash_around(e.part("w_{ij}")))
        rule = eq(r"s_i \leftarrow \mathrm{sign}\Big(\sum_{j} w_{ij}\, s_j\Big)", size=48).next_to(e, DOWN, buff=0.9)
        with self.say("The rule is the vote we saw at the start. [[pick]] Pick one unit, add up what all the others say, weighted by their strengths, "
                      "[[sign]] and take the sign.") as v:
            v.at("pick")
            i = 3
            mine = VGroup(*[Line(nodes[j].get_center(), nodes[i].get_center()) for j in range(n) if j != i])
            self.play(nodes[i].animate.set_stroke(KEY, 5), Write(rule), run_time=1.4)
            self.play(LaggedStart(*[flash_along(m, pieces=30, run_time=1.4) for m in mine], lag_ratio=0.05))
            self.bring_to_front(nodes)
            v.at("sign")
            self.play(nodes[i].animate.set_fill(A if s[i] < 0 else BLACK), flash_around(rule.part(r"\mathrm{sign}")))
        self.play(FadeOut(e, rule), net.animate.move_to(0.9 * DOWN), run_time=1.0)

        q = words("Why does this always settle down?", size=style.HEADING).to_edge(UP, buff=0.7)
        with self.say("But why should this ever settle down? Units keep changing their minds, and each change alters everyone else's vote. "
                      "[[calc]] A short calculation settles it.") as v:
            self.play(Write(q), run_time=1.5)
            state = [m.get_fill_color() == ManimColor(A) for m in nodes]
            while v.time_until_bookmark("calc", 0) > 0.9:
                k = int(rng.integers(n))
                state[k] = not state[k]
                self.play(nodes[k].animate.set_fill(A if state[k] else BLACK), run_time=0.45)
        self.clear_stage(run_time=0.6)

        d = Derivation(self, top=3.0, left=-6.1, buff=0.55, size=44, colors={"h_i": A})
        with self.say("Call the vote that unit i receives h i. [[terms]] In the energy, only the terms that contain s i can change, "
                      "[[diff]] so flipping it changes the energy by minus the change in s i, times h i.",
                      caption="Call the vote that unit i receives h_i. In the energy, only the terms that contain s_i can change, "
                              "so flipping it changes the energy by minus the change in s_i, times h_i.") as v:
            d.line(r"h_i = \sum_{j} w_{ij}\, s_j", why="the vote on unit $i$, with $w_{ii}=0$ and $w_{ij}=w_{ji}$")
            v.at("terms")
            d.line(r"E = -\, s_i h_i + (\text{terms without } s_i)")
            v.at("diff")
            d.line(r"\Delta E = -\,(s_i' - s_i)\, h_i")
        with self.say("Now use the rule. If the unit flips, then its new value has the sign of h i, and the old value had the opposite sign. "
                      "[[res]] So the change in energy is minus two, times the absolute value of h i.",
                      caption="Now use the rule. If the unit flips, then its new value has the sign of h_i, and the old value had the opposite sign. "
                              "So the change in energy is minus two, times the absolute value of h_i.") as v:
            d.line(r"s_i' = \mathrm{sign}(h_i), \qquad s_i = -s_i'", why="when it flips")
            v.at("res")
            d.line(r"\Delta E = -2\, |h_i| \;\le\; 0")
        with self.say("That is never positive. Every single update [[down]] moves downhill, or not at all. And since there are only finitely many arrangements, "
                      "the network has to come to rest. It always falls into a valley.") as v:
            d.collapse(to=0.5 * UP, scale=1.4, box=True)
            self.play(*[m.animate.shift(1.6 * UP) for m in self.mobjects], run_time=0.6)
            v.at("down")
            X = np.array(list(pictures().values()))
            _, en = sim.hopfield_recall(sim.hebb(X), damage(X[2], 0.3, 1), sweeps=1, every=1, seed=0)
            drop = en[np.concatenate([[0], 1 + np.flatnonzero(np.diff(en) < 0)])][::14] / N
            ax = Axes(x_range=[0, len(drop) + 3], y_range=[drop[-1] - 0.05, drop[0] + 0.05], x_length=7, y_length=3,
                      axis_config={"include_tip": False, "include_ticks": False, "color": MUTED}).move_to(1.6 * DOWN)
            stairs = [ax.c2p(0, drop[0])]
            for k in range(1, len(drop)):
                stairs += [ax.c2p(k, drop[k - 1]), ax.c2p(k, drop[k])]
            stairs.append(ax.c2p(len(drop) + 3, drop[-1]))
            path = VMobject(stroke_color=A, stroke_width=4).set_points_as_corners(stairs)
            lab = VGroup(words("energy", size=style.LABEL, color=MUTED).next_to(ax.y_axis, LEFT, buff=0.2),
                         words("updates", size=style.LABEL, color=MUTED).next_to(ax.x_axis, DOWN, buff=0.15))
            dot = glow_dot(stairs[0])
            self.play(Create(ax), FadeIn(lab, dot), run_time=1.0)
            self.play(Create(path), MoveAlongPath(dot, path), run_time=min(7.0, max(3.0, v.left - 0.5)), rate_func=linear)
        self.clear_stage()


class Storing(ExplainerScene):
    def construct(self):
        pic = picture_field(pictures()["heart"], 2.4, "memory").to_corner(UR, buff=0.6)
        lab = eq(r"\xi").next_to(pic, LEFT, buff=0.35)
        d = Derivation(self, top=2.9, left=-6.1, buff=0.6, size=44)
        with self.say("Now let's write a memory. Take a picture, and call it xi. [[want]] We want it to be a valley: a state where every pixel already agrees "
                      "with its vote, so nothing moves.",
                      caption="Now let's write a memory. Take a picture, and call it ξ. We want it to be a valley: a state where every pixel already agrees "
                              "with its vote, so nothing moves.") as v:
            self.play(FadeIn(pic), Write(lab), run_time=1)
            v.at("want")
            d.line(r"\mathrm{sign}\Big(\sum_j w_{ij}\, \xi_j\Big) = \xi_i \quad \text{for every } i")
        with self.say("Here is a choice that works. [[hebb]] Set the strength between two pixels to the product of their values. "
                      "[[eq]] If they are equal in the picture, they pull together. [[ne]] If they differ, they push apart.") as v:
            v.at("hebb")
            d.line(r"w_{ij} = \frac{1}{N}\, \xi_i\, \xi_j")
            def link(a, b, good):
                cells = [Square(0.42, stroke_width=1.5, color=INK, fill_color=GOOD if c else "#121216", fill_opacity=1) for c in (a, b)]
                VGroup(*cells).arrange(RIGHT, buff=1.1)
                rod = Line(cells[0].get_right(), cells[1].get_left(), color=A if good else B, stroke_width=6)
                sign = eq("+" if good else "-", size=40, color=A if good else B).next_to(rod, UP, buff=0.2)
                return VGroup(*cells, rod, sign)
            pairs = VGroup(link(1, 1, True), link(1, 0, False)).arrange(DOWN, buff=0.45).next_to(pic, DOWN, buff=0.6)
            v.at("eq")
            self.play(FadeIn(pairs[0]), run_time=0.8)
            v.at("ne")
            self.play(FadeIn(pairs[1]), run_time=0.8)
        with self.say("Check it. [[sub]] Put this into the vote. [[one]] Any pixel times itself is one, so the sum just counts to N, "
                      "[[ok]] and out comes the picture. It holds itself in place.") as v:
            v.at("sub")
            d.line(r"\sum_j w_{ij}\, \xi_j = \frac{1}{N} \sum_j \xi_i\, \xi_j\, \xi_j")
            v.at("one")
            d.line(r"= \xi_i \cdot \frac{1}{N} \sum_{j=1}^{N} 1 = \xi_i", why=r"since $\xi_j^2 = 1$")
            v.at("ok")
            self.play(flash_around(pic, color=GOOD))
        self.clear_stage()
        rule = eq(r"w_{ij} = \frac{1}{N} \sum_{\mu=1}^{P} \xi_i^{\mu}\, \xi_j^{\mu}", size=56).shift(1.7 * UP)
        X = list(pictures().values())
        row = Group(*[picture_field(p, 1.7, "memory") for p in X]).arrange(RIGHT, buff=0.7).shift(1.6 * DOWN)
        with self.say("To store several pictures, [[add]] simply add them up. That is the entire learning rule. "
                      "Neuroscientists know it as Hebb's rule: [[fire]] cells that fire together, wire together.") as v:
            self.play(FadeIn(row, lag_ratio=0.2), run_time=1.2)
            v.at("add")
            self.play(Write(rule), run_time=1.5)
            v.at("fire")
            self.play(flash_around(rule.part(r"\xi_i^{\mu}\, \xi_j^{\mu}")))
        self.clear_stage()

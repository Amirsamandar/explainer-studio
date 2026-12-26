from common import *


def crowd(P=400, seed=5):
    X = np.array(list(pictures().values()))
    return np.vstack([X, np.random.default_rng(seed).choice([-1, 1], (P - len(X), N))])


class Sharper(ExplainerScene):
    def construct(self):
        set_symbol_colors({r"\xi": GOOD, r"\beta": KEY, "w_{ij}": B})
        d = Derivation(self, top=2.9, left=-6.1, buff=0.6, size=44)
        with self.say("To see what goes wrong, put Hebb's rule into the energy. [[sq]] The sums rearrange, and the energy becomes a sum over memories, "
                      "of the squared overlap between each memory and the current state.") as v:
            d.line(r"E = -\frac{1}{2} \sum_{i,j} w_{ij}\, s_i s_j")
            v.at("sq")
            e = d.line(r"E = -\frac{1}{2N} \sum_{\mu} \left( \xi^{\mu} \!\cdot s \right)^2", why="up to a constant")
            self.play(flash_around(e.part(r"\left( \xi^{\mu} \!\cdot s \right)^2")))
        self.clear_stage()

        ax = axes((0, 1, 0.25), (0, 1, 0.5), width=7.4, height=4.2, x_label=r"\text{overlap}", x_decimals=2, y_decimals=1).shift(1.6 * LEFT)
        xs = np.linspace(0, 1, 200)
        c2 = curve(ax, xs, xs**2, color=B)
        l2 = eq(r"x^2", size=style.EQ, color=B).next_to(ax.c2p(0.62, 0.42), UL, buff=0.12)
        beta = 12
        ce = curve(ax, xs, (np.exp(beta * xs) - 1) / (np.exp(beta) - 1), color=A)
        le = eq(r"e^{\beta x}", size=style.EQ).next_to(ax.c2p(0.93, 0.45), RIGHT, buff=0.6)
        with self.say("And there is the problem. [[sq]] A square is too gentle. A memory that matches only [[little]] a little still gets a say, "
                      "and hundreds of those together drown out the right one. [[exp]] So use something steeper: an exponential. "
                      "Now the best match [[tower]] towers over everything else.") as v:
            self.play(Create(ax), run_time=1)
            v.at("sq")
            self.play(Create(c2), Write(l2), run_time=1.5)
            v.at("little")
            spot = VGroup(Dot(ax.c2p(0.3, 0.09), color=B, radius=0.1), DashedLine(ax.c2p(0.3, 0.09), ax.c2p(0.3, 0), color=B, stroke_width=2.5))
            self.play(FadeIn(spot), flash_around(spot[0], color=B), run_time=1.0)
            v.at("exp")
            self.play(Create(ce), Write(le), run_time=1.8)
            low = Dot(ax.c2p(0.3, (np.exp(beta * 0.3) - 1) / (np.exp(beta) - 1)), color=A, radius=0.1)
            self.play(ReplacementTransform(spot[0].copy(), low), run_time=1.0)
            v.at("tower", lead=0.8)
            top = Dot(ax.c2p(0.3, 0), color=A, radius=0.1)
            self.play(MoveAlongPath(top, ce, rate_func=lambda s: 0.3 + 0.7 * smooth(s)), run_time=1.6)
            self.play(flash_around(top, color=A), run_time=0.8)
        with self.say("Dmitry Krotov and John Hopfield opened this door in twenty sixteen. With an exponential, the number of memories "
                      "no longer grows [[prop]] in proportion to the number of units. [[grow]] It grows exponentially.",
                      caption="Dmitry Krotov and John Hopfield opened this door in 2016. With an exponential, the number of memories "
                              "no longer grows in proportion to the number of units. It grows exponentially.") as v:
            box = VGroup(words("classical: $P \\approx 0.14\\,N$", size=style.LABEL), words("exponential: $P \\sim e^{cN}$", size=style.LABEL, color=A))
            box.arrange(DOWN, buff=0.35, aligned_edge=LEFT).to_corner(UR, buff=0.8)
            v.at("prop")
            self.play(FadeIn(box[0], shift=0.2 * LEFT), run_time=0.8)
            v.at("grow")
            self.play(FadeIn(box[1], shift=0.2 * LEFT), run_time=0.8)
        self.clear_stage()

        d = Derivation(self, top=2.9, left=-6.1, buff=0.6, size=44, colors={"q": A})
        with self.say("Here is that energy for a state q that can take any real value, not only plus or minus one. "
                      "[[min]] To find the bottom of a valley, set the gradient to zero.") as v:
            d.line(r"E(q) = \frac{1}{2}\, \|q\|^2 - \frac{1}{\beta} \log \sum_{\mu} e^{\beta\, \xi^{\mu} \cdot\, q}")
            v.at("min")
            g = d.line(r"\nabla E = q - \sum_{\mu} \frac{e^{\beta\, \xi^{\mu} \cdot\, q}}{\sum_{\nu} e^{\beta\, \xi^{\nu} \cdot\, q}}\; \xi^{\mu} = 0")
        with self.say("That fraction is an old friend. It is [[soft]] a softmax: a set of weights that are positive and add up to one. "
                      "[[upd]] So the update rule is: replace q by a weighted average of the memories.") as v:
            fr = g.part(r"\frac{e^{\beta\, \xi^{\mu} \cdot\, q}}{\sum_{\nu} e^{\beta\, \xi^{\nu} \cdot\, q}}")
            v.at("soft")
            br = Brace(fr, DOWN, buff=0.12)
            nm = words("softmax", size=style.BODY, color=KEY).next_to(br, DOWN, buff=0.1)
            self.play(GrowFromCenter(br), FadeIn(nm), run_time=0.8)
            v.at("upd", lead=0.6)
            self.play(FadeOut(br, nm), run_time=0.4)
            d.line(r"q \;\leftarrow\; \sum_{\mu} \mathrm{softmax}(\beta\, \xi^{\mu} \!\cdot q)\;\, \xi^{\mu}")
            d.collapse(to=0.3 * UP, scale=1.25, box=True)
        self.clear_stage()


class Attention(ExplainerScene):
    def construct(self):
        set_symbol_colors({r"\xi": GOOD, r"\beta": KEY, "w_{ij}": B})
        X = crowd()
        q0 = damage(X[1], 0.3, 1)
        old, _ = sim.cached(sim.hopfield_recall)(sim.hebb(X), q0, sweeps=8, every=N, seed=0)
        beta = 32 / N
        weights = sim.softmax(beta * (X @ q0))
        new = np.sign(sim.modern_hopfield_step(X, q0, beta))
        assert np.array_equal(new, X[1]) and np.mean(old[-1] * X[1]) < 0.6, "the narration depends on these results"

        def col(field, text, color=INK):
            return Group(field, words(text, size=style.LABEL, color=color).next_to(field, DOWN, buff=0.25))
        cols = Group(col(picture_field(q0, 3.2), "the clue"), col(picture_field(old[-1], 3.2), "classical", B),
                     col(picture_field(new, 3.2, "memory"), "exponential, one step", GOOD)).arrange(RIGHT, buff=0.9).shift(0.3 * DOWN)
        head = words("400 memories, 1,024 pixels", size=style.BODY, color=MUTED).to_edge(UP, buff=0.6)
        with self.say("Let's test it. Four hundred memories in a thousand and twenty-four pixels, [[load]] almost three times what the classical network can hold. "
                      "[[old]] The old rule gives us garbage. [[new]] The new one gets the galaxy back, perfectly, in a single step.",
                      caption="Let's test it. 400 memories in 1,024 pixels, almost three times what the classical network can hold. "
                              "The old rule gives us garbage. The new one gets the galaxy back, perfectly, in a single step.") as v:
            self.play(FadeIn(head), FadeIn(cols[0]), run_time=1.2)
            v.at("old")
            self.play(FadeIn(cols[1]), run_time=0.8)
            v.at("new")
            self.play(FadeIn(cols[2]), run_time=0.8)
            self.play(flash_around(cols[2][0], color=GOOD))
        self.clear_stage()

        show = [0, 1, 2, 3, 57, 204]
        thumbs = Group(*[picture_field(X[k], 0.95, "memory") for k in show])
        b = Bars([1 / 400] * 6, None, width=0.95, height=3.0, buff=0.55).shift(0.4 * UP)
        b.center().shift(0.7 * UP)
        for t, bar in zip(thumbs, b.bars):
            t.next_to([bar.get_x(), b.base.get_y(), 0], DOWN, buff=0.2)
        bt = ValueTracker(0)
        lab = always_redraw(lambda: eq(rf"\beta N = {bt.get_value():.0f}", size=style.EQ).to_corner(UR, buff=0.8))
        scores = X @ q0
        with self.say("You can watch it decide. These are the weights of six of the four hundred memories. [[beta]] As beta grows, the average becomes a choice, "
                      "and all the weight lands on the right memory.",
                      caption="You can watch it decide. These are the weights of six of the 400 memories. As beta grows, the average becomes a choice, "
                              "and all the weight lands on the right memory.") as v:
            self.play(FadeIn(b, thumbs, lab), run_time=1.2)
            v.at("beta")
            bars = b.bars
            bars.add_updater(lambda m: [r.stretch_to_fit_height(max(3.0 * w, 0.01)).move_to([r.get_x(), b.base.get_y(), 0], aligned_edge=DOWN)
                                        for r, w in zip(m, sim.softmax(bt.get_value() / N * scores)[show])] and None)
            self.play(bt.animate.set_value(32), run_time=4)
            bars.clear_updaters()
            lab.clear_updaters()
        self.clear_stage()

        mem = eq(r"q \leftarrow \mathrm{softmax}\big(\beta\, q\, X^{\!\top}\big)\, X", size=58, colors={"q": A, "X": GOOD}).shift(1.5 * UP)
        att = eq(r"\mathrm{softmax}\!\left(\frac{Q K^{\!\top}}{\sqrt{d}}\right) V", size=58, colors={"Q": A, "K": GOOD, "V": GOOD}).shift(1.3 * DOWN)
        l1 = words("memory recall", size=style.LABEL, color=MUTED).next_to(mem, UP, buff=0.4)
        l2 = words("attention, in a transformer", size=style.LABEL, color=MUTED).next_to(att, DOWN, buff=0.45)
        with self.say("Now write it with matrices. [[mem]] Stack the memories as the rows of X. And put next to it [[att]] the formula at the heart "
                      "of every transformer.") as v:
            self.play(FadeIn(l1), run_time=0.6)
            v.at("mem")
            self.play(Write(mem), run_time=1.6)
            v.at("att")
            self.play(Write(att), FadeIn(l2), run_time=1.6)
        with self.say("The clue [[q]] is the query. The stored patterns [[k]] are the keys, used for matching, [[v]] and the values, used for the answer. "
                      "And beta [[b]] is one over the square root of the dimension.") as v:
            for mark, parts, c in (("q", [att.part("Q"), mem.part("q", 1)], A), ("k", [att.part(r"K^{\!\top}"), mem.part(r"X^{\!\top}")], GOOD),
                                   ("v", [att.part("V"), mem.part("X", 1)], GOOD), ("b", [att.part(r"\sqrt{d}"), mem.part(r"\beta")], KEY)):
                v.at(mark)
                self.play(*[flash_around(p, color=c, buff=0.08) for p in parts], run_time=1.0)
        with self.say("The one real difference is that a transformer [[pr]] learns separate projections for its queries, keys, and values. "
                      "With that in place, [[one]] one step of attention is one step of memory recall. "
                      "That is the result Ramsauer and colleagues published in twenty twenty, under the title: [[ti]] Hopfield Networks is All You Need.",
                      caption="The one real difference is that a transformer learns separate projections for its queries, keys, and values. "
                              "With that in place, one step of attention is one step of memory recall. "
                              "That is the result Ramsauer and colleagues published in 2020, under the title: Hopfield Networks is All You Need.") as v:
            proj = eq(r"Q = R\,W_Q \qquad K = Y\,W_K \qquad V = Y\,W_V", size=36, colors={"Q": A, "K": GOOD, "V": GOOD})
            proj.move_to(0.12 * UP)
            v.at("pr")
            self.play(FadeIn(proj), run_time=1.2)
            v.at("one")
            self.play(flash_around(att, buff=0.2), flash_around(mem, buff=0.2), run_time=1.8)
            v.at("ti", lead=0.8)
            title = words("Hopfield Networks is All You Need", size=style.HEADING).move_to(0.2 * UP)
            by = words("Ramsauer et al., 2020", size=style.LABEL, color=MUTED).next_to(title, DOWN, buff=0.35)
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.6)
            self.play(Write(title), FadeIn(by), run_time=1.4)
        self.clear_stage()

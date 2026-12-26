from common import *
from scipy.stats import norm


class Capacity(ExplainerScene):
    def construct(self):
        q = words("How many memories fit in one matrix?", size=style.HEADING)
        with self.say("Four pictures work. What about forty? Four hundred? There has to be a limit, and we can work it out."):
            self.play(Write(q), run_time=1.5)
        self.play(FadeOut(q, shift=0.3 * UP), run_time=0.5)

        d = Derivation(self, top=3.0, left=-6.1, buff=0.55, size=42)
        with self.say("Start the network exactly on memory number one, and look at the vote each pixel receives. [[split]] It splits into two parts. "
                      "[[sig]] The first is the memory itself. That is the signal. [[noi]] The second is interference from all the other memories.") as v:
            first = d.line(r"h_i = \frac{1}{N} \sum_{\mu} \xi_i^{\mu} \sum_j \xi_j^{\mu}\, \xi_j^{1}")
            v.at("split")
            e = d.line(r"h_i = \xi_i^{1} + \frac{1}{N} \sum_{\mu \neq 1} \sum_{j} \xi_i^{\mu}\, \xi_j^{\mu}\, \xi_j^{1}")
            v.at("sig")
            b1 = Brace(e.part(r"\xi_i^{1}", 0), DOWN, buff=0.35)
            t1 = words("signal", size=style.LABEL, color=GOOD).next_to(b1, DOWN, buff=0.12)
            self.play(GrowFromCenter(b1), FadeIn(t1), run_time=0.8)
            v.at("noi")
            part = e.part(r"\frac{1}{N} \sum_{\mu \neq 1} \sum_{j} \xi_i^{\mu}\, \xi_j^{\mu}\, \xi_j^{1}")
            b2 = Brace(part, DOWN, buff=0.12)
            t2 = words("interference", size=style.LABEL, color=B).next_to(b2, DOWN, buff=0.12)
            self.play(GrowFromCenter(b2), FadeIn(t2), run_time=0.8)
        with self.say("If the memories are random, the interference is a sum of about [[flips]] N times P coin flips, each of size one over N. "
                      "[[clt]] By the central limit theorem, that is a Gaussian, with variance P over N.") as v:
            v.at("flips")
            c = eq(r"\text{interference} \approx \frac{1}{N} \underbrace{(\pm 1 \pm 1 \pm 1 \cdots \pm 1)}_{\approx\, N P \text{ terms}}", size=46).move_to(1.9 * DOWN)
            self.play(Write(c), run_time=1.6)
            v.at("clt")
            g = eq(r"\text{interference} \sim \mathcal{N}\!\left(0,\ \frac{P}{N}\right)", size=46).move_to(1.9 * DOWN)
            self.play(Morph(c, g), run_time=1.6)
        self.clear_stage()

        ax = axes((-1, 3, 1), (0, 2.5, 0.5), width=7.6, height=4.2, numbers=True).shift(1.9 * LEFT + 0.2 * DOWN)
        ax.y_axis.set_opacity(0)
        lab = words("vote $\\times$ correct value", size=style.LABEL, color=MUTED).next_to(ax, DOWN, buff=0.2)
        al = ValueTracker(0.03)
        bell = always_redraw(lambda: density(ax, lambda x: gaussian(x, 1, np.sqrt(al.get_value())), color=A, opacity=0.4))

        def tail():
            sd = np.sqrt(al.get_value())
            xs = np.linspace(-1, 0, 60)
            pts = [ax.c2p(-1, 0), *[ax.c2p(x, gaussian(x, 1, sd)) for x in xs], ax.c2p(0, 0), ax.c2p(-1, 0)]
            return VMobject(stroke_width=0, fill_color=B, fill_opacity=0.95).set_points_as_corners(pts)
        red = always_redraw(tail)
        info = always_redraw(lambda: VGroup(
            eq(rf"\frac{{P}}{{N}} = {al.get_value():.2f}", size=44),
            eq(rf"P(\text{{wrong}}) = {100 * norm.sf(1 / np.sqrt(al.get_value())):.2f}\%", size=38, colors={r"\text{wrong}": B})
        ).arrange(DOWN, buff=0.6, aligned_edge=LEFT).move_to(4.7 * RIGHT + 0.6 * UP))
        zero = DashedLine(ax.c2p(0, 0), ax.c2p(0, 2.3), color=MUTED, stroke_width=2)
        with self.say("So the vote on each pixel is a bell curve, centred on the right answer. [[wrong]] A pixel goes wrong only if its vote lands "
                      "on the other side of zero.") as v:
            self.play(Create(ax), FadeIn(lab), run_time=1)
            self.play(FadeIn(bell), Create(zero), run_time=1)
            v.at("wrong")
            self.add(red)
            self.play(FadeIn(info))
        with self.say("Add more memories, [[wide]] and the bell gets wider. More and more of it spills over the line. "
                      "And each wrong pixel spoils the vote for all the others.") as v:
            v.at("wide")
            self.play(al.animate.set_value(0.35), run_time=4)
        for m in (bell, red, info):
            m.clear_updaters()
        self.clear_stage()

        loads, m = capacity_curve(2000, 24)
        ax = axes((0, 0.3, 0.05), (0, 1, 0.25), width=9, height=4.6, x_label=r"\text{memories per unit, } P/N", x_decimals=2, y_decimals=2).shift(0.1 * DOWN)
        yl = words("overlap with the memory", size=style.LABEL).next_to(ax.c2p(0, 1), UP, buff=0.3).shift(1.4 * RIGHT)
        pts, ln = points(ax, loads, m, color=A, radius=0.06), curve(ax, loads, m, color=A, width=2.5)
        with self.say("Here is that experiment, with two thousand units. We start [[s1]] on a stored memory, let the network [[s2]] settle, and measure [[s3]] how much of it is left. "
                      "[[flat]] For a while, recall is almost perfect. [[cliff]] And then it falls off a cliff.",
                      caption="Here is that experiment, with 2,000 units. We start on a stored memory, let the network settle, and measure how much of it is left. "
                              "For a while, recall is almost perfect. And then it falls off a cliff.") as v:
            self.play(Create(ax), FadeIn(yl), run_time=1.5)
            steps = VGroup(*[words(t, size=style.LABEL, color=MUTED) for t in ("1. start on a memory", "2. let it settle", "3. measure the overlap")])
            steps.arrange(DOWN, buff=0.25, aligned_edge=LEFT).move_to(ax.c2p(0.09, 0.38))
            for mark, st in zip(("s1", "s2", "s3"), steps):
                v.at(mark)
                self.play(FadeIn(st, shift=0.15 * RIGHT), run_time=0.6)
            v.at("flat")
            k = int(np.searchsorted(loads, 0.137))
            self.play(LaggedStart(*[FadeIn(p, scale=0.5) for p in pts[:k]], lag_ratio=0.15), run_time=2)
            v.at("cliff")
            self.play(LaggedStart(*[FadeIn(p, scale=0.5) for p in pts[k:]], lag_ratio=0.12), Create(ln, rate_func=linear), run_time=2)
        t = threshold_line(ax, 0.138, r"0.138", top=1.05)
        with self.say("Three physicists, Amit, Gutfreund, and Sompolinsky, worked out where the edge is in nineteen eighty-five, using the theory of disordered magnets. "
                      "[[num]] It sits at about zero point one three eight memories per unit.",
                      caption="Three physicists, Amit, Gutfreund, and Sompolinsky, worked out where the edge is in 1985, using the theory of disordered magnets. "
                              "It sits at about 0.138 memories per unit.") as v:
            who = words("Amit, Gutfreund, Sompolinsky (1985)", size=style.LABEL, color=MUTED).move_to(ax.c2p(0.17, 0.85), aligned_edge=LEFT)
            self.play(FadeOut(steps, yl), FadeIn(who), run_time=0.8)
            v.at("num")
            self.play(Create(t[0]), FadeIn(t[1]), run_time=1.2)
        with self.say("That is not a lot. A network of [[u]] a thousand units has about [[c]] half a million connections, and it can hold [[m]] fewer than a hundred and forty pictures. "
                      "Can we do better?",
                      caption="That is not a lot. A network of 1,000 units has about half a million connections, and it can hold fewer than 140 pictures. Can we do better?") as v:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.8)
            facts = VGroup(eq(r"1{,}000 \ \text{units}", size=52), eq(r"\tfrac{1}{2}\, N(N-1) = 499{,}500 \ \text{connections}", size=52),
                           eq(r"0.138\, N = 138 \ \text{memories}", size=52, colors={"138": KEY})).arrange(DOWN, buff=0.7)
            for mark, m in zip("ucm", facts):
                v.at(mark)
                self.play(FadeIn(m, shift=0.2 * UP), run_time=0.8)
        self.clear_stage()

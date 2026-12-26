from common import *


class Hook(ExplainerScene):
    def construct(self):
        X = np.array(list(pictures().values()))
        s0 = damage(X[1], 0.3, 1)
        states, _ = sim.hopfield_recall(sim.hebb(X), s0, sweeps=1, every=8, seed=3)
        clean, f = picture_field(X[1], 5), picture_field(X[1], 5)

        with self.say("Here is a picture. [[hurt]] And here is the same picture after three out of every ten pixels "
                      "have been flipped at random.") as v:
            self.play(FadeIn(f), run_time=1.2)
            v.at("hurt")
            hurt = ValueTracker(0)
            order = np.random.default_rng(0).permutation(np.flatnonzero(s0 != X[1]))
            steps = [X[1].copy()]
            for part in np.array_split(order, 30):
                nxt = steps[-1].copy()
                nxt[part] *= -1
                steps.append(nxt)
            f.follow([grid(a) for a in steps], hurt)
            self.play(hurt.animate.set_value(1), run_time=2.5, rate_func=linear)
            f.clear_updaters()

        with self.say("Now let every pixel do one simple thing. It listens to all the other pixels, takes a weighted vote, "
                      "[[go]] and sides with the majority.", linger=True) as v:
            cell = f.height / SIDE
            def at(r, c):
                return f.get_center() + [(c - (SIDE - 1) / 2) * cell, ((SIDE - 1) / 2 - r) * cell, 0]
            me = Square(cell * 1.6, color=KEY, stroke_width=4).move_to(at(12, 20))
            rng = np.random.default_rng(2)
            self.play(Create(me), run_time=0.8)
            for _ in range(2):
                votes = [Line(at(*rc), me.get_center()) for rc in rng.integers(0, SIDE, (45, 2))]
                self.play(LaggedStart(*[flash_along(m, color=INK, width=6, pieces=60, run_time=1.4) for m in votes], lag_ratio=0.03))
            v.at("go")
            self.remove(me)
            p = ValueTracker(0)
            f.follow([grid(a) for a in states], p)
            self.play(p.animate.set_value(1), run_time=5, rate_func=linear)
            f.clear_updaters()

        with self.say("The picture comes back. [[no]] And nobody looked it up. There is no file on a disk with the answer in it. "
                      "[[how]] The picture is stored the way a magnet stores its north pole: as a state of lowest energy.") as v:
            self.play(f.animate.shift(3.2 * LEFT), run_time=1.0)
            v.at("no")
            a = words("no search", size=style.HEADING, color=MUTED).move_to(3.4 * RIGHT + 0.8 * UP)
            self.play(Write(a), run_time=0.8)
            v.at("how")
            b = words("lowest energy", size=style.HEADING, colors={"energy": KEY}).next_to(a, DOWN, buff=0.7)
            self.play(Write(b), run_time=1.2)

        with self.say("The idea comes straight [[a]] out of physics. John Hopfield [[b]] published it in nineteen eighty-two, "
                      "and it earned him [[c]] a share of the twenty twenty-four Nobel Prize in Physics.",
                      caption="The idea comes straight out of physics. John Hopfield published it in 1982, "
                              "and it earned him a share of the 2024 Nobel Prize in Physics.") as v:
            self.play(FadeOut(a, b), run_time=0.5)
            line = NumberLine([1920, 2030, 10], length=11.5, include_ticks=False, stroke_width=3).shift(0.4 * DOWN)
            def event(year, name, side):
                d = Dot(line.n2p(year), color=KEY, radius=0.09)
                t = VGroup(words(name, size=style.LABEL), words(str(year), size=style.TINY, color=MUTED)).arrange(DOWN, buff=0.12)
                return VGroup(d, t.next_to(d, side, buff=0.35))
            ev = [event(1925, "Ising", UP), event(1982, "Hopfield", UP), event(2017, "Transformers", DOWN), event(2024, "Nobel Prize", UP)]
            self.play(FadeOut(f), Create(line), run_time=1.0)
            for mark, e in zip("abc", (ev[0], ev[1], ev[3])):
                v.at(mark)
                self.play(FadeIn(e, scale=0.8), run_time=0.8)

        with self.say("And, as we will see at the end, its modern version is the very same formula that lets a transformer "
                      "[[att]] pay attention. So here is the plan: from magnets, to memory, to attention.") as v:
            v.at("att")
            self.play(FadeIn(ev[2], scale=0.8), flash_around(ev[2][1]), run_time=1.2)
        self.clear_stage()
        self.title_card("How Magnets Learned to Remember", "from the Ising model to attention", hold=1.6)

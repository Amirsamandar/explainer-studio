from common import *

SOURCE = '''
def store(patterns):
    X = np.array(patterns)
    W = X.T @ X / X.shape[1]
    np.fill_diagonal(W, 0)
    return W

def recall(W, s, sweeps=3):
    for _ in range(sweeps):
        for i in rng.permutation(len(s)):
            s[i] = np.sign(W[i] @ s)
    return s
'''


class Recall(ExplainerScene):
    def construct(self):
        w = CodeWalk(SOURCE, height=5.8, width=7.6).to_edge(LEFT, buff=0.4)
        with self.say("In code, the whole thing fits on one screen. [[a]] Storing is one matrix product. "
                      "[[b]] And recalling is one loop: pick a pixel at random, take the vote, set the sign.") as v:
            self.play(w.show(), run_time=1.8)
            v.at("a")
            w.explain(self, 0, 5, "Hebb's rule")
            v.at("b")
            w.explain(self, 6, 11, "the vote")
        self.clear_stage()

        names = list(pictures())
        X = np.array([pictures()[k] for k in names])
        W = sim.hebb(X)
        shelf = Group(*[picture_field(p, 1.25, "memory") for p in X]).arrange(DOWN, buff=0.35).to_edge(LEFT, buff=0.7)
        tag = words("stored", size=style.TINY, color=MUTED).rotate(PI / 2).next_to(shelf, LEFT, buff=0.12)
        with self.say("Let's store these four pictures, a thousand and twenty-four pixels each, in one single matrix.",
                      caption="Let's store these four pictures, 1,024 pixels each, in one single matrix."):
            self.play(FadeIn(shelf, lag_ratio=0.2), FadeIn(tag), run_time=1.5)

        ax = axes((0, 1024, 256), (-0.8, 0, 0.2), width=4.6, height=3.6, y_decimals=1).move_to(4.2 * RIGHT + 0.3 * DOWN)
        ylab = VGroup(eq(r"E / N", size=style.LABEL).next_to(ax, UP, buff=0.25), words("updates", size=style.TINY, color=MUTED).next_to(ax, DOWN, buff=0.1))
        lines = {0: ("Each time, we damage one of them, and let go. [[go]] The heart comes back,", 0.30),
                 2: ("so does pi,", 0.30), 1: ("and so does the galaxy.", 0.35)}
        frame, old = None, VGroup()
        for n, (k, (text, frac)) in enumerate(lines.items()):
            s0 = damage(X[k], frac, 40 + k)
            st, en = sim.hopfield_recall(W, s0, sweeps=1, every=8, seed=k)
            assert np.array_equal(st[-1], X[k]), "the narration says it comes back"
            f = picture_field(s0, 4.6).move_to(1.15 * LEFT)
            p = ValueTracker(0)
            with self.say(text, linger=True, pad=0.1) as v:
                if frame is None:
                    self.play(FadeIn(f), Create(ax), FadeIn(ylab), run_time=1.0)
                    v.at("go")
                else:
                    self.play(FadeOut(frame), FadeIn(f), run_time=0.5)
                f.follow([grid(a) for a in st], p)
                live = LivePlot(ax, np.linspace(0, 1024, len(en)), en / N, p, color=[A, KEY, GOOD][n], width=3.5)
                self.add(live)
                self.play(p.animate.set_value(1), run_time=2.6, rate_func=linear)
                f.clear_updaters()
                live.clear_updaters()
                self.play(flash_around(shelf[k], color=GOOD), run_time=0.7)
            old.add(live)
            frame = f
        with self.say("And look at the energy on the right. [[e]] In every run it only ever goes down, exactly as the calculation promised.") as v:
            v.at("e")
            self.play(*[Indicate(o.line, color=INK, scale_factor=1.0) for o in old], run_time=1.5)

        k = 3
        rng = np.random.default_rng(3)
        half = grid(X[k]).copy()
        half[:, 16:] = rng.choice([-1, 1], (32, 16))
        st, _ = sim.hopfield_recall(W, half.ravel(), sweeps=1, every=8, seed=9)
        assert np.array_equal(st[-1], X[k]), "the narration says it recovers"
        with self.say("The clue does not have to be a noisy copy, either. Give it half a picture, [[go]] and it fills in the rest. "
                      "We recall by content, not by address, much as a few notes can bring back a whole song.", linger=True) as v:
            f = picture_field(half, 4.6).move_to(1.15 * LEFT)
            self.play(FadeOut(frame), FadeOut(ax, ylab, old), FadeIn(f), run_time=1)
            self.play(f.animate.move_to(1.2 * RIGHT), run_time=0.8)
            v.at("go")
            p = ValueTracker(0)
            f.follow([grid(a) for a in st], p)
            self.play(p.animate.set_value(1), run_time=2.6, rate_func=linear)
            f.clear_updaters()
        self.clear_stage()

"""The core pictures of Deepia's DDPM video, rebuilt from the reusable parts."""
from explainer import *

MUS, SIGMAS, WEIGHTS = [-1.0, 2.0], [0.5, 0.5], [0.4, 0.6]


def q_t(x, abar):
    """Exact marginal of the forward process for Gaussian-mixture data (no sampling noise)."""
    a = np.sqrt(abar)
    return mixture(x, [a * m for m in MUS], [np.sqrt(abar * s**2 + 1 - abar) for s in SIGMAS], WEIGHTS)


class Diffusion(ExplainerScene):
    def construct(self):
        set_symbol_colors({r"\theta": A})
        rng = np.random.default_rng(0)
        yy, xx = np.mgrid[-1:1:64j, -1:1:64j]
        clean = np.exp(-6 * ((xx - 0.2)**2 + (yy + 0.1)**2)) + 0.8 * (np.abs(xx + 0.45) < 0.15) * (np.abs(yy) < 0.6)
        noise = rng.standard_normal(clean.shape)
        def noisy(ab):
            z = np.sqrt(ab) * (2 * clean - 1) + np.sqrt(1 - ab) * noise
            return np.repeat((np.clip((z + 1.5) / 3, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)

        c = Chain(["x_0", "...", "x_{t-1}", "x_t", "...", "x_T"]).shift(1.0 * DOWN)
        with self.say("Diffusion adds noise step by step, [[back]] and a network learns to walk back.") as v:
            self.play(c.reveal(), run_time=2)
            pics = Group(*[c.picture(i, noisy(ab)) for i, ab in ((0, 1.0), (2, 0.6), (3, 0.4), (5, 0.0))])
            self.play(FadeIn(pics, lag_ratio=0.2))
            v.at("back")
            back = c.arc(3, 2, r"p_\theta(x_{t-1}|x_t)", below=True, color=A)
            self.play(Create(back[0]), Write(back[1]))
        self.clear_stage()

        ax = axes((-5, 5, 1), (0, 0.5, 0.1), width=8, height=4, x_label="x")
        p = density(ax, lambda x: q_t(x, 1.0))
        with self.say("Whatever the data looks like, it melts into a Gaussian."):
            self.play(Create(ax), run_time=1)
            self.play(FadeIn(p))
            ab = ValueTracker(1.0)
            p.add_updater(lambda m: m.become(density(ax, lambda x: q_t(x, ab.get_value()), color=interpolate_color(B, A, ab.get_value()))))
            self.play(ab.animate.set_value(0.0), run_time=3, rate_func=linear)
            p.clear_updaters()
        self.clear_stage()

        ax = axes((-5, 5, 1), (0, 0.6, 0.2), width=7.5, height=3.6).shift(1.5 * LEFT)
        mu = ValueTracker(-2.0)
        q = density(ax, lambda x: gaussian(x, 1, 0.8), color=B)
        p = always_redraw(lambda: density(ax, lambda x: gaussian(x, mu.get_value(), 0.8)))
        kl = lambda m: (m - 1) ** 2 / (2 * 0.8**2)  # equal variances
        g = Gauge(r"$D_{KL}(q\|p)$", top=8.0, value=kl(-2.0)).to_edge(RIGHT, buff=1.6)
        g.tracker.add_updater(lambda t: t.set_value(kl(mu.get_value())))
        self.add(g.tracker)
        with self.say("The gauge shows the divergence between two bells as one slides over the other."):
            self.play(Create(ax), FadeIn(q, p, g))
            self.play(mu.animate.set_value(1.0), run_time=2.5)
            self.play(mu.animate.set_value(-0.5), run_time=1.5)
        self.clear_stage()

        pts = np.vstack([rng.normal(-2, 0.5, (200, 2)), rng.normal(2, 0.7, (200, 2)),
                         (3 + rng.normal(0, 0.2, 200))[:, None] * np.stack([np.cos(a := rng.uniform(0, 2 * np.pi, 200)), np.sin(a)], 1)])
        k = Contours(pts).scale_to_fit_height(6)
        with self.say("Contours show a density in two dimensions."):
            self.play(Create(k), run_time=2)
        self.clear_stage()

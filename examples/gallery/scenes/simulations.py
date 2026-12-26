from explainer import *


def double_pendulum(t, y, g=9.81):
    a, b, u, v = y
    d = a - b
    den = 3 - np.cos(2 * d)  # unit masses and lengths
    return np.array([u, v, (-3 * g * np.sin(a) - g * np.sin(a - 2 * b) - 2 * np.sin(d) * (v**2 + u**2 * np.cos(d))) / den,
                     2 * np.sin(d) * (2 * u**2 + 2 * g * np.cos(a) + v**2 * np.cos(d)) / den])


class Pendulums(ExplainerScene):
    def construct(self):
        T, scale, pivot = 10.0, 1.45, 1.4 * UP
        t = np.linspace(0, T, 6001)
        runs = [sim.rk4(double_pendulum, [2.2 + 1e-3 * k, 2.4, 0, 0], t) for k in range(5)]
        clock = ValueTracker(0)
        colors = color_gradient([A, B], 5)

        def joints(run):
            i = min(len(t) - 1, int(clock.get_value() / T * (len(t) - 1)))
            a, b = run[i, 0], run[i, 1]
            p = pivot + scale * np.array([np.sin(a), -np.cos(a), 0])
            return p, p + scale * np.array([np.sin(b), -np.cos(b), 0])

        arms, tails = VGroup(), VGroup()
        for run, c in zip(runs, colors):
            arms.add(always_redraw(lambda run=run, c=c: VGroup(
                VMobject(stroke_color=c, stroke_width=3).set_points_as_corners([pivot, *joints(run)]),
                Dot(joints(run)[0], color=c), Dot(joints(run)[1], color=c, radius=0.1))))
            tails.add(TracingTail(lambda run=run: joints(run)[1], time_traced=1.2, color=c))
        with self.say("Five double pendulums start a thousandth of a radian apart. [[go]] Watch how long they agree.", linger=True) as v:
            self.play(FadeIn(arms))
            self.add(tails)
            v.at("go")
            self.play(clock.animate.set_value(T), run_time=T, rate_func=linear)
        tails.clear_updaters()
        for tl in tails:
            tl.clear_updaters()
        self.clear_stage()


class Waves(ExplainerScene):
    def construct(self):
        n = 160
        yy, xx = np.mgrid[0:n, 0:n]
        u0 = np.exp(-((xx - 50)**2 + (yy - 80)**2) / 30) + np.exp(-((xx - 110)**2 + (yy - 80)**2) / 30)
        u = sim.wave_2d(u0, 420, courant=0.5, every=3)
        p = ValueTracker(0)
        f = Field(u[0], height=6, cmap="signed", vmin=-0.25, vmax=0.25).to_edge(LEFT, buff=0.8)
        eqn = eq(r"\frac{\partial^2 u}{\partial t^2} = c^2 \nabla^2 u").move_to(3.8 * RIGHT)
        with self.say("Two drops, one equation, and an interference pattern.", linger=True):
            self.play(FadeIn(f), Write(eqn))
            f.follow(u, p)
            self.play(p.animate.set_value(1), run_time=5, rate_func=linear)
        self.clear_stage()


class Particles(ExplainerScene):
    def construct(self):
        t = np.linspace(0, 6, 301)
        rng = np.random.default_rng(1)
        x0 = rng.normal(0, 0.15, (1200, 2)) + np.array([-3.0, 0])
        traj = sim.euler_maruyama(lambda x, s: 2 * x * (1 - x**2 / 4) * np.array([1, 0]) - np.array([0, 1.5]) * x,
                                  lambda s: 0.9, x0, t, seed=2)
        p = ValueTracker(0)
        c = Cloud(traj[0], colors=(rng.random(1200) < 0.5).astype(int), palette=[A, B])
        c.follow(traj, p)
        lab = eq(r"dx = -\nabla V(x)\,dt + \sigma\,dW").to_edge(UP, buff=0.5)
        with self.say("Twelve hundred particles feel a double well and random kicks.", linger=True):
            self.play(FadeIn(c), Write(lab))
            self.play(p.animate.set_value(1), run_time=6, rate_func=linear)
        self.clear_stage()

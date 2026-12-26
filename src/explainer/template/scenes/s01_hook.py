from common import *


class Hook(ExplainerScene):
    def construct(self):
        t = np.linspace(0, 12, 2401)
        small, large = (sim.rk4(lambda s, y: np.array([y[1], -np.sin(y[0])]), [a, 0.0], t)[:, 0] for a in (0.3, 2.8))
        clock, pivots = ValueTracker(0), [3 * LEFT + 2 * UP, 3 * RIGHT + 2 * UP]

        def pendulum(theta, pivot, color):
            def draw():
                a = np.interp(clock.get_value(), t, theta)
                bob = pivot + 2.2 * np.array([np.sin(a), -np.cos(a), 0])
                return VGroup(Line(pivot, bob, stroke_width=3), Dot(bob, radius=0.16, color=color))
            return always_redraw(draw)
        left, right = pendulum(small, pivots[0], A), pendulum(large, pivots[1], B)
        with self.say("Two pendulums, exactly the same length. [[go]] One swings a little, the other a lot. "
                      "[[ask]] Do they keep the same time?", linger=True) as v:
            self.play(FadeIn(left, right))
            v.at("go")
            self.play(clock.animate.set_value(12), run_time=7, rate_func=linear)
        left.clear_updaters()
        right.clear_updaters()
        self.clear_stage()

from common import *


class Idea(ExplainerScene):
    def construct(self):
        d = Derivation(self, top=2.4)
        with self.say("The pull of gravity depends on the sine of the angle. [[small]] For small swings, the sine is just the angle itself, "
                      "[[period]] and then the period no longer depends on how far you pull it back.") as v:
            d.line(r"\ddot{\theta} = -\omega^2 \sin\theta")
            v.at("small")
            d.line(r"\ddot{\theta} \approx -\omega^2\, \theta", why="when the swing is small")
            v.at("period")
            d.line(r"T_0 = \frac{2\pi}{\omega}")
        with self.say("For large swings that shortcut breaks, [[big]] and the period grows."):
            d.collapse(to=2.4 * UP)
            from scipy.special import ellipk
            a = np.linspace(0.01, 3.0, 200)
            ax = axes((0, 3, 1), (1, 3, 1), width=7, height=3.1, x_label=r"\text{starting angle}", y_label=r"T / T_0").shift(1.0 * DOWN)
            self.play(Create(ax), run_time=0.8)
            self.play(Create(curve(ax, a, 2 / np.pi * ellipk(np.sin(a / 2) ** 2), color=B)), run_time=1.5)
        self.clear_stage()

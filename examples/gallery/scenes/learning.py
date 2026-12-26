from explainer import *

SOURCE = '''
W = np.zeros((n, n))
for x in patterns:
    W += np.outer(x, x) / n
np.fill_diagonal(W, 0)

s = np.sign(noisy)
for step in range(10):
    for i in rng.permutation(n):
        s[i] = np.sign(W[i] @ s)
'''


class Learning(ExplainerScene):
    def construct(self):
        net = Network([3, 5, 5, 2])
        with self.say("A network of neurons, and here is [[pulse]] a signal running through it.") as v:
            self.play(net.reveal(), run_time=1.5)
            v.at("pulse")
            self.play(net.pulse())
        rng = np.random.default_rng(3)
        self.play(net.animate.weights([rng.normal(size=(a, b)) for a, b in ((3, 5), (5, 5), (5, 2))]))
        self.wait(0.5)
        self.clear_stage()

        w = CodeWalk(SOURCE).to_edge(LEFT, buff=0.4)
        with self.say("Code appears on the left, and it is explained [[a]] one block at a time, [[b]] with a note for each.") as v:
            self.play(w.show())
            v.at("a")
            w.explain(self, 0, 4, "store the patterns")
            v.at("b")
            w.explain(self, 5, 9, "recall")
        self.clear_stage()

        b = Bars([0.25] * 4, ["x_1", "x_2", "x_3", "x_4"], height=3).shift(DOWN)
        with self.say("A softmax sharpens as the temperature falls."):
            self.play(FadeIn(b))
            for beta in (1, 3, 9):
                self.play(*b.to(sim.softmax(beta * np.array([0.2, 0.9, 0.5, 0.1]))), run_time=0.9)
        self.clear_stage()

        import matplotlib.pyplot as plt
        fig, a = plt.subplots(figsize=(7, 4))
        x = np.linspace(0, 10, 300)
        a.plot(x, np.exp(-x / 3) * np.cos(3 * x), color="#58C4DD")
        a.set(xlabel="time", ylabel="signal")
        with self.say("Any matplotlib figure drops straight in."):
            self.play(FadeIn(from_matplotlib(fig)))
        self.clear_stage()


class Landscape(Explainer3DScene):
    def construct(self):
        f = lambda x, y: 0.12 * (x**2 - 4)**2 / 4 + 0.25 * y**2 - 0.9
        self.set_camera_orientation(phi=60 * DEGREES, theta=-65 * DEGREES, zoom=0.9)
        s = Surface(lambda u, v: np.array([u, v, f(u, v)]), u_range=[-3.2, 3.2], v_range=[-2, 2], resolution=(28, 16),
                    fill_opacity=0.75, stroke_width=0.5, checkerboard_colors=[BLUE_E, BLUE_D])
        t = words("Gradient descent on a double well").to_edge(UP, buff=0.4)
        self.pin(t)
        path = sim.gradient_descent(lambda q: np.array([0.12 * (q[0]**2 - 4) * q[0], 0.5 * q[1]]), [0.3, 1.8], 0.12, 60)
        with self.say("The same scene tools work in three dimensions.", linger=True):
            self.play(Create(s), FadeIn(t), run_time=2)
            line = VMobject(stroke_color=KEY, stroke_width=6).set_points_as_corners([[x, y, f(x, y) + 0.06] for x, y in path])
            self.begin_ambient_camera_rotation(rate=0.15)
            self.play(Create(line), run_time=3)
            self.stop_ambient_camera_rotation()
        self.clear_stage(shift=0 * UP)

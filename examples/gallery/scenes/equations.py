from explainer import *


class Equations(ExplainerScene):
    def construct(self):
        self.title_card("Equations", "colour, address, morph, derive")

        e = eq(r"p_\theta(x) = \frac{e^{-\beta E_\theta(x)}}{Z}", colors={r"\theta": A, r"\beta": KEY}, size=60)
        with self.say("Symbols keep their colour, [[z]] and any part of a formula can be pointed at.") as v:
            self.play(Write(e), run_time=1.5)
            v.at("z")
            self.play(flash_around(e.part("Z")), e.part("Z").animate.set_color(B))

        with self.say("One formula turns into another, and shared symbols travel."):
            log = eq(r"\log p_\theta(x) = -\beta E_\theta(x) - \log Z", colors={r"\theta": A, r"\beta": KEY}, size=60)
            self.play(Morph(e, log))
        self.clear_stage()

        d = Derivation(self, top=2.8)
        with self.say("A derivation grows line by line, [[why]] with the reason next to each step."):
            d.line(r"D_{KL}(q \,\|\, p) = \int q(x) \log \frac{q(x)}{p(x)} \, dx")
            d.line(r"= \mathbb{E}_q[\log q(x)] - \mathbb{E}_q[\log p(x)]", why="split the logarithm")
            d.line(r"= -H(q) + H(q, p)", why="entropy and cross-entropy")
        with self.say("At the end, only the result stays."):
            d.collapse(box=True)
        self.clear_stage()

        r = Recap([("Bayes' rule", r"p(a|b)=\frac{p(b|a)p(a)}{p(b)}"), ("Entropy", r"H=-\sum_i p_i\log p_i"),
                   ("Gibbs", r"p \propto e^{-\beta E}"), ("Free energy", r"F = -\tfrac{1}{\beta}\log Z"),
                   ("Gradient flow", r"\dot{x} = -\nabla E(x)"), ("Langevin", r"dx = -\nabla E\,dt + \sqrt{2T}\,dW")])
        with self.say("And a recap grid collects the steps of a long argument in one picture."):
            for i in range(6):
                self.play(r.reveal(i, run_time=0.9))
        self.clear_stage()

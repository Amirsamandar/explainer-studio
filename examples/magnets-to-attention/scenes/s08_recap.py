from common import *


class Outro(ExplainerScene):
    def construct(self):
        set_symbol_colors({r"\xi": GOOD, r"\beta": KEY, "w_{ij}": B})
        r = Recap([("Magnets", r"E = -J \sum_{\langle i,j\rangle} s_i s_j"), ("Boltzmann", r"P(s) \propto e^{-E(s)/T}"),
                   ("Hopfield", r"\Delta E = -2|h_i| \le 0"), ("Hebb's rule", r"w_{ij} = \tfrac{1}{N}\sum_{\mu} \xi_i^{\mu} \xi_j^{\mu}"),
                   ("Capacity", r"P_{\max} \approx 0.138\, N"), ("Attention", r"q \leftarrow \mathrm{softmax}(\beta\, q X^{\!\top}) X")])
        with self.say("Let's put the whole path in one picture. Spins that like to agree have an energy. [[b]] Cold systems seek out its lowest states. "
                      "[[c]] Choose the connections yourself, and the network still rolls downhill, [[d]] but now into valleys that you carved with Hebb's rule. "
                      "[[e]] Those valleys fill up fast. [[f]] Unless you make the energy sharper, and then the update rule turns into attention.") as v:
            self.play(r.reveal(0))
            for i, m in enumerate("bcdef", 1):
                v.at(m, lead=0.3)
                self.play(r.reveal(i))
        self.clear_stage()
        with self.say("A magnet and a language model look nothing alike. But both take a mess, [[fall]] and let it fall toward something it has seen before. "
                      "Thanks for watching.") as v:
            X = pictures()["galaxy"]
            st, _ = sim.hopfield_recall(sim.hebb(np.array(list(pictures().values()))), damage(X, 0.33, 8), sweeps=1, every=8, seed=4)
            f = picture_field(st[0], 4.4)
            self.play(FadeIn(f), run_time=1)
            v.at("fall")
            p = ValueTracker(0)
            f.follow([grid(a) for a in st], p)
            self.play(p.animate.set_value(1), run_time=3.5, rate_func=linear)
            f.clear_updaters()
        self.clear_stage()
        refs = paragraph("E. Ising, Z. Physik 31, 253 (1925)", "L. Onsager, Phys. Rev. 65, 117 (1944)", "J. J. Hopfield, PNAS 79, 2554 (1982)",
                         "D. J. Amit, H. Gutfreund, H. Sompolinsky, PRL 55, 1530 (1985)", "D. Krotov, J. J. Hopfield, NeurIPS (2016)",
                         "M. Demircigil et al., J. Stat. Phys. 168, 288 (2017)", "A. Vaswani et al., NeurIPS (2017)", "H. Ramsauer et al., ICLR (2021), arXiv:2008.02217", size=28)
        head = underlined("References", size=style.BODY)
        VGroup(head, refs).arrange(DOWN, buff=0.5)
        self.play(FadeIn(head, refs), run_time=1)
        self.wait(4)
        self.clear_stage()

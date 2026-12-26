"""Figures that recur in the DDPM video, turned into reusable pieces.

Adapted from github.com/ytdeepia/DDPM (MIT, (c) 2025 Deepia); the scene each one comes from is named.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from manim import (BLUE_E, DOWN, LEFT, RED, RIGHT, UL, UP, Arrow, Brace, Circle, Code, Create, CurvedArrow, DashedLine, Dot,
                   FadeIn, FadeOut, Group, GrowArrow, GrowFromCenter, ImageMobject, LaggedStart, Line, Rectangle, Square,
                   SurroundingRectangle, VGroup, VMobject, Write, interpolate_color)

from . import style
from .effects import flash_along
from .equations import Eq, words


def framed(image, height: float = 2.0, label: str | None = None) -> Group:
    """A picture with a thin white edge and an optional maths label (scenes 1, 2, 6)."""
    img = image if isinstance(image, ImageMobject) else ImageMobject(str(image) if isinstance(image, (str, Path)) else image)
    img.height = height
    g = Group(img, SurroundingRectangle(img, color=style.INK, buff=0, stroke_width=2))
    if label:
        g.add(Eq(label, size=style.LABEL).next_to(img, DOWN, buff=0.15))
    return g


def node(tex: str, radius: float = 0.5, color=style.INK) -> VGroup:
    c = Circle(radius=radius, color=color, stroke_width=3)
    t = Eq(tex, size=style.LABEL)
    if t.width > 1.5 * radius:
        t.scale(1.5 * radius / t.width)
    return VGroup(c, t)


def dots(n: int = 3) -> VGroup:
    return VGroup(*[Dot(radius=0.035) for _ in range(n)]).arrange(RIGHT, buff=0.08)


class Chain(VGroup):
    """x0 ... x(t-1) <-> x(t) ... xT: the Markov-chain picture (scenes 2, 4, 6).

    c = Chain(["x_0", "...", "x_{t-1}", "x_t", "...", "x_T"])
    c.arc(2, 3, "q(x_t|x_{t-1})")                    # over the top
    c.arc(3, 2, "p_\\\\theta(x_{t-1}|x_t)", below=True)
    """

    def __init__(self, labels: list[str], buff: float = 1.3, radius: float = 0.5):
        super().__init__()
        self.items = [dots() if t == "..." else node(t, radius) for t in labels]
        self.add(*self.items)
        self.arrange(RIGHT, buff=buff)

    def __getitem__(self, i):
        return self.items[i]

    def arrow(self, i: int, j: int, label: str | None = None) -> VGroup:
        a = Arrow(self.items[i].get_right(), self.items[j].get_left(), buff=0.12, stroke_width=3)
        return VGroup(a, Eq(label, size=style.LABEL).next_to(a, UP, buff=0.12)) if label else VGroup(a)

    def arc(self, i: int, j: int, label: str | None = None, below: bool = False, color=style.INK) -> VGroup:
        side = DOWN if below else UP
        a = self.items[i].get_edge_center(side) + 0.1 * side
        b = self.items[j].get_edge_center(side) + 0.1 * side
        bend = -np.pi / 2
        c = CurvedArrow(a, b, angle=bend, color=color, stroke_width=3, tip_length=0.2)
        return VGroup(c, Eq(label, size=style.LABEL).next_to(c, side, buff=0.12)) if label else VGroup(c)

    def picture(self, i: int, image, height: float = 1.8, buff: float = 1.0) -> Group:
        """Hang an image above a node on a dashed line."""
        im = framed(image, height).next_to(self.items[i], UP, buff=buff)
        return Group(DashedLine(self.items[i].get_top(), im.get_bottom(), stroke_width=2), im)

    def reveal(self, **kw):
        return LaggedStart(*[LaggedStart(Create(m[0]), Write(m[1]), lag_ratio=0.4) if len(m) == 2 else FadeIn(m)
                             for m in self.items], lag_ratio=0.35, **kw)


class Recap(VGroup):
    """The numbered recap grid that closes the derivation (scene 7).

    r = Recap([("Ising energy", r"E=..."), ...]);  self.play(r.reveal(0))
    """

    def __init__(self, steps: list[tuple[str, str]], cols: int = 3, width: float = 3.9, height: float = 2.3, buff: float = 0.7,
                 snake: bool = True):
        super().__init__()
        self.cards, self.arrows = [], []
        for i, (title, tex) in enumerate(steps):
            r, c = divmod(i, cols)
            c = cols - 1 - c if snake and r % 2 else c
            box = Rectangle(width=width, height=height, stroke_width=2).move_to([c * (width + buff), -r * (height + buff), 0])
            tag = Square(0.42, stroke_width=2).move_to(box.get_corner(UL), aligned_edge=UL)
            num = words(str(i + 1), size=style.TINY).move_to(tag)
            head = words(title, size=28)
            head.scale(min(1, (width - 0.75) / head.width)).move_to([tag.get_right()[0] + (width - 0.42) / 2, tag.get_y(), 0])
            body = Eq(tex, size=32)
            body.scale(min(1, (width - 0.4) / body.width, (height - 0.85) / body.height)).move_to(box).shift(0.2 * DOWN)
            card = VGroup(box, tag, num, head, body)
            self.cards.append(card)
            self.add(card)
            if i:
                a, b = self.cards[i - 1][0], box
                same_row = abs(a.get_y() - b.get_y()) < 0.1
                if same_row:
                    s = RIGHT if b.get_x() > a.get_x() else LEFT
                    ar = Arrow(a.get_edge_center(s), b.get_edge_center(-s), buff=0.08, stroke_width=3)
                else:
                    ar = Arrow(a.get_bottom(), b.get_top(), buff=0.08, stroke_width=3)
                self.arrows.append(ar)
                self.add(ar)
        self.center()

    def reveal(self, i: int, run_time: float = 1.4):
        box, tag, num, head, body = self.cards[i]
        anims = [Create(box), LaggedStart(Create(tag), FadeIn(num), lag_ratio=0.3), Write(head), FadeIn(body)]
        if i:
            anims.insert(0, GrowArrow(self.arrows[i - 1]))
        return LaggedStart(*anims, lag_ratio=0.45, run_time=run_time)


class CodeWalk(VGroup):
    """Code on the left, explanation on the right, a brace joining the two (scenes 8, 9).

    w = CodeWalk(source, height=6);  self.play(w.show());  w.explain(self, 0, 3, "Hebb rule")
    """

    def __init__(self, source: str, height: float = 6.2, width: float = 7.4, language: str = "python", theme: str = "monokai"):
        super().__init__()
        is_path = "\n" not in source and Path(source).suffix and Path(source).exists()
        text = Path(source).read_text() if is_path else source.strip("\n")
        self.code = Code(code_string=text, language=language, formatter_style=theme, background="window", add_line_numbers=False,
                         background_config={"stroke_color": style.FAINT, "stroke_width": 1})
        self.code.scale(min(height / self.code.height, width / self.code.width))
        self.lines = self.code.code_lines
        self.add(self.code)
        self.note = None

    def show(self, run_time: float = 1.5):
        return LaggedStart(FadeIn(self.code.background), Write(self.lines), lag_ratio=0.3, run_time=run_time)

    def focus(self, start: int, stop: int):
        """Dim every line outside [start, stop)."""
        return [ln.animate.set_opacity(1.0 if start <= i < stop else 0.25) for i, ln in enumerate(self.lines)
                if len(ln.family_members_with_points())]

    def unfocus(self):
        return self.focus(0, len(self.lines))

    def explain(self, scene, start: int, stop: int, text, run_time: float = 1.0):
        """Focus some lines and brace them to a note; replaces the previous note."""
        span = VGroup(*[ln for ln in self.lines[start:stop] if len(ln.family_members_with_points())])
        ref = span.copy().stretch_to_fit_width(0.01).move_to([self.code.get_right()[0], span.get_y(), 0])
        brace = Brace(ref, RIGHT, buff=0.15)
        note = words(text, size=style.BODY) if isinstance(text, str) else text
        room = 6.9 - brace.get_right()[0] - 0.25
        if note.width > room:
            note.scale(room / note.width)
        note.next_to(brace, RIGHT, buff=0.25)
        new = VGroup(brace, note)
        scene.play(*self.focus(start, stop), *([FadeOut(self.note, run_time=0.4)] if self.note else []),
                   LaggedStart(GrowFromCenter(brace), FadeIn(note, shift=0.2 * RIGHT), lag_ratio=0.4), run_time=run_time)
        self.note = new
        return new


class PaperStack(Group):
    """Pages of a paper fanned out, title and year above (scene 1). Pass page images."""

    def __init__(self, pages: list, title: str, year: str = "", width: float = 2.6):
        super().__init__()
        ims = []
        for k, p in enumerate(pages):
            im = framed(p, height=width * 1.294)
            im.shift(0.28 * k * (RIGHT + DOWN))
            ims.append(im)
        stack = Group(*reversed(ims))
        head = VGroup(words(title, size=style.LABEL), words(year, size=style.TINY, color=style.MUTED)) if year else VGroup(words(title, size=style.LABEL))
        head.arrange(DOWN, buff=0.15).next_to(stack, UP, buff=0.3)
        self.add(stack, head)


class Contours(VGroup):
    """Level sets of a sample's density, coloured from low to high (KDEContours, src/kde_density.py)."""

    def __init__(self, samples, levels: int = 6, grid: int = 100, low=BLUE_E, high=RED, width: float = 2):
        super().__init__()
        from scipy.stats import gaussian_kde
        from skimage import measure
        data = np.asarray(samples, float).T
        lo, hi = data.min(1) - 1, data.max(1) + 1
        gx, gy = np.linspace(lo[0], hi[0], grid), np.linspace(lo[1], hi[1], grid)
        X, Y = np.meshgrid(gx, gy)
        Z = gaussian_kde(data)(np.vstack([X.ravel(), Y.ravel()])).reshape(X.shape)
        for k, lv in enumerate(np.linspace(np.percentile(Z, 50), np.percentile(Z, 99), levels)):
            for ring in measure.find_contours(Z, lv):
                xy = np.stack([np.interp(ring[:, 1], range(grid), gx), np.interp(ring[:, 0], range(grid), gy), 0 * ring[:, 0]], 1)
                self.add(VMobject().set_points_as_corners(xy).set_stroke(interpolate_color(low, high, k / max(levels - 1, 1)), width))


class Network(VGroup):
    """A feed-forward network. `pulse()` sends light through it, `weights()` colours the edges."""

    def __init__(self, layers: list[int], x_gap: float = 1.8, y_gap: float = 0.62, radius: float = 0.17, color=style.A):
        super().__init__()
        self.layers = VGroup(*[VGroup(*[Circle(radius=radius, stroke_width=2.5, color=style.INK, fill_color="#000000", fill_opacity=1)
                                        for _ in range(n)]).arrange(DOWN, buff=y_gap - 2 * radius) for n in layers]).arrange(RIGHT, buff=x_gap)
        self.edges = VGroup(*[VGroup(*[Line(a.get_center(), b.get_center(), stroke_width=1, stroke_opacity=0.5, color=style.MUTED)
                                       for a in L for b in R]) for L, R in zip(self.layers[:-1], self.layers[1:])])
        self.color_ = color
        self.add(self.edges, self.layers)

    def reveal(self, **kw):
        return LaggedStart(FadeIn(self.layers, lag_ratio=0.05), Create(self.edges, lag_ratio=0.02), lag_ratio=0.3, **kw)

    def pulse(self, run_time: float = 2.0):
        return LaggedStart(*[LaggedStart(*[flash_along(e, color=self.color_, pieces=20, width=4, run_time=run_time / len(self.edges))
                                           for e in layer], lag_ratio=0) for layer in self.edges], lag_ratio=0.8)

    def weights(self, mats, pos=style.A, neg=style.B, max_width: float = 5):
        """Edge colour = sign, thickness = size. mats[l][i][j] joins node i of layer l to node j of the next."""
        for layer, W in zip(self.edges, mats):
            W = np.asarray(W, float)
            top = max(float(np.abs(W).max()), 1e-9)
            for e, w in zip(layer, W.ravel()):
                e.set_stroke(pos if w >= 0 else neg, width=max_width * abs(w) / top, opacity=0.9)
        return self


class Bars(VGroup):
    """A small bar chart for probabilities, e.g. a softmax."""

    def __init__(self, values, labels=None, width: float = 0.5, height: float = 2.0, buff: float = 0.25, color=style.A, top: float = 1.0):
        super().__init__()
        self.h, self.top, self.w = height, top, width
        self.bars = VGroup()
        for i, v in enumerate(values):
            self.bars.add(Rectangle(width=width, height=max(height * v / top, 0.01), stroke_width=0, fill_color=color, fill_opacity=0.9)
                          .move_to([i * (width + buff), 0, 0], aligned_edge=DOWN))
        n = len(self.bars)
        self.base = Line([-width / 2 - 0.1, 0, 0], [(n - 1) * (width + buff) + width / 2 + 0.1, 0, 0], stroke_width=2, color=style.MUTED)
        self.labels = VGroup(*[(Eq(t, size=style.TINY) if isinstance(t, str) else t).next_to([i * (width + buff), 0, 0], DOWN, buff=0.15)
                               for i, t in enumerate(labels or [])])
        self.add(self.bars, self.base, self.labels)

    def to(self, values):
        out = []
        for b, v in zip(self.bars, values):
            new = b.copy().stretch_to_fit_height(max(self.h * v / self.top, 0.01)).move_to(b.get_bottom(), aligned_edge=DOWN)
            out.append(b.animate.become(new))
        return out


__all__ = ["framed", "node", "dots", "Chain", "Recap", "CodeWalk", "PaperStack", "Contours", "Network", "Bars"]

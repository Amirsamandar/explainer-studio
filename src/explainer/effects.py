"""Motion effects that Manim Community lacks, ported from ManimGL (3b1b/manim, MIT)."""
from __future__ import annotations

import numpy as np
from manim import (Animation, Circle, Mobject, SurroundingRectangle, Underline, VGroup, VMobject, interpolate_color,
                   linear)

from . import style


class _PassingFlash(Animation):
    """A pulse of light that runs along a path. After VShowPassingFlash in ManimGL.

    Cairo cannot vary stroke width along one path, so the path becomes many short pieces.
    """

    def __init__(self, path: VMobject, color=style.KEY, width: float = 5, time_width: float = 0.6, pieces: int = 90,
                 run_time: float = 1.2, **kw):
        self.max_width, self.time_width = width, time_width
        segs = VGroup()
        for sub in path.family_members_with_points():
            n = max(8, pieces // len(path.family_members_with_points()))
            for i in range(n):
                seg = VMobject().set_stroke(color, 0)
                seg.pointwise_become_partial(sub, i / n, (i + 1) / n)
                seg.where = (i + 0.5) / n
                segs.add(seg)
        super().__init__(segs, run_time=run_time, remover=True, **kw)

    def interpolate_mobject(self, alpha: float) -> None:
        tw = self.time_width
        mu = -tw / 2 + self.rate_func(alpha) * (1 + tw)
        for seg in self.mobject:
            z = (seg.where - mu) / (tw / 6)
            seg.set_stroke(width=self.max_width * float(np.exp(-0.5 * z * z)) if abs(z) < 3 else 0)


def flash_around(mob: Mobject, color=style.KEY, buff: float = 0.12, **kw) -> Animation:
    return _PassingFlash(SurroundingRectangle(mob, buff=buff), color=color, time_width=1.0, **kw)


def flash_under(mob: Mobject, color=style.KEY, buff: float = 0.1, **kw) -> Animation:
    return _PassingFlash(Underline(mob, buff=buff), color=color, time_width=1.0, **kw)


def flash_along(path: VMobject, color=style.KEY, **kw) -> Animation:
    return _PassingFlash(path, color=color, **{"time_width": 0.4, "rate_func": linear, **kw})


class TracingTail(VGroup):
    """A trail that fades out behind a moving point. After TracingTail in ManimGL."""

    def __init__(self, point, time_traced: float = 1.0, color=style.KEY, width: float = 4, pieces: int = 30, **kw):
        super().__init__(**kw)
        self.point = point.get_center if isinstance(point, Mobject) else point
        self.span, self.width = time_traced, width
        self.history: list[tuple[float, np.ndarray]] = [(0.0, np.array(self.point()))]
        self.t = 0.0
        self.add(*[VMobject().set_stroke(color, 0) for _ in range(pieces)])
        self.add_updater(lambda m, dt: m._advance(dt))

    def _advance(self, dt: float) -> None:
        self.t += dt
        self.history.append((self.t, np.array(self.point())))
        while len(self.history) > 2 and self.history[1][0] < self.t - self.span:
            self.history.pop(0)
        ts = np.array([h[0] for h in self.history])
        ps = np.array([h[1] for h in self.history])
        grid = np.linspace(self.t - self.span, self.t, len(self.submobjects) + 1)
        xyz = np.stack([np.interp(grid, ts, ps[:, d]) for d in range(3)], axis=1)
        for i, seg in enumerate(self.submobjects):
            f = (i + 1) / len(self.submobjects)
            seg.set_points_as_corners([xyz[i], xyz[i + 1]])
            seg.set_stroke(width=self.width * f, opacity=f)


def glow_dot(point=(0, 0, 0), color=style.KEY, radius: float = 0.08, glow: float = 4.0, layers: int = 10) -> VGroup:
    """A dot with a soft halo. After GlowDot in ManimGL."""
    halo = [Circle(radius=radius * (1 + glow * (1 - i / layers)), stroke_width=0, fill_color=color,
                   fill_opacity=0.35 / layers * (1 + i / layers)) for i in range(layers)]
    core = Circle(radius=radius, stroke_width=0, fill_color=interpolate_color(color, style.INK, 0.35), fill_opacity=1)
    return VGroup(*halo, core).move_to(point)

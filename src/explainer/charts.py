"""Plots driven by functions or by data, plus the density and gauge figures from the DDPM video."""
from __future__ import annotations

import io

import numpy as np
from manim import (DOWN, LEFT, UP, Axes, Dot, ImageMobject, Rectangle, ValueTracker, VGroup, VMobject,
                   always_redraw, config)
from manim.constants import RESAMPLING_ALGORITHMS

from . import style
from .equations import Eq, words


def axes(x, y, width: float = 7, height: float = 4, x_label: str | None = None, y_label: str | None = None,
         numbers: bool = True, x_decimals: int | None = None, y_decimals: int | None = None, size: float = style.TINY) -> Axes:
    """Axes with readable ticks. `x` and `y` are (min, max, step); labels are LaTeX strings."""
    def nums(r, dec):
        ticks = np.arange(r[0], r[1] + r[2] * 1e-6, r[2])
        if dec is None:
            dec = 0 if np.allclose(ticks, np.round(ticks)) else 1 if np.allclose(ticks * 10, np.round(ticks * 10)) else 2
        return dict(include_numbers=numbers, font_size=size, decimal_number_config={"num_decimal_places": dec},
                    numbers_to_exclude=[])
    ax = Axes(x_range=list(x), y_range=list(y), x_length=width, y_length=height,
              axis_config={"include_tip": False, "stroke_width": 2, "color": style.MUTED, "tick_size": 0.05},
              x_axis_config=nums(x, x_decimals), y_axis_config=nums(y, y_decimals))
    ax.labels = VGroup()
    if x_label:
        ax.labels.add(Eq(x_label, size=style.LABEL).next_to(ax.x_axis, DOWN, buff=0.25 if numbers else 0.2))
    if y_label:
        ax.labels.add(Eq(y_label, size=style.LABEL).next_to(ax.y_axis, UP, buff=0.2))
    ax.add(ax.labels)
    return ax


def curve(ax: Axes, xs, ys, color=style.A, width: float = 4, smooth: bool = False) -> VMobject:
    """A line through data points."""
    pts = ax.c2p(np.asarray(xs, float), np.asarray(ys, float))
    pts = np.asarray(pts)
    pts = pts if pts.shape[-1] == 3 and pts.shape[0] == len(xs) else pts.T
    c = VMobject().set_stroke(color, width)
    return c.set_points_smoothly(pts) if smooth else c.set_points_as_corners(pts)


def points(ax: Axes, xs, ys, color=style.B, radius: float = 0.05) -> VGroup:
    return VGroup(*[Dot(ax.c2p(a, b), radius=radius, color=color) for a, b in zip(xs, ys)])


def gaussian(x, mu=0.0, sigma=1.0):
    return np.exp(-((x - mu) ** 2) / (2 * sigma**2)) / (sigma * np.sqrt(2 * np.pi))


def mixture(x, mus, sigmas, weights):
    return sum(w * gaussian(x, m, s) for m, s, w in zip(mus, sigmas, weights))


def density(ax: Axes, f, color=style.A, opacity: float = 0.5, n: int = 220) -> VMobject:
    """A filled curve down to the axis. `f` is a function or an array over the x-range."""
    lo, hi = ax.x_range[:2]
    xs = np.linspace(lo, hi, n)
    ys = np.asarray(f(xs) if callable(f) else np.interp(xs, np.linspace(lo, hi, len(f)), f), float)
    top = curve(ax, xs, ys)
    pts = [ax.c2p(lo, 0), *[top.points[0]], *top.points[3::4], ax.c2p(hi, 0), ax.c2p(lo, 0)]
    return VMobject(stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=opacity).set_points_as_corners(pts)


class Gauge(VGroup):
    """The vertical bar the DDPM video uses for the KL divergence: a number you can see.

    g = Gauge("$D_{KL}$", top=2.0);  self.play(g.to(1.3))

    Pass value= when it should not start empty: updaters rest while something fades in.
    """

    def __init__(self, label: str, top: float = 1.0, value: float = 0.0, height: float = 2.4, color=style.KEY, decimals: int = 1):
        super().__init__()
        self.top_value, self.full, self.color_ = top, height, color
        self.frame_ = Rectangle(width=0.4, height=height, stroke_color=style.INK, stroke_width=2)
        self.tracker = ValueTracker(value)
        self.bar = always_redraw(self._bar)
        self.name_ = words(label, size=style.TINY).next_to(self.frame_, DOWN, buff=0.2)
        self.ticks = VGroup(Eq("0", size=style.TINY).next_to(self.frame_, LEFT, buff=0.12, aligned_edge=DOWN),
                            Eq(f"{top:.{decimals}f}", size=style.TINY).next_to(self.frame_, LEFT, buff=0.12, aligned_edge=UP))
        self.add(self.bar, self.frame_, self.name_, self.ticks)

    def _bar(self):
        frac = float(np.clip(self.tracker.get_value() / self.top_value, 0.002, 1))
        s = self.frame_.height / self.full
        return Rectangle(width=0.4 * s, height=self.full * frac * s, stroke_width=0, fill_color=self.color_,
                         fill_opacity=0.9).move_to(self.frame_.get_bottom(), aligned_edge=DOWN)

    def to(self, value: float):
        return self.tracker.animate.set_value(value)


class LivePlot(VGroup):
    """A curve that draws itself as a simulation runs, driven by a 0-to-1 progress tracker."""

    def __init__(self, ax: Axes, xs, ys, progress: ValueTracker, color=style.A, width: float = 4, dot: bool = True):
        super().__init__()
        self.ax, self.xs, self.ys = ax, np.asarray(xs, float), np.asarray(ys, float)
        self.pts = np.array([ax.c2p(a, b) for a, b in zip(self.xs, self.ys)])
        self.line = VMobject().set_stroke(color, width)
        self.head = Dot(self.pts[0], radius=0.07 if dot else 0.0001, color=color)
        self.add(self.line, self.head)
        self.progress = progress
        self.add_updater(lambda m: m.redraw())
        self.redraw()

    def redraw(self):
        s = float(np.clip(self.progress.get_value(), 0, 1)) * (len(self.pts) - 1)
        k = int(s)
        tip = self.pts[k] if k >= len(self.pts) - 1 else self.pts[k] + (s - k) * (self.pts[k + 1] - self.pts[k])
        self.line.set_points_as_corners(np.vstack([self.pts[: k + 1], tip]))
        self.head.move_to(tip)


def from_matplotlib(fig, height: float = 5, dpi: int = 220) -> ImageMobject:
    """Use any matplotlib figure as a picture, restyled for a black background."""
    from PIL import Image
    fig.patch.set_alpha(0)
    for a in fig.axes:
        a.set_facecolor("none")
        a.tick_params(colors="white", labelsize=13)
        for t in (a.xaxis.label, a.yaxis.label, a.title):
            t.set_color("white")
        for s in a.spines.values():
            s.set_color("#888888")
    buf = io.BytesIO()
    fig.savefig(buf, dpi=dpi, transparent=True, bbox_inches="tight")
    img = ImageMobject(np.array(Image.open(buf).convert("RGBA")))
    img.height = height
    return img


class Field(ImageMobject):
    """A 2D array shown as colours: spin lattices, densities, waves, attention maps.

    f = Field(lattice, height=5, cmap="spins"); f.show_array(new_array)
    """

    PALETTES = {"spins": ((14, 40, 58), (88, 196, 221)), "ink": ((0, 0, 0), (255, 255, 255)),
                "memory": ((18, 18, 22), (131, 193, 103)),
                "signed": ((88, 196, 221), (0, 0, 0), (252, 98, 85))}  # negative, zero, positive

    def __init__(self, data, height: float = 4, cmap="magma", vmin: float | None = None, vmax: float | None = None,
                 crisp: bool = True, frame: bool = True):
        data = np.asarray(data, float)
        self.cmap_name = cmap
        self.vmin = float(np.nanmin(data)) if vmin is None else vmin
        self.vmax = float(np.nanmax(data)) if vmax is None else vmax
        px = config.pixel_height * height / config.frame_height
        self.up = max(1, int(np.ceil(px / data.shape[0]))) if crisp and data.shape[0] < px else 1
        super().__init__(self._rgba(data))
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
        self.height = height
        if frame:
            self.add(Rectangle(width=self.width, height=self.height, stroke_color=style.INK, stroke_width=1.5).move_to(self))

    def _rgba(self, data):
        t = np.clip((np.asarray(data, float) - self.vmin) / max(self.vmax - self.vmin, 1e-12), 0, 1)
        if self.cmap_name in self.PALETTES:
            stops = np.array(self.PALETTES[self.cmap_name], float)
            at = np.linspace(0, 1, len(stops))
            rgb = np.stack([np.interp(t, at, stops[:, c]) for c in range(3)], -1).astype(np.uint8)
        else:
            import matplotlib
            rgb = (matplotlib.colormaps[self.cmap_name](t)[..., :3] * 255).astype(np.uint8)
        out = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        return np.repeat(np.repeat(out, self.up, 0), self.up, 1) if self.up > 1 else out

    def show_array(self, data) -> "Field":
        rgba = self._rgba(data)
        rgba[..., 3] = self.pixel_array[0, 0, 3]  # keep the current opacity during fades
        self.pixel_array = rgba
        return self

    def follow(self, stack, progress: ValueTracker) -> "Field":
        """Show stack[k] with k set by a 0-to-1 tracker. Animate the tracker to run the simulation."""
        self._shown = -1

        def update(m):
            k = int(round(float(np.clip(progress.get_value(), 0, 1)) * (len(stack) - 1)))
            if k != m._shown:
                m._shown = k
                m.show_array(stack[k])
        self.add_updater(update)
        return self


class Cloud(VGroup):
    """Thousands of dots drawn as a few shapes, so particle simulations stay fast.

    c = Cloud(xy, colors=labels, palette=[BLUE, RED]); c.move_points(new_xy)
    """

    def __init__(self, xy, radius: float = 0.025, color=style.A, colors=None, palette=None, opacity: float = 0.85):
        super().__init__()
        xyz = self._xyz(xy)
        labels = np.zeros(len(xyz), int) if colors is None else np.asarray(colors, int)
        palette = palette or [color]
        proto = Dot(radius=radius).points
        # one circle as closed cubic curves; subpaths are separated by a jump
        self.proto = np.asarray(proto)
        self.groups = [np.flatnonzero(labels == k) for k in range(len(palette))]
        for idx, c in zip(self.groups, palette):
            self.add(VMobject(stroke_width=0, fill_color=c, fill_opacity=opacity))
        self.move_points(xyz)

    @staticmethod
    def _xyz(xy):
        xy = np.asarray(xy, float)
        return np.hstack([xy, np.zeros((len(xy), 3 - xy.shape[1]))])

    def move_points(self, xy) -> "Cloud":
        xyz = self._xyz(xy)
        for idx, m in zip(self.groups, self.submobjects):
            m.points = (xyz[idx][:, None, :] + self.proto[None]).reshape(-1, 3)
        return self

    def follow(self, traj, progress: ValueTracker) -> "Cloud":
        """traj has shape (time, particle, 2). Interpolates between stored steps."""
        traj = np.asarray(traj, float)

        def update(m):
            s = float(np.clip(progress.get_value(), 0, 1)) * (len(traj) - 1)
            k = min(int(s), len(traj) - 2)
            m.move_points(traj[k] + (s - k) * (traj[k + 1] - traj[k]))
        self.add_updater(update)
        return self


def threshold_line(ax: Axes, x: float, label: str | None = None, color=style.KEY, top: float | None = None) -> VGroup:
    """A dashed vertical marker with a label at its top."""
    from manim import DashedLine
    y0, y1 = ax.y_range[0], ax.y_range[1] if top is None else top
    ln = DashedLine(ax.c2p(x, y0), ax.c2p(x, y1), color=color, stroke_width=2.5)
    g = VGroup(ln)
    if label:
        g.add(Eq(label, size=style.LABEL, color=color).next_to(ln.get_top(), UP, buff=0.12))
    return g


__all__ = [n for n in dir() if not n.startswith("_") and n not in
           {"io", "np", "annotations", "style", "Eq", "words", "DOWN", "LEFT", "RIGHT", "UP", "UR", "Axes", "Dot", "ImageMobject",
            "Line", "Rectangle", "ValueTracker", "VGroup", "VMobject", "always_redraw", "config", "RESAMPLING_ALGORITHMS"}]

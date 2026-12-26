"""Equations: colouring, addressing parts, morphing and derivations.

Why not `tex_to_color_map`? The DDPM scenes used it, but it cuts the LaTeX string into
pieces, which fails as soon as the symbol sits in a subscript or a fraction. Here colour
is written into the LaTeX itself, and parts are found by compiling a second, marked copy.
"""
from __future__ import annotations

from difflib import SequenceMatcher

import numpy as np
from manim import (DOWN, LEFT, ORIGIN, UP, AnimationGroup, Create, FadeIn, FadeOut, LaggedStart, ManimColor,
                   MathTex, ReplacementTransform, SurroundingRectangle, Tex, Underline, VGroup, Write)

from . import style

_VERBATIM_ARG = {"text", "textbf", "mathrm", "operatorname", "begin", "end", "color", "textcolor", "mathcal",
                 "mathbb", "mathbf", "hspace", "vspace"}


def _find(tex: str, keys: list[str]):
    """Yield (start, key) for each key found as a real symbol, never inside a command name."""
    keys = sorted(keys, key=len, reverse=True)
    i = 0
    while i < len(tex):
        hit = None
        for k in keys:
            if tex.startswith(k, i):
                end = i + len(k)
                last_cmd = k.rfind("\\")
                word_end = last_cmd >= 0 and k[last_cmd + 1:].isalpha()
                if word_end and end < len(tex) and tex[end].isalpha():
                    continue  # \beta must not match inside \betax
                hit = k
                break
        if hit:
            yield i, hit
            i += len(hit)
            continue
        if tex[i] == "\\":
            j = i + 1
            while j < len(tex) and tex[j].isalpha():
                j += 1
            name = tex[i + 1:j]
            if name in _VERBATIM_ARG and j < len(tex) and tex[j] == "{":
                depth = 0
                while j < len(tex):
                    depth += {"{": 1, "}": -1}.get(tex[j], 0)
                    j += 1
                    if depth == 0:
                        break
            i = max(j, i + 2)
            continue
        i += 1


def _wrap(tex: str, start: int, key: str, hex_color: str) -> str:
    before = tex[:start].rstrip()[-1:]
    after = tex[start + len(key):].lstrip()[:1]
    body = rf"\color[HTML]{{{hex_color}}}{key}"
    # Braces make the symbol one unit, which sub/superscripts need. Elsewhere they would
    # change the spacing around operators, so use an invisible group instead.
    if before in ("_", "^") or after in ("_", "^"):
        return "{" + body + "}"
    return r"\begingroup" + body + r"\endgroup "


def colorize(tex: str, colors: dict) -> str:
    out, pos = [], 0
    for start, key in _find(tex, list(colors)):
        out += [tex[pos:start], _wrap(tex, start, key, ManimColor(colors[key]).to_hex()[1:7])]
        pos = start + len(key)
    return "".join(out) + tex[pos:]


class Eq(MathTex):
    """A formula whose symbols keep their colours and whose parts can be addressed.

    >>> e = Eq(r"p_\\theta(x) = \\frac{e^{-\\beta E(x)}}{Z}", colors={r"\\beta": RED})
    >>> self.play(flash_around(e.part("Z")))
    """

    def __init__(self, tex: str, colors: dict | None = None, size: float = style.EQ, **kw):
        self.source = tex
        self._kw = dict(kw)
        merged = {**style.SYMBOL_COLORS, **(colors or {})}
        super().__init__(colorize(tex, merged), font_size=size, tex_template=style.TEX, **kw)
        self._index: dict[str, list[list[int]]] = {}

    @property
    def glyphs(self) -> list:
        return self.family_members_with_points()

    def part(self, tex: str, n: int | None = None) -> VGroup:
        """Glyphs of a substring: every occurrence, or only the n-th (0-based)."""
        if tex not in self._index:
            hits = list(_find(self.source, [tex]))
            if not hits:
                raise ValueError(f"{tex!r} is not in {self.source!r}")
            marked, pos = [], 0
            for i, (start, key) in enumerate(hits):
                marked += [self.source[pos:start], _wrap(self.source, start, key, f"FF{i:02X}01")]
                pos = start + len(key)
            probe = MathTex("".join(marked) + self.source[pos:], tex_template=style.TEX, **self._kw)
            glyphs = probe.family_members_with_points()
            if len(glyphs) != len(self.glyphs):
                raise ValueError(f"Cannot isolate {tex!r}; pick a substring with balanced braces")
            groups: list[list[int]] = [[] for _ in hits]
            for gi, g in enumerate(glyphs):
                h = g.get_fill_color().to_hex()[1:7]
                if h.startswith("FF") and h.endswith("01") and int(h[2:4], 16) < len(hits):
                    groups[int(h[2:4], 16)].append(gi)
            self._index[tex] = groups
        groups = self._index[tex]
        chosen = groups if n is None else [groups[n]]
        g = self.glyphs
        return VGroup(*[g[i] for idx in chosen for i in idx])


def eq(tex: str, **kw) -> Eq:
    return Eq(tex, **kw)


def words(text: str, size: float = style.BODY, colors: dict | None = None, **kw) -> Tex:
    """A line of text in the maths font. `colors` maps substrings to colours; `$...$` works.

    Punctuation is separated from coloured words, so pass exactly the words to colour.
    """
    for key, c in (colors or {}).items():
        text = text.replace(key, rf"{{\color[HTML]{{{ManimColor(c).to_hex()[1:7]}}}{key}}}")
    return Tex(text, font_size=size, tex_template=style.TEX, **kw)


def paragraph(*lines: str, size: float = style.BODY, buff: float = 0.25, align=LEFT, **kw) -> VGroup:
    return VGroup(*[words(line, size=size, **kw) for line in lines]).arrange(DOWN, buff=buff, aligned_edge=align)


# --- morphing ---------------------------------------------------------------------------

def _shape_key(g) -> tuple:
    p = g.points[:, :2]
    c = (p.max(0) + p.min(0)) / 2
    s = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]), 1e-6)
    return (len(p),) + tuple(np.round((p - c)[:: max(1, len(p) // 12)] / s, 1).ravel())


def _outline(g, n: int = 48) -> np.ndarray:
    """A glyph's outline, resampled and scaled to unit size, to compare across font sizes."""
    p = g.points[:, :2]
    p = np.vstack([p[0], p[3::4]])
    c, s = (p.max(0) + p.min(0)) / 2, max(np.ptp(p[:, 0]), np.ptp(p[:, 1]), 1e-6)
    t = np.linspace(0, 1, len(p))
    u = np.linspace(0, 1, n)
    q = (p - c) / s
    return np.stack([np.interp(u, t, q[:, 0]), np.interp(u, t, q[:, 1])], 1)


class Morph(AnimationGroup):
    """Turn one formula into another, moving the symbols they share.

    Matching runs over the glyph sequence with SequenceMatcher, the idea behind
    TransformMatchingStrings in ManimGL (3b1b/manim, MIT). Unlike Manim Community's
    TransformMatchingTex it needs no {{ }} splitting of the source.
    """

    def __init__(self, source, target, run_time: float = 1.6, **kw):
        a, b = source.family_members_with_points(), target.family_members_with_points()
        match = SequenceMatcher(None, [_shape_key(g) for g in a], [_shape_key(g) for g in b], autojunk=False)
        pairs = [(m.a + k, m.b + k) for m in match.get_matching_blocks() for k in range(m.size)]
        used_a, used_b = {i for i, _ in pairs}, {j for _, j in pairs}
        # Symbols that changed order: match what is left by shape alone.
        rest = {}
        for j in range(len(b)):
            if j not in used_b:
                rest.setdefault(_shape_key(b[j]), []).append(j)
        for i in range(len(a)):
            if i not in used_a and rest.get(_shape_key(a[i])):
                j = rest[_shape_key(a[i])].pop(0)
                pairs.append((i, j))
                used_a.add(i)
                used_b.add(j)
        # TeX draws a superscript with a different font cut, so an x that leaves an exponent is not
        # the same shape. Pair the remaining glyphs by closest outline.
        left = [(i, _outline(a[i])) for i in range(len(a)) if i not in used_a]
        right = [(j, _outline(b[j])) for j in range(len(b)) if j not in used_b]
        close = sorted((float(np.abs(u - v).mean()) + 1e-4 * abs(i - j), i, j) for i, u in left for j, v in right)
        for d, i, j in close:
            if d < 0.045 and i not in used_a and j not in used_b:
                pairs.append((i, j))
                used_a.add(i)
                used_b.add(j)
        anims = [ReplacementTransform(a[i].copy(), b[j].copy()) for i, j in pairs]
        gone = [a[i].copy() for i in range(len(a)) if i not in used_a]
        new = [b[j].copy() for j in range(len(b)) if j not in used_b]
        if gone:
            anims.append(FadeOut(VGroup(*gone), rate_func=lambda t: min(1.0, 2 * t)))
        if new:
            anims.append(FadeIn(VGroup(*new), rate_func=lambda t: max(0.0, 2 * t - 1)))
        self._source, self._target = source, target
        super().__init__(*anims, run_time=run_time, **kw)

    def _setup_scene(self, scene) -> None:
        scene.remove(self._source, *self._source.get_family())
        super()._setup_scene(scene)

    def clean_up_from_scene(self, scene) -> None:
        super().clean_up_from_scene(scene)
        for anim in self.animations:
            scene.remove(anim.mobject, getattr(anim, "target_mobject", None) or anim.mobject)
        scene.remove(self.mobject)
        scene.add(self._target)


# --- layout helpers -----------------------------------------------------------------------

def underlined(text: str, size: float = style.HEADING) -> VGroup:
    t = words(text, size=size)
    return VGroup(t, Underline(t, buff=0.12, stroke_width=2))


def boxed(*mobs, title: str | None = None, buff: float = 0.25, color=style.INK) -> VGroup:
    """The 'Objective' box: optional underlined title, content, thin frame."""
    body = VGroup(*mobs)
    if title:
        body = VGroup(underlined(title, size=style.BODY), body).arrange(DOWN, buff=0.35)
    return VGroup(SurroundingRectangle(body, color=color, buff=buff, stroke_width=2, corner_radius=0.06), body)


class Derivation:
    """A worked derivation, one line at a time, that never overflows the screen.

    d = Derivation(self, top=2.4)
    d.line(r"\\Delta E = E' - E")
    d.line(r"= -(s_i' - s_i)\\, h_i", why="only terms with $i$ change")
    d.collapse()            # keep only the last line, centred
    """

    def __init__(self, scene, top: float = 2.6, left: float = -5.5, buff: float = 0.5, size: float = style.EQ,
                 colors: dict | None = None):
        self.scene, self.top, self.left, self.buff, self.size = scene, top, left, buff, size
        self.colors = colors or {}
        self.lines: list = []
        self.notes: list = []

    def line(self, tex: str, why: str | None = None, run_time: float = 1.4, align: str | None = None):
        """Write the next line. `align='='` lines its first '=' up with the previous one."""
        e = Eq(tex, colors=self.colors, size=self.size)
        if self.lines:
            e.next_to(self.lines[-1], DOWN, buff=self.buff, aligned_edge=LEFT)
            if align:
                e.shift((self.lines[-1].part(align, 0).get_left() - e.part(align, 0).get_left()) * [1, 0, 0])
        else:
            e.move_to([self.left, self.top, 0], aligned_edge=LEFT + UP)
        anims = [Write(e, run_time=run_time)]
        self.lines.append(e)
        note = None
        if why:
            note = words(why, size=style.LABEL, color=style.MUTED)
            note.next_to(e, buff=0.6).set_y(e.get_y())
            anims.append(FadeIn(note, shift=0.2 * LEFT, run_time=0.7))
        self.notes.append(note)
        bottom = e.get_bottom()[1]
        if bottom < -3.5:  # scroll instead of running off the frame
            old = VGroup(*self.lines[:-1], *[n for n in self.notes[:-1] if n])
            shift = -3.3 - bottom
            VGroup(*[m for m in (e, note) if m]).shift(shift * UP)
            gone = [m for m in old if m.get_top()[1] + shift > 3.7]
            keep = [m for m in old if m not in gone]
            self.scene.play(*[m.animate.shift(shift * UP) for m in keep], *[FadeOut(m, shift=shift * UP) for m in gone],
                            run_time=0.8)
            self.lines = [m for m in self.lines if m not in gone]
            self.notes = [n for n in self.notes if n not in gone or n is None]
        self.scene.play(LaggedStart(*anims, lag_ratio=0.6))
        return e

    def become(self, tex: str, run_time: float = 1.6):
        """Rewrite the last line in place."""
        new = Eq(tex, colors=self.colors, size=self.size).move_to(self.lines[-1], aligned_edge=LEFT)
        self.scene.play(Morph(self.lines[-1], new), run_time=run_time)
        self.lines[-1] = new
        return new

    def collapse(self, to=ORIGIN, scale: float = 1.15, box: bool = False, run_time: float = 1.2):
        """Fade everything except the last line and bring that to `to`."""
        last = self.lines[-1]
        rest = [m for m in [*self.lines[:-1], *self.notes] if m is not None]
        self.scene.play(*([FadeOut(VGroup(*rest))] if rest else []), last.animate.scale(scale).move_to(to),
                        run_time=run_time)
        self.lines, self.notes = [last], [None]
        if box:
            frame = SurroundingRectangle(last, color=style.INK, buff=0.25, stroke_width=2)
            self.scene.play(Create(frame), run_time=0.8)
            return VGroup(frame, last)
        return last

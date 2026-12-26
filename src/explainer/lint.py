"""Finds the layout mistakes that are easy to make when you cannot see the frame."""
from __future__ import annotations

import numpy as np
from manim import Cross, DecimalNumber, ImageMobject, MathTex, Paragraph, Text, ThreeDCamera, VMobject, config
from manim.mobject.text.tex_mobject import SingleStringMathTex

TEXT = (SingleStringMathTex, MathTex, Text, Paragraph, DecimalNumber)


def _visible(m) -> bool:
    if isinstance(m, ImageMobject):
        return True
    for f in m.family_members_with_points():
        if f.get_fill_opacity() > 0.08 or (f.get_stroke_width() > 0 and f.get_stroke_opacity() > 0.08):
            return True
    return False


def _collect(mobs, kinds, found, depth=0, zoom=1.0):
    for m in mobs:
        if getattr(m, "lint_ignore", False):
            continue
        if isinstance(m, kinds):
            if len(m.family_members_with_points()) and _visible(m) or isinstance(m, ImageMobject):
                found.append(m)
        elif depth < 12:
            _collect(m.submobjects, kinds, found, depth + 1)


def _box(m):
    p = np.concatenate([f.points for f in m.family_members_with_points()]) if not isinstance(m, ImageMobject) else m.points
    return p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()


def _name(m) -> str:
    s = getattr(m, "source", None) or getattr(m, "tex_string", None) or getattr(m, "text", None) or type(m).__name__
    s = " ".join(str(s).split())
    return repr(s if len(s) < 46 else s[:43] + "...")


def layout(scene) -> list[tuple[str, str, str]]:
    """Return (kind, level, message) for what is on screen right now."""
    out = []
    cam = scene.camera
    flat = isinstance(cam, ThreeDCamera) and abs(cam.get_phi()) < 1e-3 and abs(cam.get_theta() + np.pi / 2) < 1e-3
    if isinstance(cam, ThreeDCamera) and not flat:
        roots = [m for m in scene.mobjects if m in cam.fixed_in_frame_mobjects]
        fx, fy, fw, fh = 0.0, 0.0, config.frame_width, config.frame_height
    else:
        roots = scene.mobjects
        fx, fy, fw, fh = 0.0, 0.0, config.frame_width, config.frame_height
        if hasattr(cam, "frame"):
            (fx, fy, _), fw, fh = cam.frame.get_center(), cam.frame.width, cam.frame.height
    if not scene.mobjects:
        return [("empty", "warning", "the screen is empty at the end of a spoken line")]
    zoom = config.frame_width / fw

    texts: list = []
    _collect(roots, TEXT, texts)
    images: list = []
    _collect(roots, (ImageMobject,), images)

    x0, x1, y0, y1 = fx - fw / 2, fx + fw / 2, fy - fh / 2, fy + fh / 2
    boxes = []
    for m in texts + images:
        b = _box(m)
        gone = b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1
        if gone and zoom > 1.05:
            continue  # left outside on purpose by a zoom
        over = max(x0 - b[0], b[2] - x1, y0 - b[1], b[3] - y1)
        if over > 0.03 and zoom < 1.05:
            out.append(("off-screen", "error", f"{_name(m)} leaves the frame by {over:.2f} units"))
        if m in texts:
            boxes.append((m, b))
            size = getattr(m, "font_size", None)
            if size and size * zoom < 19 and not isinstance(m, Paragraph):
                out.append(("tiny-text", "warning", f"{_name(m)} is size {size * zoom:.0f}; 24 or more reads on a phone"))

    for i, (m, a) in enumerate(boxes):
        for n, b in boxes[i + 1:]:
            w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if w <= 0 or h <= 0:
                continue
            small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
            if w * h > 0.12 * small:
                out.append(("overlap", "error", f"{_name(m)} overlaps {_name(n)}"))

    strokes: list = []
    _strokes(roots, strokes)
    for m, b in boxes:
        dx, dy = 0.08 * (b[2] - b[0]), 0.18 * (b[3] - b[1])
        for name, pts in strokes:
            hit = (pts[:, 0] > b[0] + dx) & (pts[:, 0] < b[2] - dx) & (pts[:, 1] > b[1] + dy) & (pts[:, 1] < b[3] - dy)
            if hit.any():
                out.append(("crossed", "warning", f"a {name} runs through {_name(m)}"))
                break
    return out


def _strokes(mobs, found, depth=0):
    """Visible lines and curves that are not part of text, as densely sampled points."""
    for m in mobs:
        if isinstance(m, (*TEXT, ImageMobject, Cross)) or getattr(m, "lint_ignore", False):
            continue
        if isinstance(m, VMobject) and len(m.points) >= 4 and m.get_stroke_width() > 0.3 and m.get_stroke_opacity() > 0.15:
            q = m.points[: len(m.points) // 4 * 4].reshape(-1, 4, 3)
            n = int(np.clip(3000 / len(q), 3, 60))
            t = np.linspace(0, 1, n)[None, :, None]
            pts = ((1 - t)**3 * q[:, None, 0] + 3 * t * (1 - t)**2 * q[:, None, 1] + 3 * t**2 * (1 - t) * q[:, None, 2] + t**3 * q[:, None, 3])
            found.append((type(m).__name__, pts.reshape(-1, 3)))
        if depth < 12:
            _strokes(m.submobjects, found, depth + 1)

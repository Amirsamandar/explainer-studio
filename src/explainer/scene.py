"""Scene classes: narration that drives the animation, and checks that run while it plays."""
from __future__ import annotations

import inspect
import json
import os
from contextlib import contextmanager
from pathlib import Path

from manim import DOWN, UP, Create, FadeIn, FadeOut, Group, LaggedStart, MovingCameraScene, Scene, ThreeDScene, Write, config

from . import lint, style, voice
from .equations import underlined, words


class Narration:
    """What `with self.say(...) as v` gives you: the clock of one spoken line."""

    def __init__(self, scene, line: voice.Line, start: float):
        self.scene, self.line, self.start = scene, line, start
        self.duration = line.duration

    @property
    def elapsed(self) -> float:
        return self.scene.clock - self.start

    @property
    def left(self) -> float:
        """Seconds of speech still to come."""
        return max(0.0, self.duration - self.elapsed)

    def until(self, mark: str, floor: float = 0.4) -> float:
        """Seconds from now until [[mark]] is spoken, for use as a run_time."""
        return max(floor, self._when(mark) - self.elapsed)

    def at(self, mark: str, lead: float = 0.15) -> None:
        """Hold the picture until just before [[mark]] is spoken."""
        gap = self._when(mark) - lead - self.elapsed
        if gap < -0.6:
            self.scene._report("late", f"[[{mark}]] is spoken {-gap:.1f}s before its animation can start; shorten what precedes it")
        self.scene.hold(gap)

    def finish(self, mobs=()) -> None:
        self.scene.hold(self.left)

    def _when(self, mark: str) -> float:
        if mark not in self.line.marks:
            raise KeyError(f"No [[{mark}]] in this line; it has {sorted(self.line.marks)}")
        return self.line.marks[mark]

    # manim-voiceover names, so its scenes port easily
    time_until_bookmark = until

    def get_remaining_duration(self, buff: float = 0.0) -> float:
        return max(0.0, self.left + buff)


class _Narrated:
    """Mixin with everything that is not about the camera."""

    pad = 0.25        # breath after each spoken line
    max_still = 9.0   # `explainer check` reports longer stretches without motion

    def setup(self) -> None:
        super().setup()
        self._lines: list[dict] = []
        self._problems: list[dict] = []
        self._snaps: list[dict] = []
        self._last_motion = 0.0
        self._waiting = False
        self._out = Path(os.environ["EXPLAINER_OUT"]) if os.environ.get("EXPLAINER_OUT") else None
        self._checking = os.environ.get("EXPLAINER_MODE") == "check"

    # -- time ----------------------------------------------------------------------------------
    @property
    def clock(self) -> float:
        """Position in the video file. Everything is timed from here, so errors never add up."""
        return self.renderer.time

    def hold(self, seconds: float) -> None:
        """Wait, ignoring anything shorter than a frame."""
        if seconds >= 1 / config.frame_rate:
            if seconds > 2 and not any(len(m.family_members_with_points()) or hasattr(m, "pixel_array") for m in self.mobjects):
                self._report("empty", f"the screen is black for {seconds:.0f}s while the voice speaks")
            self.wait(seconds)

    def play(self, *args, **kw):
        if self._waiting:  # Scene.wait plays a Wait animation; that is not motion
            return super().play(*args, **kw)
        self._check_still()
        out = super().play(*args, **kw)
        self._last_motion = self.clock
        return out

    def wait(self, duration: float = 1.0, *args, **kw):
        self._waiting = True
        try:
            out = super().wait(duration, *args, **kw)
        finally:
            self._waiting = False
        if any(m.updaters for top in self.mobjects for m in top.get_family()):
            self._last_motion = self.clock
        return out

    def _check_still(self) -> None:
        still = self.clock - self._last_motion
        if still > self.max_still:
            at = self._last_motion
            said = next((ln["id"] for ln in self._lines if ln["start"] <= at + 1 <= ln["start"] + ln["duration"] + 1), "")
            self._report("static", f"nothing moves for {still:.0f}s from {int(at) // 60}:{int(at) % 60:02d} {('(' + said + ')') if said else ''}")

    # -- narration ------------------------------------------------------------------------------
    @contextmanager
    def say(self, text: str, caption: str | None = None, pad: float | None = None, linger: bool = False):
        """Speak `text` while the block animates; the block lasts at least as long as the voice.

        Pass linger=True when the picture should play on after the voice stops, e.g. a simulation.
        """
        n = len(self._lines) + 1
        line_id = f"{type(self).__name__}-{n:02d}"
        line = voice.speak(text, line_id, caption)
        for w in line.warnings:
            self._report("voice", w)
        start = self.clock
        if line.wav and self._out is None:  # preview with plain `manim`; the build mixes sound itself
            self.add_sound(line.wav)
        self._lines.append({"id": line_id, "start": start, **voice.as_dict(line), "text": line.text})
        v = Narration(self, line, start)
        yield v
        over = v.elapsed - v.duration
        if over > 1.0 and not linger:
            self._report("overrun", f"animation runs {over:.1f}s past the voice in {line_id}")
        v.finish()
        self._inspect(line_id)
        self.hold(self.pad if pad is None else pad)

    def narrate(self, text: str, **kw) -> None:
        """Speak over a picture that does not change."""
        with self.say(text, **kw):
            pass

    # -- stage ------------------------------------------------------------------------------------
    def clear_stage(self, *keep, run_time: float = 0.8, shift=0.3 * DOWN) -> None:
        """Fade out everything except `keep`."""
        kept = {id(m) for k in keep for m in k.get_family()}
        gone = [m for m in self.mobjects if id(m) not in kept and not any(id(f) in kept for f in m.get_family())]
        for m in gone:
            m.clear_updaters()
        if gone:
            self.play(*[FadeOut(m, shift=shift) for m in gone], run_time=run_time)

    def title_card(self, title: str, subtitle: str | None = None, hold: float = 1.2) -> None:
        """Chapter opening: centred title, optional line below, then clear."""
        t = underlined(title, size=style.TITLE)
        group = [t]
        if subtitle:
            group.append(words(subtitle, size=style.BODY, color=style.MUTED).next_to(t, DOWN, buff=0.45))
        self.play(LaggedStart(Write(t[0]), Create(t[1]), lag_ratio=0.5, run_time=1.4))
        if subtitle:
            self.play(FadeIn(group[1], shift=0.2 * UP), run_time=0.6)
        self.wait(hold)
        self.play(FadeOut(Group(*group), shift=0.3 * UP), run_time=0.6)

    # -- checks --------------------------------------------------------------------------------------
    def _report(self, kind: str, message: str, level: str = "warning") -> None:
        where = next((f"{Path(f.filename).name}:{f.lineno}" for f in inspect.stack()
                      if Path(f.filename).parent != Path(__file__).parent and "manim" not in f.filename
                      and "contextlib" not in f.filename), "?")
        self._problems.append({"t": round(self.clock, 2), "kind": kind, "level": level, "message": message, "where": where})

    def _inspect(self, label: str) -> None:
        """Snapshot the frame and look for layout mistakes."""
        if not self._checking:
            return
        for kind, level, msg in lint.layout(self):
            self._report(kind, msg, level)
        self.snap(label)

    def snap(self, label: str) -> None:
        """Save a still for the contact sheet (only during `explainer check`)."""
        if not (self._checking and self._out):
            return
        self.renderer.static_image = None
        self.renderer.update_frame(self, ignore_skipping=True)
        f = self._out / f"{len(self._snaps):03d}.png"
        self.renderer.camera.get_image().convert("RGB").save(f)
        self._snaps.append({"file": f.name, "t": round(self.clock, 2), "label": label})

    def tear_down(self) -> None:
        self._check_still()
        super().tear_down()
        if self._out:
            data = {"scene": type(self).__name__, "duration": self.clock, "lines": self._lines, "problems": self._problems,
                    "snaps": self._snaps}
            (self._out / "scene.json").write_text(json.dumps(data, indent=1))


class ExplainerScene(_Narrated, MovingCameraScene):
    """The scene to use by default. The camera can pan and zoom."""

    def zoom_to(self, mob, margin: float = 1.0, run_time: float = 1.5, **kw) -> None:
        self.play(self.camera.auto_zoom([mob], margin=margin, animate=True), run_time=run_time, **kw)

    def zoom_out(self, run_time: float = 1.2) -> None:
        self.play(self.camera.frame.animate.set(width=config.frame_width).move_to([0, 0, 0]), run_time=run_time)


class Explainer3DScene(_Narrated, ThreeDScene):
    """For surfaces and orbits. Put text on screen with `self.pin(mob)`."""

    def pin(self, *mobs) -> None:
        """Fix text to the screen while the camera turns. Call before animating it in."""
        self.add_fixed_in_frame_mobjects(*mobs)
        self.remove(*mobs)


__all__ = ["ExplainerScene", "Explainer3DScene", "Narration", "Scene"]

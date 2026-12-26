"""End-to-end: sync, joining, caching, layout report. Needs LaTeX and ffmpeg."""
import json
import shutil
import subprocess

import numpy as np
import pytest

from explainer import build, project, voice

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not (shutil.which("latex") and shutil.which("ffmpeg")), reason="needs latex, ffmpeg")]

SCENES = '''
from explainer import *
import random


class Many(ExplainerScene):
    """Sixty awkward run times: enough to expose rounding drift."""
    def construct(self):
        random.seed(1)
        s = Square()
        for k in range(20):
            with self.say("beep now") as v:
                self.play(s.animate.rotate(0.1), run_time=random.uniform(0.21, 0.5))
                self.play(LaggedStart(s.animate.shift(0.01 * UP), run_time=random.uniform(0.11, 0.4)))


class Again(Many):
    pass


class Messy(ExplainerScene):
    def construct(self):
        with self.say("Bad layout [[late]] here."):
            a = eq("E = mc^2")
            self.play(FadeIn(a, eq("F = ma")), run_time=0.5)
            self.play(FadeIn(eq("a + b + c + d + e + f + g + " * 4 + "h")), run_time=0.5)
            self.play(Create(Line(3 * LEFT, 3 * RIGHT)), run_time=0.5)
        self.clear_stage()
'''


@pytest.fixture(scope="module")
def prj(tmp_path_factory):
    d = tmp_path_factory.mktemp("video")
    (d / "scenes").mkdir()
    (d / "scenes" / "s.py").write_text(SCENES)
    (d / "beep.py").write_text("import sys,wave,array\n" "a=array.array('h',[0]*48000)\n" "a[0:480]=array.array('h',[20000]*480)\n"
                               "w=wave.open(sys.argv[1],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(a.tobytes());w.close()\n")
    (d / "video.yaml").write_text(f"title: Sync test\nvoice: {{backend: command, command: 'python3 {d}/beep.py {{out}}'}}\nscenes:\n"
                                  "  - {file: scenes/s.py, scene: Many, chapter: One}\n  - {file: scenes/s.py, scene: Again, chapter: Two}\n")
    return project.load(d)


def test_sound_stays_on_the_frame_across_joined_scenes(prj):
    """Each narration line is a click. In the finished file every click must sit where its scene says."""
    assert build.render(prj, prj.scenes, "draft", 2)
    out = build.join(prj, "draft")
    a = np.abs(voice.read_audio(out, 48000))
    want, off = [], 0.0
    for s in prj.scenes:
        m = json.loads((prj.build / "draft" / "clips" / f"{s.id}.json").read_text())
        assert abs(m["frames"] / m["fps"] - m["duration"]) < 0.04, "scene clock and video file disagree"
        want += [off + ln["start"] for ln in m["lines"]]
        off += m["frames"] / m["fps"]
    loud = np.flatnonzero(a > 0.25 * a.max())
    clicks = loud[np.r_[True, np.diff(loud) > 12000]] / 48000
    assert len(clicks) == len(want) == 40
    assert np.abs(clicks - want).max() < 0.03, "narration drifts"
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_chapters", "-show_streams", "-of", "json", str(out)],
                                      capture_output=True, text=True).stdout)
    assert [c["tags"]["title"] for c in probe["chapters"]] == ["One", "Two"]
    assert {s["codec_type"] for s in probe["streams"]} >= {"video", "audio", "subtitle"}
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert int(v["nb_frames"]) == round(off * 15)


def test_unchanged_scenes_are_not_drawn_again(prj, capsys):
    assert build.render(prj, prj.scenes, "draft", 2)
    assert capsys.readouterr().out.count("unchanged") == 2


def test_check_reports_the_mistakes(prj, capsys):
    prj.scenes.append(project.SceneSpec(3, "scenes/s.py", "Messy"))
    try:
        assert build.check(prj, prj.scenes[-1:], 1) is False
    finally:
        prj.scenes.pop()
    out = capsys.readouterr().out
    assert "overlaps" in out and "leaves the frame" in out and "runs through" in out
    assert (prj.build / "check" / "03_Messy" / "sheet.jpg").exists()


def test_equation_parts_and_morph():
    from manim import tempconfig
    from explainer import Morph, ExplainerScene, eq
    with tempconfig({"dry_run": True, "verbosity": "ERROR", "progress_bar": "none", "quality": "low_quality"}):
        e = eq(r"p_\theta(x) = \frac{e^{-\beta E(x)}}{Z}", colors={r"\beta": "#FF0000"})
        assert len(e.part("Z")) == 1 and len(e.part(r"\beta")) == 1 and len(e.part("x")) == 2 and len(e.part("E(x)", 0)) == 4
        with pytest.raises(ValueError):
            e.part("q")
        t = eq(r"\log p_\theta(x) = -\beta E(x) - \log Z")

        class S(ExplainerScene):
            def construct(self):
                self.add(e)
                self.play(Morph(e, t))
                self.end = list(self.mobjects)
        s = S(skip_animations=True)
        s.render()
        assert s.end == [t]


def test_long_derivations_scroll_inside_the_frame():
    from manim import config, tempconfig
    from explainer import Derivation, ExplainerScene
    with tempconfig({"dry_run": True, "verbosity": "ERROR", "progress_bar": "none", "quality": "low_quality"}):
        class S(ExplainerScene):
            def construct(self):
                d = Derivation(self)
                for k in range(12):
                    d.line(rf"x_{{{k}}} = \frac{{a}}{{b}} + {k}", why="because")
                    assert all(abs(m.get_y()) + m.height / 2 < config.frame_height / 2 for m in d.lines)
                self.left = len(d.lines)
        s = S(skip_animations=True)
        s.render()
        assert 3 < s.left < 12

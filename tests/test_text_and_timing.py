"""Narration parsing, word timing, captions and layout checks. Fast; no LaTeX needed."""
import base64
import io
import json

import numpy as np
import pytest

from explainer import build, project, voice
from explainer.equations import _find, colorize


@pytest.fixture
def prj(tmp_path, monkeypatch):
    (tmp_path / "video.yaml").write_text("title: T\nvoice: {backend: silent}\npronounce: {Ising: Eezing}\nscenes: []\n")
    monkeypatch.setenv("EXPLAINER_PROJECT", str(tmp_path))
    project._find.cache_clear()
    return tmp_path


def test_marks_point_at_the_following_word():
    text, marks = voice.parse("Lower it, [[freeze]] and order appears. [[end]]")
    assert text == "Lower it, and order appears."
    assert marks == {"freeze": 2, "end": 5}
    assert voice.parse("a <bookmark mark='x'/> b")[1] == {"x": 1}  # manim-voiceover syntax
    with pytest.raises(ValueError):
        voice.parse("[[a]] x [[a]] y")


def test_captions_keep_the_spelling_that_the_voice_changes(prj):
    line = voice.speak("The Ising model [[m]] is old.")
    assert "Ising" in line.text and [w[0] for w in line.words][1] == "Ising"
    assert voice.respell("Ising Isings", {"Ising": "Eezing"}) == "Eezing Isings"
    assert 0 < line.marks["m"] < line.duration


def test_latex_in_narration_is_reported(prj):
    assert voice.speak(r"where \beta is small").warnings


def test_word_times_are_ordered_and_inside_the_audio():
    ws = voice.spread_words("One two, three. Four five six.", 3.0)
    t = np.array([[a, b] for _, a, b in ws])
    assert (np.diff(t[:, 0]) > 0).all() and t[0, 0] >= 0 and t[-1, 1] <= 3.0


def test_elevenlabs_request_and_timings(prj, monkeypatch):
    """The live service needs a key; this checks our side of its documented interface."""
    (prj / "video.yaml").write_text("title: T\nvoice: {backend: elevenlabs, voice: abc}\nscenes: []\n")
    project._find.cache_clear()
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    wav = prj / "x.wav"
    voice.write_wav(wav, 0.1 * np.sin(np.arange(24000) / 20), 24000)
    text = "Hi there."
    reply = {"audio_base64": base64.b64encode(wav.read_bytes()).decode(),
             "alignment": {"characters": list(text), "character_start_times_seconds": [i / 10 for i in range(9)],
                           "character_end_times_seconds": [(i + 1) / 10 for i in range(9)]}}
    seen = {}

    def fake(req, timeout):
        seen.update(url=req.full_url, body=json.loads(req.data), key=req.headers["Xi-api-key"])
        return io.BytesIO(json.dumps(reply).encode())
    monkeypatch.setattr(voice.urllib.request, "urlopen", fake)
    line = voice.speak("Hi [[t]] there.")
    assert "/v1/text-to-speech/abc/with-timestamps" in seen["url"] and seen["body"]["text"] == text and seen["key"] == "test-key"
    assert line.exact and line.marks["t"] == pytest.approx(0.3) and line.duration == pytest.approx(1.0, abs=0.01)


def test_recorded_voice_uses_your_take_and_notices_a_new_one(prj):
    (prj / "video.yaml").write_text("title: T\nvoice: {backend: recorded}\nscenes: []\n")
    project._find.cache_clear()
    assert voice.speak("Hello there.", "S-01").warnings  # not recorded yet
    (prj / "recordings").mkdir()
    for dur in (1.5, 2.5):
        voice.write_wav(prj / "recordings" / "S-01.wav", np.zeros(int(48000 * dur)), 48000)
        assert voice.speak("Hello there.", "S-01").duration == pytest.approx(dur, abs=0.01)


def test_srt_is_valid_and_does_not_overlap():
    ln = {"text": "One two three. " * 12, "duration": 20.0, "words": voice.spread_words("One two three. " * 12, 20.0)}
    srt = build.captions([(0.0, ln), (20.5, ln)])
    cues = [c.split("\n") for c in srt.strip().split("\n\n")]
    sec = lambda s: sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))  # noqa: E731
    spans = [tuple(map(sec, c[1].split(" --> "))) for c in cues]
    assert all(a < b for a, b in spans) and all(x[1] <= y[0] for x, y in zip(spans, spans[1:]))
    assert all(len(row) <= 42 for c in cues for row in c[2:]) and all(len(c) <= 4 for c in cues)


def test_music_ducks_under_speech(tmp_path):
    prj = project.Project(tmp_path, music={"file": "m.wav", "volume_db": -20, "duck_db": 12})
    voice.write_wav(tmp_path / "m.wav", 0.5 * np.sin(2 * np.pi * 220 * np.arange(build.SR) / build.SR), build.SR)
    n = 12 * build.SR
    speech = np.zeros(n, np.float32)
    speech[5 * build.SR: 7 * build.SR] = 0.3 * np.sin(np.arange(2 * build.SR) / 30)
    bed = build._music_bed(prj, n, speech)
    rms = lambda a, b: np.sqrt(np.mean(bed[int(a * build.SR):int(b * build.SR)]**2))  # noqa: E731
    assert 20 * np.log10(rms(5.8, 6.2) / rms(3, 3.4)) == pytest.approx(-12, abs=1)
    assert abs(bed[0]) < 1e-3 and abs(bed[-1]) < 1e-3


def test_symbols_are_found_only_as_symbols():
    assert [s for s, _ in _find(r"\beta x + \betax \exp(x) \text{x}", ["x", r"\beta"])] == [0, 6, 22]
    out = colorize(r"p_\theta(x)", {r"\theta": "#FF0000"})
    assert out == r"p_{\color[HTML]{FF0000}\theta}(x)"


def test_scene_selection_and_yaml_errors(tmp_path):
    (tmp_path / "video.yaml").write_text("scenes:\n" + "".join(f"  - {{file: a.py, scene: S{i}}}\n" for i in range(1, 6)))
    p = project.load(tmp_path)
    assert [s.scene for s in p.pick(["2-3", "S5", "3"])] == ["S2", "S3", "S5"]
    with pytest.raises(SystemExit):
        p.pick(["nope"])
    (tmp_path / "video.yaml").write_text("titel: oops\n")
    with pytest.raises(SystemExit, match="unknown keys"):
        project.load(tmp_path)


def test_greek_xi_is_flagged_as_a_roman_numeral():
    pytest.importorskip("kokoro_onnx")
    assert voice.misreadings("Take a picture and call it xi, then mix.") == ["xi"]
    assert voice.misreadings("I did it") == []

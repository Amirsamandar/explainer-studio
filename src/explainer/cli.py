"""Command line: explainer new | check | render | say | script | strip | doctor"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import project
from .project import QUALITIES


def _jobs(n: int | None) -> int:
    return n or max(1, min(6, (os.cpu_count() or 2) // 2 if (os.cpu_count() or 2) > 4 else os.cpu_count() or 1))


def cmd_new(a) -> int:
    dst = Path(a.name)
    if dst.exists() and any(dst.iterdir()):
        raise SystemExit(f"{dst} already exists and is not empty")
    shutil.copytree(Path(__file__).parent / "template", dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    y = dst / "video.yaml"
    y.write_text(y.read_text().replace("TITLE", re.sub(r"[-_]+", " ", dst.name).title()))
    print(f"Created {dst}. Next:\n  cd {dst}\n  explainer check\n  explainer render -q draft")
    return 0


def cmd_check(a) -> int:
    from . import build
    prj = project.load(a.project)
    if a.silent:
        os.environ["EXPLAINER_VOICE"] = "silent"
    return 0 if build.check(prj, prj.pick(a.scenes), _jobs(a.jobs)) else 1


def cmd_render(a) -> int:
    from . import build
    prj = project.load(a.project)
    if a.silent:
        os.environ["EXPLAINER_VOICE"] = "silent"
    if not build.render(prj, prj.pick(a.scenes), a.quality, _jobs(a.jobs), a.force):
        return 1
    if a.scenes and not a.join:
        print(f"Clips: {prj.build / a.quality / 'clips'}  (add --join to rebuild the full video)")
        return 0
    build.join(prj, a.quality, Path(a.out) if a.out else None)
    return 0


def cmd_script(a) -> int:
    """The narration as text, from the last check: for proofreading, or for recording your own voice."""
    from .build import fmt
    prj = project.load(a.project)
    out, t = [f"# {prj.title}\n"], 0.0
    for s in prj.scenes:
        f = prj.build / "check" / s.id / "scene.json"
        if not f.exists():
            raise SystemExit("Run `explainer check` first")
        d = json.loads(f.read_text())
        out.append(f"\n## {s.chapter or s.scene}  ({fmt(t)})\n")
        out += [f"**{ln['id']}** ({ln['duration']:.1f}s)  {ln['text']}\n" for ln in d["lines"]]
        t += d["duration"]
    dst = prj.build / "script.md"
    dst.write_text("\n".join(out), encoding="utf-8")
    print(f"{dst}  ({fmt(t)})\nTo use your own voice: record each line as recordings/<id>.wav and set voice.backend: recorded")
    return 0


def cmd_say(a) -> int:
    """Hear one sentence, or read its phonemes: the way to test names and unusual words."""
    from . import voice
    prj = project.current()
    cfg = {**prj.voice, **({"voice": a.voice} if a.voice else {})}
    spoken = voice.respell(a.text, prj.pronounce)
    lang = cfg.get("lang", "en-us")
    print("spoken:  ", spoken)
    if cfg.get("backend", "kokoro") == "kokoro":
        print("phonemes:", voice.phonemes(spoken, lang))
        for w in voice.misreadings(spoken, lang):
            print(f"warning:  {w!r} is read as a Roman numeral")
    if a.out:
        import numpy as np
        prj.voice.update(cfg)
        audio, sr, _ = voice.BACKENDS[cfg.get("backend", "kokoro")](spoken, cfg)
        voice.write_wav(Path(a.out), np.asarray(audio, dtype=np.float32), sr)
        print("audio:   ", a.out)
    return 0


def cmd_strip(a) -> int:
    from . import build
    print(build.film_strip(Path(a.video), Path(a.out), a.start, a.end, a.n))
    return 0


def cmd_doctor(a) -> int:
    ok = True

    def row(good, name, detail):
        nonlocal ok
        ok &= bool(good)
        print(f"  {'ok     ' if good else 'MISSING'} {name:<16}{detail}")
    row(sys.version_info >= (3, 10), "python", sys.version.split()[0])
    for tool, why in (("ffmpeg", "joins clips and sound"), ("ffprobe", "comes with ffmpeg"), ("latex", "typesets equations"),
                      ("dvisvgm", "turns equations into shapes")):
        row(shutil.which(tool), tool, shutil.which(tool) or why)
    if shutil.which("kpsewhich"):
        for sty in ("standalone.cls", "xcolor.sty", "amsmath.sty", "bm.sty"):
            hit = subprocess.run(["kpsewhich", sty], capture_output=True, text=True).stdout.strip()
            row(hit, sty, "found" if hit else "install texlive-latex-extra")
    try:
        import warnings
        warnings.filterwarnings("ignore", category=SyntaxWarning)
        import manim
        row(True, "manim", manim.__version__)
    except Exception as e:  # noqa: BLE001
        row(False, "manim", repr(e)[:90])
    try:
        import kokoro_onnx  # noqa: F401
        from .voice import MODEL_FILES, ensure_kokoro, model_dir
        if a.download:
            ensure_kokoro()
        have = all((model_dir() / f).exists() for f in MODEL_FILES)
        row(have, "voice model", str(model_dir()) if have else "run `explainer doctor --download` (190 MB), or it downloads on first use")
    except ImportError:
        row(False, "kokoro voice", "pip install 'explainer-studio[voice]', or use another backend")
    if not ok:
        print("\nUbuntu/Debian: sudo apt install ffmpeg texlive-latex-extra texlive-fonts-recommended cm-super dvisvgm libpango1.0-dev\n"
              "macOS:         brew install ffmpeg pango pkg-config && brew install --cask mactex-no-gui")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="explainer", description="Long, narrated science videos from code.")
    sub = ap.add_subparsers(required=True)

    def add(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(fn=fn)
        return p
    p = add("new", cmd_new, "start a video folder")
    p.add_argument("name")
    for name, fn, h in (("check", cmd_check, "fast dry run: stills, layout problems, exact timing"),
                        ("render", cmd_render, "draw the scenes and build the video")):
        p = add(name, fn, h)
        p.add_argument("scenes", nargs="*", help="scene names, numbers or ranges like 3-5; default all")
        p.add_argument("--project", default=".")
        p.add_argument("-j", "--jobs", type=int)
        p.add_argument("--silent", action="store_true", help="skip speech; estimate its length")
        if name == "render":
            p.add_argument("-q", "--quality", choices=list(QUALITIES), default="high")
            p.add_argument("--force", action="store_true", help="redraw unchanged scenes too")
            p.add_argument("--join", action="store_true", help="also rebuild the full video when only some scenes were named")
            p.add_argument("-o", "--out")
    p = add("script", cmd_script, "write the narration to build/script.md")
    p.add_argument("--project", default=".")
    p = add("say", cmd_say, "test how the voice pronounces something")
    p.add_argument("text")
    p.add_argument("-v", "--voice")
    p.add_argument("-o", "--out", help="also write the audio to this wav file")
    p = add("strip", cmd_strip, "evenly spaced frames of a video in one picture")
    p.add_argument("video")
    p.add_argument("-o", "--out", default="strip.jpg")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("-n", type=int, default=20)
    p = add("doctor", cmd_doctor, "check that everything needed is installed")
    p.add_argument("--download", action="store_true", help="also fetch the voice model")
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

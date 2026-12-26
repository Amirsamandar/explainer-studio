"""From scenes to one finished video.

check   run every scene without drawing the in-between frames: stills, layout report, true timing
render  draw each scene to its own clip, in parallel, skipping scenes that have not changed
join    concatenate the clips without re-encoding and lay one continuous soundtrack under them
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import voice
from .project import QUALITIES, Project, SceneSpec

SR = 48000


def _run_worker(prj: Project, s: SceneSpec, mode: str, size: str, out: Path, jobs: int) -> tuple[bool, str]:
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    env = {**os.environ, "EXPLAINER_JOBS": str(jobs), "PYTHONWARNINGS": "ignore"}
    if jobs > 1:
        env.setdefault("OMP_NUM_THREADS", str(max(1, (os.cpu_count() or 2) // jobs)))
    p = subprocess.run([sys.executable, "-m", "explainer.worker", "--project", str(prj.root), "--file", s.file, "--scene", s.scene,
                        "--out", str(out), "--mode", mode, "--size", size, "--tex", str(prj.build / "tex" / s.id)],
                       env=env, capture_output=True, text=True)
    log = p.stdout + p.stderr
    (out / "log.txt").write_text(log)
    return p.returncode == 0 and (out / "scene.json").exists(), log


def _tail(log: str, n: int = 9) -> str:
    lines = [ln for ln in log.splitlines() if ln.strip()]
    return "\n".join("    " + ln for ln in lines[-n:])


def fmt(t: float) -> str:
    t = int(round(t))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def _pool(prj, scenes, jobs, fn):
    # Fetch the voice model once, before several workers try to.
    if (os.environ.get("EXPLAINER_VOICE") or prj.voice.get("backend", "kokoro")) == "kokoro":
        voice.ensure_kokoro()
    with ThreadPoolExecutor(jobs) as ex:
        return list(ex.map(fn, scenes))


# --- check ---------------------------------------------------------------------------------------------

def check(prj: Project, scenes: list[SceneSpec], jobs: int, sheet: bool = True) -> bool:
    def one(s: SceneSpec):
        out = prj.build / "check" / s.id
        ok, log = _run_worker(prj, s, "check", "854x480@15", out, jobs)
        if ok and sheet:
            contact_sheet(out)
        return ok, log
    results = _pool(prj, scenes, jobs, one)
    good, total = True, 0.0
    print(f"\n{'scene':<28}{'length':>8}{'lines':>7}{'words':>7}  problems")
    details = []
    for s, (ok, log) in zip(scenes, results):
        if not ok:
            good = False
            print(f"{s.id:<28}{'-':>8}{'-':>7}{'-':>7}  FAILED")
            details.append(f"\n{s.id} failed:\n{_tail(log)}\n    full log: {prj.build / 'check' / s.id / 'log.txt'}")
            continue
        d = json.loads((prj.build / "check" / s.id / "scene.json").read_text())
        total += d["duration"]
        nw = sum(len(ln["words"]) for ln in d["lines"])
        errs = [p for p in d["problems"] if p["level"] == "error"]
        good &= not errs
        print(f"{s.id:<28}{fmt(d['duration']):>8}{len(d['lines']):>7}{nw:>7}  "
              + (f"{len(errs)} errors, {len(d['problems']) - len(errs)} warnings" if d["problems"] else "none"))
        seen: OrderedDict = OrderedDict()
        for p in d["problems"]:
            k = (p["kind"], p["message"])
            seen.setdefault(k, [p, 0])[1] += 1
        if seen:
            details.append(f"\n{s.id}")
            for (kind, msg), (p, n) in seen.items():
                details.append(f"  {p['level']:<8}{kind:<11}{fmt(p['t']):>6}  {msg}" + (f"  (x{n})" if n > 1 else "") + f"  [{p['where']}]")
    print(f"{'total':<28}{fmt(total):>8}")
    print("\n".join(details))
    if sheet:
        print(f"\nContact sheets: {prj.build / 'check'}/<scene>/sheet.jpg")
    return good


def contact_sheet(out: Path, cols: int = 3) -> Path | None:
    from PIL import Image, ImageDraw, ImageFont
    d = json.loads((out / "scene.json").read_text())
    if not d["snaps"]:
        return None
    w, h, bar = 560, 315, 46
    rows = -(-len(d["snaps"]) // cols)
    im = Image.new("RGB", (cols * (w + 8), rows * (h + bar + 8)), "#3a3a3a")
    dr = ImageDraw.Draw(im)
    font = ImageFont.load_default(15)
    said = {ln["id"]: ln["text"] for ln in d["lines"]}
    for i, s in enumerate(d["snaps"]):
        x, y = (i % cols) * (w + 8), (i // cols) * (h + bar + 8)
        im.paste(Image.open(out / s["file"]).resize((w, h), Image.LANCZOS), (x, y))
        txt = f"{fmt(s['t'])} {s['label'].split('-')[-1]}  " + said.get(s["label"], "")
        dr.multiline_text((x + 4, y + h + 3), "\n".join(textwrap.wrap(textwrap.shorten(txt, 145, placeholder=" ..."), 74)[:2]),
                          fill="white", font=font, spacing=2)
    f = out / "sheet.jpg"
    im.save(f, quality=88)
    return f


# --- render --------------------------------------------------------------------------------------------------

def fingerprint(prj: Project, s: SceneSpec, size: str) -> str:
    """Changes when the scene, a helper it could import, the voice settings, assets or the engine change."""
    h = hashlib.sha256(size.encode())
    path = prj.root / s.file
    helpers = [p for p in sorted(path.parent.glob("*.py")) if p != path and not any((prj.root / o.file) == p for o in prj.scenes)]
    src = path.read_text(encoding="utf-8")
    assets = [p for p in sorted((prj.root / "assets").rglob("*")) if p.is_file() and p.name in src]
    takes = sorted((prj.root / "recordings").glob(f"{s.scene}-*")) if prj.voice.get("backend") == "recorded" else []
    engine = [p for p in sorted(Path(__file__).parent.glob("*.py")) if p.name not in ("cli.py", "lint.py")]  # these draw nothing
    for p in [path, *helpers, *engine, *assets, *takes]:
        h.update(p.name.encode())
        h.update(p.read_bytes())
    h.update(json.dumps([s.scene, prj.voice, prj.pronounce, os.environ.get("EXPLAINER_VOICE")], sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def frames_in(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return int(re.findall(r"\d+", r.stdout)[0])


def render(prj: Project, scenes: list[SceneSpec], quality: str, jobs: int, force: bool = False) -> bool:
    w, h, fps = QUALITIES[quality]
    size = f"{w}x{h}@{fps}"
    clips = prj.build / quality / "clips"
    clips.mkdir(parents=True, exist_ok=True)

    def one(s: SceneSpec):
        clip, meta = clips / f"{s.id}.mp4", clips / f"{s.id}.json"
        fp = fingerprint(prj, s, size)
        if not force and clip.exists() and meta.exists() and json.loads(meta.read_text()).get("fingerprint") == fp:
            print(f"  {s.id}: unchanged", flush=True)
            return True
        t0 = time.time()
        out = prj.build / quality / "work" / s.id
        ok, log = _run_worker(prj, s, "render", size, out, jobs)
        if not ok:
            print(f"  {s.id}: FAILED\n{_tail(log)}\n    full log: {out / 'log.txt'}", flush=True)
            return False
        d = json.loads((out / "scene.json").read_text())
        tmp = clip.with_suffix(".part.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", d.pop("movie"), "-map", "0:v:0", "-c", "copy", str(tmp)], check=True)
        n = frames_in(tmp)
        d.update(fingerprint=fp, frames=n, fps=fps)
        tmp.replace(clip)
        meta.write_text(json.dumps(d))
        shutil.rmtree(out, ignore_errors=True)
        drift = abs(n / fps - d["duration"])
        note = f"  (clock is {drift:.2f}s off the file)" if drift > 0.1 else ""
        print(f"  {s.id}: {fmt(n / fps)} of video in {fmt(time.time() - t0)}{note}", flush=True)
        return True
    print(f"Rendering {len(scenes)} scene(s) at {size}, {jobs} at a time")
    return all(_pool(prj, scenes, jobs, one))


# --- join -----------------------------------------------------------------------------------------------------

def captions(lines: list[tuple[float, dict]], width: int = 42) -> str:
    """SRT with at most two rows per caption, cut at sentence ends where possible."""
    cues = []
    for offset, ln in lines:
        cur: list = []
        # captions may deliberately differ from the spoken words
        ws = ln["words"] if ln["text"].split() == [w[0] for w in ln["words"]] else voice.spread_words(ln["text"], ln["duration"])
        for w in ws:
            cur.append(w)
            txt = " ".join(c[0] for c in cur)
            if len(txt) >= 2 * width - 10 or (w[0][-1] in ".?!" and len(txt) > 14):
                cues.append((offset, cur))
                cur = []
        if cur:
            cues.append((offset, cur))
    def stamp(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    out = []
    for i, (off, ws) in enumerate(cues, 1):
        start, end = off + ws[0][1], off + ws[-1][2] + 0.25
        if i < len(cues):
            end = min(end, cues[i][0] + cues[i][1][0][1] - 0.02)
        out.append(f"{i}\n{stamp(start)} --> {stamp(max(end, start + 0.3))}\n" + "\n".join(textwrap.wrap(" ".join(w[0] for w in ws), width)) + "\n")
    return "\n".join(out)


def _music_bed(prj: Project, n: int, speech: np.ndarray) -> np.ndarray:
    """Loop the track under the voice and duck it while someone is speaking."""
    m = prj.music
    track = voice.read_audio(prj.root / m["file"], SR)
    bed = np.tile(track, -(-n // len(track)))[:n] * 10 ** (float(m.get("volume_db", -24)) / 20)
    hop = SR // 50
    level = np.sqrt(np.add.reduceat(speech**2, np.arange(0, n, hop)) / hop)
    talk = (level > 0.004).astype(float)
    kernel = np.hanning(51) / np.hanning(51).sum()
    talk = np.clip(np.convolve(np.pad(talk, 25, mode="edge"), kernel, "valid") * 1.6, 0, 1)
    gain = 10 ** (-float(m.get("duck_db", 8)) * talk / 20)
    bed *= np.repeat(gain, hop)[:n]
    f = min(n // 2, 2 * SR)
    bed[:f] *= np.linspace(0, 1, f)
    bed[-f:] *= np.linspace(1, 0, f)
    return bed


def join(prj: Project, quality: str, out: Path | None = None) -> Path:
    clips = prj.build / quality / "clips"
    metas = []
    for s in prj.scenes:
        f = clips / f"{s.id}.json"
        if not f.exists():
            raise SystemExit(f"{s.id} is not rendered at quality {quality!r}; run `explainer render -q {quality}`")
        metas.append(json.loads(f.read_text()))
    work = prj.build / quality
    listing = work / "clips.txt"
    listing.write_text("".join(f"file '{(clips / (s.id + '.mp4')).as_posix()}'\n" for s in prj.scenes))

    # Offsets come from frame counts, not from requested durations: this is what keeps a long
    # video in sync from the first minute to the last.
    fps = metas[0]["fps"]
    starts = np.concatenate([[0], np.cumsum([m["frames"] for m in metas])]) / fps
    n = int(np.ceil(starts[-1] * SR))
    mix = np.zeros(n, np.float32)
    spoken = []
    for m, off in zip(metas, starts):
        for ln in m["lines"]:
            spoken.append((off + ln["start"], ln))
            if ln.get("wav"):
                wav = Path(ln["wav"])
                if not wav.exists():
                    wav = prj.build / "voice" / wav.name
                a = voice.read_audio(wav, SR)
                i = int(round((off + ln["start"]) * SR))
                a = a[: n - i]
                mix[i: i + len(a)] += a
    if prj.music:
        mix = mix + _music_bed(prj, n, mix).astype(np.float32)
    peak = float(np.abs(mix).max()) or 1.0
    voice.write_wav(work / "sound.wav", mix / max(peak, 1.0), SR)

    (work / "captions.srt").write_text(captions(spoken), encoding="utf-8")
    chapters = [(float(t), s.chapter) for s, t in zip(prj.scenes, starts) if s.chapter]
    if chapters and chapters[0][0] > 0:
        chapters.insert(0, (0.0, "Introduction"))
    (work / "chapters.txt").write_text("\n".join(f"{fmt(t)} {c}" for t, c in chapters) + "\n", encoding="utf-8")
    esc = lambda x: re.sub(r"([=;#\\\n])", r"\\\1", x)  # noqa: E731
    ff = [";FFMETADATA1", f"title={esc(prj.title)}", f"artist={esc(prj.author)}"]
    for (t, c), e in zip(chapters, [t for t, _ in chapters[1:]] + [float(starts[-1])]):
        ff += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}", f"END={int(e * 1000)}", f"title={esc(c)}"]
    (work / "meta.txt").write_text("\n".join(ff), encoding="utf-8")

    slug = re.sub(r"[^\w]+", "-", prj.title.lower()).strip("-") or "video"
    out = out or prj.build / f"{slug}-{quality}.mp4"
    tmp = out.with_suffix(".part.mp4")
    loud = [] if peak == 1.0 and not mix.any() else ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(work / "sound.wav"),
                    "-i", str(work / "captions.srt"), "-f", "ffmetadata", "-i", str(work / "meta.txt"),
                    "-map", "0:v", "-map", "1:a", *(["-map", "2:s", "-c:s", "mov_text"] if spoken else []), "-map_metadata", "3",
                    "-map_chapters", "3", "-c:v", "copy", *loud, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                    str(tmp)], check=True)
    tmp.replace(out)
    shutil.copy(work / "captions.srt", out.with_suffix(".srt"))
    shutil.copy(work / "chapters.txt", out.with_name(out.stem + "-chapters.txt"))
    print(f"\n{out}  ({fmt(starts[-1])}, {out.stat().st_size / 1e6:.0f} MB)\ncaptions: {out.with_suffix('.srt').name}   "
          f"chapters: {out.stem}-chapters.txt")
    return out


# --- looking at a finished video ------------------------------------------------------------------------------

def film_strip(video: Path, out: Path, start: float = 0, end: float | None = None, n: int = 20, cols: int = 4) -> Path:
    """Evenly spaced frames from a video in one picture."""
    from PIL import Image, ImageDraw, ImageFont
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True, check=True).stdout)
    end = min(end or dur, dur) - 0.1
    ts = np.linspace(start, end, n)
    w, h = 480, 270
    sheet = Image.new("RGB", (cols * (w + 4), -(-n // cols) * (h + 4)), "#3a3a3a")
    dr, font = ImageDraw.Draw(sheet), ImageFont.load_default(16)
    for i, t in enumerate(ts):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        if len(raw) == w * h * 3:
            x, y = (i % cols) * (w + 4), (i // cols) * (h + 4)
            sheet.paste(Image.frombytes("RGB", (w, h), raw), (x, y))
            dr.text((x + 5, y + 3), f"{int(t) // 60}:{t % 60:04.1f}", fill="yellow", font=font)
    sheet.save(out, quality=90)
    return out

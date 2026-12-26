"""Narration: text in, audio plus word timings out, cached on disk.

Mark a moment in the text with [[name]] and the scene can wait for the exact word:

    "Lower the temperature, [[freeze]] and order appears."

Backends (video.yaml, `voice.backend`):
  kokoro      free, offline neural voice with true phoneme timings (default)
  elevenlabs  cloned or premium voices, true character timings; needs ELEVENLABS_API_KEY
  recorded    your own takes from recordings/<SceneName>-<nn>.wav; run `explainer script` for the list
  command     any program that writes a wav: `command: "piper -m voice.onnx -f {out} < {textfile}"`
  silent      no sound, realistic timing; for drafting
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shlex
import subprocess
import urllib.request
import wave
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import project

MARK = re.compile(r"\s*\[\[([\w-]+)\]\]\s*")
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
MODEL_FILES = ("kokoro-v1.0.fp16.onnx", "voices-v1.0.bin")
CACHE_VERSION = 3


@dataclass
class Line:
    text: str                      # what the captions show
    duration: float
    marks: dict[str, float]
    words: list[list]              # [word, start, end]
    wav: str | None = None
    exact: bool = True             # False when word times are estimated
    warnings: list[str] = field(default_factory=list)


def model_dir() -> Path:
    return Path(os.environ.get("EXPLAINER_MODELS", Path.home() / ".cache" / "explainer" / "kokoro"))


def ensure_kokoro(quiet: bool = False) -> Path:
    d = model_dir()
    d.mkdir(parents=True, exist_ok=True)
    for name in MODEL_FILES:
        if not (d / name).exists():
            if not quiet:
                print(f"Downloading voice model {name} ...", flush=True)
            tmp = d / f"{name}.{os.getpid()}.part"
            urllib.request.urlretrieve(MODEL_URL + name, tmp)
            tmp.replace(d / name)
    return d


# --- text -----------------------------------------------------------------------------------

def parse(raw: str) -> tuple[str, dict[str, int]]:
    """Strip [[marks]]; return clean text and, per mark, the index of the word that follows it."""
    raw = re.sub(r"<bookmark\s+mark\s*=\s*['\"]([\w-]+)['\"]\s*/>", r"[[\1]]", raw)  # manim-voiceover syntax
    marks, out, pos = {}, [], 0
    for m in MARK.finditer(raw):
        out.append(raw[pos:m.start()])
        if m.group(1) in marks:
            raise ValueError(f"Mark [[{m.group(1)}]] is used twice in one line")
        marks[m.group(1)] = len(" ".join(out).split())
        pos = m.end()
    out.append(raw[pos:])
    text = " ".join(" ".join(out).split())
    return re.sub(r"\s+([,.;:!?])", r"\1", text), marks


def respell(text: str, table: dict[str, str]) -> str:
    """Apply the pronunciation table to what is spoken; captions keep the original spelling."""
    for k in sorted(table, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", table[k], text)
    return text


def estimate_duration(text: str, wpm: float = 155) -> float:
    return 0.2 + len(text.split()) * 60 / wpm + 0.25 * len(re.findall(r"[.!?;:]", text)) + 0.12 * text.count(",")


def spread_words(text: str, duration: float) -> list[list]:
    """Estimated word times: proportional to length, with pauses at punctuation."""
    ws = text.split()
    cost = [len(w) + 1.5 + (6 if w[-1] in ".!?;:" else 3 if w[-1] == "," else 0) for w in ws]
    edges = np.concatenate([[0], np.cumsum(cost)]) / max(sum(cost), 1) * (duration - 0.15) + 0.05
    return [[w, round(float(a), 3), round(float(b), 3)] for w, a, b in zip(ws, edges[:-1], edges[1:])]


# --- audio helpers ----------------------------------------------------------------------------

def write_wav(path: Path, audio: np.ndarray, sr: int) -> None:
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    tmp = path.with_suffix(f".{os.getpid()}.part")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    tmp.replace(path)


def read_audio(path: str | Path, sr: int) -> np.ndarray:
    """Any audio file as mono float32 at `sr`."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").copy()


# --- backends ----------------------------------------------------------------------------------
# Each returns (audio, sample_rate, word_starts_and_ends or None).

_kokoro = None


def phonemes(text: str, lang: str = "en-us") -> str:
    """How the default voice will pronounce something, in IPA."""
    import kokoro_onnx.tokenizer as kt
    global _tokenizer
    if _tokenizer is None:
        _tokenizer = kt.Tokenizer()
    return _tokenizer.phonemize(text, lang)


_tokenizer = None


def misreadings(text: str, lang: str = "en-us") -> list[str]:
    """Words the voice would take for Roman numerals: "call it xi" becomes "call it Roman eleven"."""
    out = []
    for w in sorted(set(re.findall(r"[A-Za-z]+", text))):
        if re.fullmatch(r"(?i)[ivxlcdm]{2,}", w) and "ɹˌoʊmən" in phonemes(w, lang):
            out.append(w)
    return out


def _speak_kokoro(text: str, cfg: dict):
    global _kokoro
    if _kokoro is None:
        try:
            import onnxruntime as ort
            from kokoro_onnx import Kokoro
        except ImportError as e:
            raise SystemExit("The kokoro voice needs: pip install 'explainer-studio[voice]'") from e
        d = ensure_kokoro()
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        opts.intra_op_num_threads = max(1, (os.cpu_count() or 2) // int(os.environ.get("EXPLAINER_JOBS", 1)))
        sess = ort.InferenceSession(str(d / MODEL_FILES[0]), opts, providers=["CPUExecutionProvider"])
        _kokoro = Kokoro.from_session(sess, str(d / MODEL_FILES[1]))
    lang = cfg.get("lang", "en-us")
    audio, sr, timing = _kokoro.create_timed(text, voice=cfg.get("voice", "am_michael"), speed=float(cfg.get("speed", 1.0)),
                                             lang=lang, sentence_pause=float(cfg.get("sentence_pause", 0.35)),
                                             clause_pause=float(cfg.get("clause_pause", 0.12)))
    if not timing:
        return audio, sr, None
    # Word k starts where the phonemes of the first k words end. Phonemising the prefix keeps
    # this right even when one written word is several spoken ones ("1982").
    phon = lambda s: _kokoro.tokenizer.phonemize(s, lang).strip()  # noqa: E731
    ws = text.split()
    total = len(phon(text))
    at = [len(phon(" ".join(ws[:k]))) + 1 if k else 0 for k in range(len(ws) + 1)]
    idx = [min(len(timing) - 1, round(a * len(timing) / total)) for a in at]
    starts = [timing[i].start for i in idx[:-1]]
    ends = [timing[max(i - 2, 0)].end for i in idx[1:-1]] + [timing[-1].end]
    return audio, sr, [(s, max(e, s + 0.02)) for s, e in zip(starts, ends)]


def _speak_elevenlabs(text: str, cfg: dict):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("voice.backend is elevenlabs, but the ELEVENLABS_API_KEY environment variable is not set.")
    if not cfg.get("voice"):
        raise SystemExit("Set voice.voice in video.yaml to your ElevenLabs voice ID.")
    body = {"text": text, "model_id": cfg.get("model", "eleven_multilingual_v2")}
    if cfg.get("settings"):
        body["voice_settings"] = cfg["settings"]
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice']}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
    tmp = project.current().build / "voice" / f"tmp-{os.getpid()}.mp3"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(base64.b64decode(data["audio_base64"]))
    audio = read_audio(tmp, 44100)
    tmp.unlink()
    al = data.get("alignment")
    return audio, 44100, word_times_from_chars(al, text) if al else None


def word_times_from_chars(al: dict, text: str) -> list[tuple[float, float]] | None:
    out, word = [], None
    for c, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c.isspace():
            if word:
                out.append(tuple(word))
            word = None
        else:
            word = [s, e] if word is None else [word[0], e]
    if word:
        out.append(tuple(word))
    return out if len(out) == len(text.split()) else None


def _speak_command(text: str, cfg: dict):
    d = project.current().build / "voice"
    d.mkdir(parents=True, exist_ok=True)
    out, txt = d / f"cmd-{os.getpid()}.wav", d / f"cmd-{os.getpid()}.txt"
    txt.write_text(text, encoding="utf-8")
    subprocess.run(cfg["command"].format(out=shlex.quote(str(out)), textfile=shlex.quote(str(txt))), shell=True, check=True)
    audio = read_audio(out, 48000)
    out.unlink()
    txt.unlink()
    return audio, 48000, None


BACKENDS = {"kokoro": _speak_kokoro, "elevenlabs": _speak_elevenlabs, "command": _speak_command}


# --- public ---------------------------------------------------------------------------------------

def speak(raw: str, line_id: str = "line-00", caption: str | None = None) -> Line:
    """Synthesise one narration line, or fetch it from build/voice."""
    prj = project.current()
    cfg = dict(prj.voice)
    backend = os.environ.get("EXPLAINER_VOICE") or cfg.get("backend", "kokoro")
    text, mark_words = parse(raw)
    spoken = respell(text, prj.pronounce)
    warnings = []
    if re.search(r"[\\$_^{}]", spoken):
        warnings.append("narration contains LaTeX characters; write the words a person would say")

    recorded = None
    if backend == "recorded":
        hits = sorted((prj.root / "recordings").glob(f"{line_id}.*"))
        if hits:
            recorded = hits[0]
        else:
            warnings.append(f"no recording recordings/{line_id}.wav yet; timing is estimated")
            backend = "silent"

    store = prj.build / "voice"
    store.mkdir(parents=True, exist_ok=True)
    ident = [CACHE_VERSION, backend, {k: v for k, v in cfg.items() if k != "backend"}, spoken]
    if recorded:
        ident.append([recorded.stat().st_mtime_ns, recorded.stat().st_size])
    key = hashlib.sha256(json.dumps(ident, sort_keys=True, default=str).encode()).hexdigest()[:20]
    meta, wav = store / f"{key}.json", store / f"{key}.wav"

    if meta.exists() and (backend == "silent" or wav.exists()):
        got = json.loads(meta.read_text())
    else:
        if backend == "silent":
            got = {"duration": estimate_duration(spoken), "times": None}
        else:
            if recorded:
                audio, sr, times = read_audio(recorded, 48000), 48000, None
            elif backend in BACKENDS:
                audio, sr, times = BACKENDS[backend](spoken, cfg)
            else:
                raise SystemExit(f"Unknown voice backend {backend!r}. Use one of: {', '.join([*BACKENDS, 'recorded', 'silent'])}")
            write_wav(wav, np.asarray(audio, dtype=np.float32), sr)
            got = {"duration": len(audio) / sr, "times": times}
            if backend == "kokoro":
                got["warnings"] = [f"the voice reads {w!r} as a Roman numeral; add it to `pronounce` in video.yaml"
                                   for w in misreadings(spoken, cfg.get("lang", "en-us"))]
        meta.write_text(json.dumps(got))

    warnings += got.get("warnings", [])
    dur, times = got["duration"], got["times"]
    ws, sw = text.split(), spoken.split()
    exact = bool(times) and len(times) == len(sw)
    if exact and len(ws) == len(sw):
        tw = [[w, round(s, 3), round(e, 3)] for w, (s, e) in zip(ws, times)]
    elif exact:  # a respelling changed the number of words: map by position
        tw = []
        for i, w in enumerate(ws):
            j = min(len(times) - 1, round(i * len(times) / len(ws)))
            tw.append([w, round(times[j][0], 3), round(times[j][1], 3)])
    else:
        tw = spread_words(text, dur)
    marks = {m: (tw[i][1] if i < len(tw) else dur) for m, i in mark_words.items()}
    return Line(caption or text, dur, marks, tw, str(wav) if backend != "silent" else None, exact, warnings)


def as_dict(line: Line) -> dict:
    return asdict(line)

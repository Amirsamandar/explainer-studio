"""Reads video.yaml, the one file that describes a video."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

QUALITIES = {"draft": (854, 480, 15), "low": (1280, 720, 30), "high": (1920, 1080, 30), "high60": (1920, 1080, 60),
             "4k": (3840, 2160, 30)}


@dataclass
class SceneSpec:
    index: int
    file: str
    scene: str
    chapter: str | None = None

    @property
    def id(self) -> str:
        return f"{self.index:02d}_{self.scene}"


@dataclass
class Project:
    root: Path
    title: str = "Untitled"
    author: str = ""
    voice: dict = field(default_factory=dict)
    pronounce: dict = field(default_factory=dict)
    music: dict | None = None
    scenes: list[SceneSpec] = field(default_factory=list)

    @property
    def build(self) -> Path:
        return self.root / "build"

    def pick(self, names: list[str] | None) -> list[SceneSpec]:
        """Scenes named by class, by number, or by range such as 3-5. All scenes when names is empty."""
        if not names:
            return self.scenes
        out = []
        for n in names:
            if "-" in n and n.replace("-", "").isdigit():
                lo, hi = map(int, n.split("-"))
                hits = [s for s in self.scenes if lo <= s.index <= hi]
            else:
                hits = [s for s in self.scenes if s.scene == n or (n.isdigit() and s.index == int(n))]
            if not hits:
                raise SystemExit(f"No scene {n!r}. Known: " + ", ".join(f"{s.index}:{s.scene}" for s in self.scenes))
            out += [h for h in hits if h not in out]
        return out


def load(root: str | Path) -> Project:
    root = Path(root).resolve()
    f = root / "video.yaml"
    if not f.exists():
        raise SystemExit(f"No video.yaml in {root}. Run this inside a video folder, or start one with `explainer new NAME`.")
    try:
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise SystemExit(f"video.yaml cannot be read (put titles containing : ? or , in quotes):\n{e}") from None
    known = {"title", "author", "voice", "pronounce", "music", "scenes"}
    if set(raw) - known:
        raise SystemExit(f"video.yaml: unknown keys {sorted(set(raw) - known)}; allowed: {sorted(known)}")
    scenes = [SceneSpec(i, s["file"], s["scene"], s.get("chapter")) for i, s in enumerate(raw.get("scenes") or [], 1)]
    return Project(root, raw.get("title", "Untitled"), raw.get("author") or "", raw.get("voice") or {},
                   raw.get("pronounce") or {}, raw.get("music"), scenes)


@lru_cache(maxsize=8)
def _find(start: str) -> Project | None:
    for d in [Path(start), *Path(start).parents]:
        if (d / "video.yaml").exists():
            return load(d)
    return None


def current() -> Project:
    """The project around the working directory, so plain `manim file.py Scene` works too."""
    p = _find(os.environ.get("EXPLAINER_PROJECT") or os.getcwd())
    return p or Project(Path(os.getcwd()))

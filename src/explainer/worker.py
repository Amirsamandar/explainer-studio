"""Runs one scene in its own process. Called by build.py; not meant for direct use."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import warnings
from pathlib import Path


def main() -> None:
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["check", "render"], required=True)
    ap.add_argument("--size", required=True, help="WxH@fps")
    ap.add_argument("--tex", required=True)
    a = ap.parse_args()
    root, out = Path(a.project), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    os.environ.update(EXPLAINER_PROJECT=str(root), EXPLAINER_OUT=str(out), EXPLAINER_MODE=a.mode)
    os.chdir(root)

    from manim import config, tempconfig
    dims, fps = a.size.split("@")
    w, h = map(int, dims.split("x"))
    settings = dict(pixel_width=w, pixel_height=h, frame_rate=int(fps), media_dir=str(out / "media"), tex_dir=a.tex,
                    text_dir=str(Path(a.tex).parent / "text" / a.scene), disable_caching=True, verbosity="WARNING", progress_bar="none",
                    output_file=a.scene, background_color="#000000", dry_run=a.mode == "check")
    with tempconfig(settings):
        path = (root / a.file).resolve()
        sys.path[:0] = [str(path.parent), str(root)]
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[path.stem] = mod
        spec.loader.exec_module(mod)
        cls = getattr(mod, a.scene, None)
        if cls is None:
            raise SystemExit(f"{a.file} has no class named {a.scene}")
        scene = cls(skip_animations=a.mode == "check")
        scene.render()
        if a.mode == "render":
            movie = Path(scene.renderer.file_writer.movie_file_path)
            meta = json.loads((out / "scene.json").read_text())
            meta["movie"] = str(movie)
            (out / "scene.json").write_text(json.dumps(meta, indent=1))
    _ = config


if __name__ == "__main__":
    main()

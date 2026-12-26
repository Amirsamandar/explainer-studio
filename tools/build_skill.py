"""Pack the skill with the engine inside, so it works without this repo: dist/explainer-video.skill"""
import shutil
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src, stage = root / ".claude" / "skills" / "explainer-video", root / "dist" / "explainer-video"
shutil.rmtree(stage, ignore_errors=True)
skip = shutil.ignore_patterns("__pycache__", "build", "*.pyc")
shutil.copytree(src, stage, ignore=skip)
engine = stage / "assets" / "engine"
shutil.copytree(root / "src", engine / "src", ignore=skip)
shutil.copytree(root / "examples", engine / "examples", ignore=skip)
for f in ("pyproject.toml", "README.md", "LICENSE", "CREDITS.md"):
    shutil.copy(root / f, engine / f)
out = root / "dist" / "explainer-video.skill"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(stage.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(stage.parent))
print(out, f"{out.stat().st_size / 1024:.0f} KB")

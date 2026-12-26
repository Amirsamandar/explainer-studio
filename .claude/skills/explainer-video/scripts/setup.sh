#!/usr/bin/env bash
# Installs Explainer Studio and what it needs. Safe to run again.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# 1. The engine: the repo this skill sits in, or the copy bundled with a packaged skill.
if [ -f "$here/../../../pyproject.toml" ]; then engine="$(cd "$here/../../.." && pwd)"
elif [ -f "$here/assets/engine/pyproject.toml" ]; then engine="$here/assets/engine"
else echo "Cannot find the engine next to this skill" >&2; exit 1; fi

# 2. System packages.
need=""
for t in ffmpeg latex dvisvgm pkg-config; do command -v "$t" >/dev/null || need="$need $t"; done
if [ -n "$need" ] || ! pkg-config --exists pangocairo 2>/dev/null || ! kpsewhich standalone.cls >/dev/null 2>&1; then
  pk="ffmpeg texlive-latex-extra texlive-fonts-recommended cm-super dvisvgm libpango1.0-dev pkg-config"
  if command -v apt-get >/dev/null; then
    if [ "$(id -u)" = 0 ]; then s=""; elif sudo -n true 2>/dev/null; then s="sudo"; else
      echo "Missing system packages. Run this, then run setup again:"; echo "  sudo apt-get install -y $pk"; exit 1; fi
    $s apt-get update -qq || true
    $s env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $pk >/dev/null
  elif command -v brew >/dev/null; then
    brew install ffmpeg pango pkg-config
    command -v latex >/dev/null || { echo "Install LaTeX: brew install --cask mactex-no-gui"; exit 1; }
  else echo "Install these with your package manager: $pk"; exit 1; fi
fi

# 3. Python environment.
venv="${EXPLAINER_VENV:-$HOME/.venvs/explainer}"
work="$engine"
if [ ! -w "$engine" ]; then work="$(mktemp -d)/engine"; cp -r "$engine" "$work"; fi
edit=""; [ -d "$engine/.git" ] && edit="-e"
if command -v uv >/dev/null; then
  [ -x "$venv/bin/python" ] || uv venv -q --python ">=3.10,<3.14" "$venv"
  uv pip install -q --python "$venv/bin/python" $edit "$work[voice,dev]"
else
  [ -x "$venv/bin/python" ] || python3 -m venv "$venv"
  "$venv/bin/pip" install -q $edit "$work[voice,dev]"
fi

"$venv/bin/explainer" doctor --download
echo
echo "Ready. In each new shell:  source $venv/bin/activate"

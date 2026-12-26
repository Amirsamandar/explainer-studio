"""Look and feel shared by every scene.

The conventions come from the Deepia videos this engine is adapted from: black
background, white Computer Modern maths, and very few colours, each of which *means*
something for the whole video.
"""
from __future__ import annotations

from manim import BLUE, GREEN, GREY_B, GREY_D, RED, WHITE, YELLOW, ManimColor, TexTemplate, config

# Font sizes. At 1080p, 24 is the smallest size that survives YouTube compression on a phone.
TITLE, HEADING, EQ, BODY, LABEL, TINY = 52, 44, 42, 34, 30, 24

# Semantic colours. Pick meanings once per video and keep them.
A = BLUE      # the main object / the model / what we control
B = RED       # its counterpart / the data / the opposing term
KEY = YELLOW  # attention: "look here" (use sparingly, one at a time)
GOOD = GREEN  # results, minima, memories, success
MUTED = GREY_B
FAINT = GREY_D
INK = WHITE

config.background_color = "#000000"

TEX = TexTemplate()
TEX.add_to_preamble(r"\usepackage{xcolor}" "\n" r"\usepackage{amsmath,amssymb,bm}")

# symbol -> colour, applied to every eq() in the video. Fill it in scenes/common.py.
SYMBOL_COLORS: dict[str, ManimColor] = {}


def set_symbol_colors(mapping: dict) -> None:
    """Give symbols a fixed colour for the whole video, e.g. {r"\\theta": BLUE}."""
    SYMBOL_COLORS.clear()
    SYMBOL_COLORS.update({k: ManimColor(v) for k, v in mapping.items()})

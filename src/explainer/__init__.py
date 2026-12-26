"""Explainer Studio: long, narrated science videos from code.

`from explainer import *` gives a scene file everything it needs, Manim included.
"""
from manim import *  # noqa: F401,F403
from numpy import linspace  # noqa: F401
import numpy as np  # noqa: F401

from . import sim, style  # noqa: F401
from .charts import *  # noqa: F401,F403
from .diagrams import *  # noqa: F401,F403
from .effects import TracingTail, flash_along, flash_around, flash_under, glow_dot  # noqa: F401
from .equations import Derivation, Eq, Morph, boxed, eq, paragraph, underlined, words  # noqa: F401
from .scene import Explainer3DScene, ExplainerScene  # noqa: F401
from .style import A, B, FAINT, GOOD, INK, KEY, MUTED, set_symbol_colors  # noqa: F401

__version__ = "0.1.0"

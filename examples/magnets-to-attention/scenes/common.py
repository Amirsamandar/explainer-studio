"""Shared by every scene of this video: symbol colours, the four pictures, the experiments."""
from explainer import *

W_COLOR, S_COLOR, M_COLOR = B, A, GOOD     # couplings red, current state blue, memories green
set_symbol_colors({"w_{ij}": W_COLOR, r"\xi": M_COLOR, r"\beta": KEY, "T": KEY})
SIDE = 32
N = SIDE * SIDE


def pictures() -> dict:
    """Four 32x32 pictures of +-1 with roughly as much ink as background, so they barely overlap."""
    y, x = np.mgrid[1:-1:SIDE * 1j, -1:1:SIDE * 1j]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    def solid(size, dy):
        return (1.35 / size * x)**2 + (1.25 / size * (y + dy) - 0.75 * np.abs(1.35 / size * x) ** 0.7)**2 < 0.95
    heart = solid(1.05, 0.1) & ~solid(0.7, 0.03) | solid(0.4, -0.03)  # rings overlap less with the other pictures
    galaxy = (np.cos(2 * a - 7 * r + 0.6) > -0.05) & (r < 0.97)
    pi = ((np.abs(y - 0.62) < 0.2) & (np.abs(x) < 0.92)) | ((np.abs(x + 0.42) < 0.2) & (y < 0.7) & (y > -0.9)) | (
        (np.abs(x - 0.42) < 0.2) & (y < 0.7) & (y > -0.9))
    yin = np.where(r < 0.97, ((x > 0) | (np.hypot(x, y - 0.48) < 0.48)) & ~(np.hypot(x, y + 0.48) < 0.48), False)
    yin = (yin | (np.hypot(x, y + 0.48) < 0.16)) & ~(np.hypot(x, y - 0.48) < 0.16)
    yin = yin | (np.abs(r - 0.93) < 0.06)
    return {k: np.where(v, 1, -1).ravel() for k, v in dict(heart=heart, galaxy=galaxy, pi=pi, yin=yin).items()}


def damage(s, fraction: float, seed: int):
    rng = np.random.default_rng(seed)
    out = np.array(s).copy()
    k = rng.choice(len(out), int(fraction * len(out)), replace=False)
    out[k] *= -1
    return out


def grid(s):
    return np.asarray(s).reshape(SIDE, SIDE)


def picture_field(s, height: float = 2.0, cmap: str = "spins") -> Field:
    return Field(grid(s), height=height, cmap=cmap, vmin=-1, vmax=1)


@sim.cached
def heating(size: int = 128, steps: int = 300, seed: int = 11):
    """Warm a magnet from T = 1 to 3.5, lingering near the transition where it relaxes slowly.

    Heating at a constant rate would overshoot: order would seem to survive up to T = 2.5.
    """
    T = np.linspace(1.0, 3.5, steps)
    state, frames, mag = np.ones((size, size), int), [], []
    for k, t in enumerate(T):
        sweeps = 12 + int(900 * np.exp(-((t - 2.31) / 0.09)**2))
        f, m, _ = sim.ising(size, np.full(sweeps, t), seed=seed + k, start=state)
        state = f[-1].astype(int)
        frames.append(f[-1])
        mag.append(np.abs(m[-max(sweeps // 3, 6):]).mean())
    return T, np.array(frames, np.int8), np.array(mag)


@sim.cached
def capacity_curve(n: int = 1000, trials: int = 4, seed: int = 0):
    """Start at a stored random pattern, run to rest, measure the overlap that is left."""
    loads = np.concatenate([np.arange(0.02, 0.10, 0.02), np.arange(0.10, 0.18, 0.005), np.arange(0.18, 0.31, 0.02)])
    rng = np.random.default_rng(seed)
    out = []
    for al in loads:
        m = []
        for _ in range(trials):
            X = rng.choice([-1, 1], (int(round(al * n)), n))
            W = sim.hebb(X)
            s = X[0].astype(float)
            h = W @ s
            for _ in range(30):
                moved = 0
                for i in rng.permutation(n):
                    new = 1.0 if h[i] >= 0 else -1.0
                    if new != s[i]:
                        h += W[:, i] * (new - s[i])
                        s[i] = new
                        moved += 1
                if not moved:
                    break
            m.append(np.mean(s * X[0]))
        out.append(np.mean(m))
    return loads, np.array(out)

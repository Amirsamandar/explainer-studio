"""Small, tested simulations to animate. Plain NumPy in, arrays out; drawing lives in charts.py.

Every function takes a seed, so a video renders the same way twice. Wrap slow ones in @cached.
"""
from __future__ import annotations

import functools
import hashlib
import inspect
import os

import numpy as np

from . import project


def cached(fn):
    """Keep a simulation's result in build/sim, keyed by its source code and arguments."""
    @functools.wraps(fn)
    def run(*args, **kw):
        ident = inspect.getsource(fn) + repr([a.tobytes() if isinstance(a, np.ndarray) else a for a in args]) + repr(
            sorted((k, v.tobytes() if isinstance(v, np.ndarray) else v) for k, v in kw.items()))
        f = project.current().build / "sim" / f"{fn.__name__}-{hashlib.sha256(ident.encode()).hexdigest()[:16]}.npz"
        if f.exists():
            z = np.load(f)
            out = [z[k] for k in z.files]
            return out[0] if len(out) == 1 else tuple(out)
        res = fn(*args, **kw)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f"{f.stem}.{os.getpid()}.tmp.npz")
        np.savez_compressed(tmp, *(res if isinstance(res, tuple) else (res,)))
        tmp.replace(f)
        return res
    return run


# --- differential equations ------------------------------------------------------------------------

def rk4(f, y0, t):
    """Integrate dy/dt = f(t, y) over the times `t`. Returns (len(t), *y0.shape)."""
    y = np.asarray(y0, float)
    out = [y]
    for a, b in zip(t[:-1], t[1:]):
        h = b - a
        k1 = f(a, y)
        k2 = f(a + h / 2, y + h / 2 * k1)
        k3 = f(a + h / 2, y + h / 2 * k2)
        k4 = f(b, y + h * k3)
        y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out.append(y)
    return np.array(out)


def euler_maruyama(drift, noise, x0, t, seed: int = 0):
    """Integrate dx = drift(x, t) dt + noise(t) dW for a batch of particles."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x0, float)
    out = [x]
    for a, b in zip(t[:-1], t[1:]):
        h = b - a
        x = x + drift(x, a) * h + noise(a) * np.sqrt(h) * rng.standard_normal(x.shape)
        out.append(x)
    return np.array(out)


def wave_2d(u0, steps: int, courant: float = 0.5, damping: float = 0.0, every: int = 1):
    """Leapfrog for u_tt = c^2 laplacian(u), zero at the edges, starting at rest. courant = c dt/dx < 0.707."""
    if courant >= 1 / np.sqrt(2):
        raise ValueError("Unstable: courant must be below 0.707 in two dimensions")

    def lap(u):
        L = np.zeros_like(u)
        L[1:-1, 1:-1] = u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4 * u[1:-1, 1:-1]
        return L
    u = np.array(u0, float)
    u[0], u[-1], u[:, 0], u[:, -1] = 0, 0, 0, 0
    prev, cur = u, u + 0.5 * courant**2 * lap(u)
    out = [u]
    for k in range(1, steps + 1):
        if k % every == 0:
            out.append(cur)
        prev, cur = cur, (2 - damping) * cur - (1 - damping) * prev + courant**2 * lap(cur)
    return np.array(out)


# --- statistical physics -----------------------------------------------------------------------------

ISING_TC = 2 / np.log(1 + np.sqrt(2))  # Onsager's exact critical temperature, J = k_B = 1


def ising(size: int, temperatures, seed: int = 0, start="random"):
    """2D Ising model, J = k_B = 1, periodic edges. One Metropolis sweep per entry of `temperatures`.

    Returns (lattices as int8, magnetisation per spin, energy per spin).
    """
    if size % 2:
        raise ValueError("size must be even for checkerboard updates")
    rng = np.random.default_rng(seed)
    if isinstance(start, str):
        s = np.ones((size, size), int) if start == "up" else rng.choice([-1, 1], (size, size))
    else:
        s = np.array(start, int)
    black = np.add.outer(np.arange(size), np.arange(size)) % 2 == 0
    def neighbours(a):
        return np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
    frames, mag, en = [s.astype(np.int8)], [s.mean()], [-(s * neighbours(s)).mean() / 2]
    for T in temperatures:
        for mask in (black, ~black):
            dE = 2 * s * neighbours(s)
            flip = mask & (rng.random(s.shape) < np.exp(-np.clip(dE, 0, None) / T))
            s = np.where(flip, -s, s)
        frames.append(s.astype(np.int8))
        mag.append(s.mean())
        en.append(-(s * neighbours(s)).mean() / 2)
    return np.array(frames), np.array(mag), np.array(en)


def onsager_magnetisation(T):
    """Exact spontaneous magnetisation of the infinite 2D lattice."""
    T = np.asarray(T, float)
    with np.errstate(over="ignore", invalid="ignore"):
        m = np.clip(1 - np.sinh(2 / np.maximum(T, 1e-9)) ** -4.0, 0, None) ** 0.125
    return np.where(T < ISING_TC, m, 0.0)


# --- associative memory --------------------------------------------------------------------------------

def hebb(patterns):
    """W = X^T X / N with zero diagonal, for patterns X of shape (P, N) with entries +-1."""
    X = np.asarray(patterns, float)
    W = X.T @ X / X.shape[1]
    np.fill_diagonal(W, 0)
    return W


def hopfield_energy(W, s):
    s = np.asarray(s, float)
    return -0.5 * np.einsum("...i,ij,...j->...", s, W, s)


def hopfield_recall(W, s0, sweeps: int = 3, every: int = 1, seed: int = 0):
    """Asynchronous updates in random order. Returns (states every `every` updates, their energies)."""
    rng = np.random.default_rng(seed)
    s = np.array(s0, float)
    out = [s.copy()]
    k = 0
    for _ in range(sweeps):
        for i in rng.permutation(len(s)):
            h = W[i] @ s
            if h:
                s[i] = np.sign(h)
            k += 1
            if k % every == 0:
                out.append(s.copy())
    out = np.array(out)
    return out.astype(np.int8), hopfield_energy(W, out)


def softmax(z, axis=-1):
    z = np.asarray(z, float)
    e = np.exp(z - z.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


def modern_hopfield_step(X, xi, beta: float):
    """One step of the continuous Hopfield update, X of shape (P, d): xi <- X^T softmax(beta X xi)."""
    return softmax(beta * (X @ xi)) @ X


# --- learning --------------------------------------------------------------------------------------------

def gradient_descent(grad, x0, lr: float, steps: int, momentum: float = 0.0):
    x, v = np.asarray(x0, float), 0.0
    out = [x]
    for _ in range(steps):
        v = momentum * v - lr * np.asarray(grad(x))
        x = x + v
        out.append(x)
    return np.array(out)

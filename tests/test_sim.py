"""The simulations against exact results: a video must not animate wrong physics."""
import numpy as np
import pytest

from explainer import sim


def test_rk4_converges_at_fourth_order_and_keeps_energy():
    err = []
    for n in (50, 100):
        t = np.linspace(0, 2 * np.pi, n + 1)
        y = sim.rk4(lambda s, q: np.array([q[1], -q[0]]), [1.0, 0.0], t)
        err.append(np.abs(y[-1] - [1, 0]).max())
    assert 14 < err[0] / err[1] < 18
    t = np.linspace(0, 20, 4001)
    y = sim.rk4(lambda s, q: np.array([q[1], -np.sin(q[0])]), [2.0, 0.0], t)
    E = y[:, 1]**2 / 2 - np.cos(y[:, 0])
    assert np.ptp(E) < 1e-8


def test_euler_maruyama_reaches_the_ornstein_uhlenbeck_variance():
    x = sim.euler_maruyama(lambda x, t: -x, lambda t: 0.8, np.full(20000, 3.0), np.linspace(0, 6, 1201), seed=1)
    assert x[-1].var() == pytest.approx(0.8**2 / 2, rel=0.04)
    i = 200  # t = 1
    assert x[i].mean() == pytest.approx(3 * np.exp(-1), abs=0.02)


def test_wave_standing_mode_has_the_right_period():
    n, c = 65, 0.5
    x = np.linspace(0, 1, n)
    u0 = np.outer(np.sin(np.pi * x), np.sin(np.pi * x))
    period = 2 / np.sqrt(2) * (n - 1) / c  # omega = c pi sqrt(2)
    u = sim.wave_2d(u0, int(round(period)), courant=c)
    assert np.abs(u[-1] - u0).max() < 0.01
    with pytest.raises(ValueError):
        sim.wave_2d(u0, 1, courant=0.8)


@pytest.mark.parametrize("T", [1.8, 2.1])
def test_ising_matches_onsager_below_tc(T):
    _, m, _ = sim.ising(64, np.full(3000, T), seed=3, start="up")
    assert np.abs(m[500:]).mean() == pytest.approx(float(sim.onsager_magnetisation(T)), abs=0.015)


def test_ising_energy_matches_onsager():
    from scipy.special import ellipk
    T = 3.0
    b = 1 / T
    k = 2 * np.sinh(2 * b) / np.cosh(2 * b)**2
    exact = -1 / np.tanh(2 * b) * (1 + 2 / np.pi * (2 * np.tanh(2 * b)**2 - 1) * ellipk(k**2))
    _, _, e = sim.ising(64, np.full(3000, T), seed=4)
    assert e[500:].mean() == pytest.approx(exact, abs=0.01)


def test_hopfield_energy_never_rises_and_flips_cost_two_h():
    rng = np.random.default_rng(0)
    X = rng.choice([-1, 1], (12, 200))
    W = sim.hebb(X)
    st, en = sim.hopfield_recall(W, rng.choice([-1, 1], 200), sweeps=3)
    assert (np.diff(en) <= 1e-9).all()
    for a, b, dE in zip(st[:-1], st[1:], np.diff(en)):
        i = np.flatnonzero(a != b)
        if len(i):
            assert dE == pytest.approx(-2 * abs(W[i[0]] @ a), abs=1e-9)


def test_modern_step_is_the_gradient_fixed_point():
    rng = np.random.default_rng(1)
    X, q, beta, h = rng.normal(size=(7, 5)), rng.normal(size=5), 1.7, 1e-5
    def E(v):
        return 0.5 * v @ v - np.log(np.exp(beta * X @ v).sum()) / beta
    grad = np.array([(E(q + h * e) - E(q - h * e)) / (2 * h) for e in np.eye(5)])
    assert q - grad == pytest.approx(sim.modern_hopfield_step(X, q, beta), abs=1e-7)


def test_cache_returns_the_same_arrays(tmp_path, monkeypatch):
    from explainer import project
    (tmp_path / "video.yaml").write_text("scenes: []\n")
    monkeypatch.setenv("EXPLAINER_PROJECT", str(tmp_path))
    project._find.cache_clear()
    f = sim.cached(sim.ising)
    a, b = f(16, np.full(5, 2.0), seed=1), f(16, np.full(5, 2.0), seed=1)
    assert all(np.array_equal(x, y) for x, y in zip(a, b)) and len(list((tmp_path / "build" / "sim").glob("*.npz"))) == 1
    assert not np.array_equal(f(16, np.full(5, 2.0), seed=2)[0], a[0])

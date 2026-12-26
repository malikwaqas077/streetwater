"""The solver against cases with known answers. uv run pytest ../research"""
import numpy as np
from solver import flood


def test_no_water_is_made_or_lost():
    rng = np.random.default_rng(1)
    z = np.cumsum(np.cumsum(rng.normal(0, 0.02, (90, 130)), 0), 1).astype(np.float32)
    b = flood(z, 4, [60, 30, 0, 0], 900, 3600, drain=12, runoff=0.7)["balance"]
    assert abs(b["rain"] - b["drained"] - b["left"] - b["there"]) < 0.004 * b["rain"]


def test_a_lake_stays_level():
    """Rain in a closed bowl with an uneven floor ends up as flat water."""
    y, x = np.mgrid[0:60, 0:60]
    z = np.where((x < 2) | (y < 2) | (x > 57) | (y > 57), 10, 0.3 * np.sin(x / 5) * np.cos(y / 7)).astype(np.float32)
    r = flood(z, 2, [1200], 1800, 4 * 3600, rough=0.03)     # 600 mm, enough to join the pools
    h = r["snaps"][-1]
    level = (z + h)[h > 0.02]
    assert np.ptp(level) < 0.005


def test_steady_rain_on_a_plane_leaves_at_the_rate_it_falls():
    """Kinematic wave: at distance x down a plane with slope s the depth is (n i x / sqrt(s))^(3/5)."""
    nx, dx, s, n, i = 100, 2.0, 0.02, 0.05, 100 / 3.6e6
    z = np.broadcast_to((nx - np.arange(nx)) * dx * s, (5, nx)).astype(np.float32).copy()
    z[0] = z[-1] = 99
    h = flood(z, dx, [100], 7200, 7200, rough=n)["snaps"][-1][2]
    x = (np.arange(nx) + 0.5) * dx
    want = (n * i * x / np.sqrt(s)) ** 0.6
    # the two walls also shed their rain on to the strip of three rows, so the flow is 5/3 as large
    want *= (5 / 3) ** 0.6
    assert np.abs(h[20:80] / want[20:80] - 1).max() < 0.06


def test_a_hollow_spills_only_when_it_is_full():
    z = np.zeros((5, 200), np.float32)
    z[0] = z[-1] = 50
    z[:, 0] = 50
    z[1:-1, 1:50] = -0.5
    z[:, 100:] = -2                                                                 # dry side falls away
    part = np.zeros_like(z)
    part[1:-1, 1:50] = 1                                                            # it rains on the hollow only
    r = flood(z, 1, [1000], 3600, 3600, field=part, rough=0.03)
    # 1000 mm/h: the hollow is half a metre deep, so it is full after half an hour
    assert r["snaps"][-1][2, 60] > 0.02
    assert np.isclose(r["snaps"][1][2, 25], 1000 / 3600 * 1200 / 1000, atol=0.01) and r["snaps"][1][2, 60] == 0

"""Python's door to flood.c."""
import ctypes as C
import pathlib
import subprocess

import numpy as np

HERE = pathlib.Path(__file__).parent
SO = HERE / "build/flood.so"
if not SO.exists() or SO.stat().st_mtime < (HERE / "flood.c").stat().st_mtime:
    SO.parent.mkdir(exist_ok=True)
    subprocess.run(["cc", "-O3", "-march=native", "-ffast-math", "-fopenmp-simd", "-shared", "-fPIC", str(HERE / "flood.c"), "-o", str(SO), "-lm"], check=True)
LIB = C.CDLL(str(SO))
F, P = C.c_float, C.c_void_p
LIB.flood.argtypes = [C.c_int, C.c_int, F, P, P, P, P, P, P, C.c_int, F, F, F, P, P, P, C.c_int, P, F, P]


def flood(z, dx, rain, rain_dt, t_end, rough=0.05, runoff=1.0, drain=0.0, sink=None, field=1.0, levels=(0.1, 0.3, 0.6), snap_dt=600.0, snaps=True):
    """z: ground heights, row by row. rain: mm/h. Gives a dict of high, when, snaps, balance, steps."""
    ny, nx = z.shape
    full = lambda v: np.ascontiguousarray(np.broadcast_to(np.asarray(v, np.float32), z.shape))  # noqa: E731
    z, rough, runoff, field = full(z), full(rough), full(runoff), full(field)
    sink = np.zeros(z.shape, np.uint8) if sink is None else np.ascontiguousarray(sink, np.uint8)
    rain, levels = np.asarray(rain, np.float32), np.asarray(levels, np.float32)
    high, when = np.empty(z.shape, np.float32), np.empty((len(levels), ny, nx), np.float32)
    many = int(t_end / snap_dt + 0.5)
    shots, balance = np.zeros((many, ny, nx), np.float32) if snaps else None, np.zeros(4)
    p = lambda a: None if a is None else a.ctypes.data_as(P)  # noqa: E731
    steps = LIB.flood(nx, ny, dx, p(z), p(rough), p(runoff), p(sink), p(field), p(rain), len(rain), rain_dt, drain, t_end, p(high), p(when), p(levels), len(levels), p(shots), snap_dt, p(balance))
    if steps < 0:
        raise MemoryError
    return dict(high=high, when=when, snaps=shots, balance=dict(zip(("rain", "drained", "left", "there"), balance)), steps=steps)

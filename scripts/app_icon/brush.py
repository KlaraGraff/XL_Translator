"""Hand-drawn brush strokes as filled SVG polygons (1024 canvas).

Used only by ``reflection_mark.py`` to redraw the app icon artwork; needs numpy.
"""

import itertools
import math
import random

import numpy as np


def catmull(pts, n=24):
    pts = [np.array(p, float) for p in pts]
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(
                0.5
                * (
                    (2 * p1)
                    + (-p0 + p2) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
                )
            )
    out.append(pts[-1])
    return np.array(out)


def resample(c, step=5.0):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    L = d[-1]
    s = np.linspace(0, L, max(int(L / step), 8))
    return np.c_[np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1])], L


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def stroke(
    pts,
    w=40,
    tin=0.12,
    tout=0.35,
    end_min=0.18,
    start_min=0.55,
    wobble=1.1,
    press=0.07,
    seed=1,
    corner=False,
):
    """Return SVG path d for a calligraphic stroke along catmull-rom through pts."""
    rng = random.Random(seed)
    c = catmull(pts) if not corner else np.array(_polyline(pts), float)
    c, L = resample(c)
    n = len(c)
    t = np.linspace(0, 1, n)
    # low-frequency hand wobble on centerline
    ph1, ph2 = rng.random() * 6.28, rng.random() * 6.28
    tang = np.gradient(c, axis=0)
    tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    nor = np.c_[-tang[:, 1], tang[:, 0]]
    wob = wobble * (np.sin(t * L / 90 + ph1) + 0.5 * np.sin(t * L / 37 + ph2))
    c = c + nor * wob[:, None]
    # width profile
    prof = start_min + (1 - start_min) * smoothstep(t / max(tin, 1e-3))
    prof *= end_min + (1 - end_min) * smoothstep((1 - t) / max(tout, 1e-3))
    prof *= 1 + press * np.sin(t * math.pi * (1.3 + rng.random()) + ph2)
    hw = w / 2 * prof
    left = c + nor * hw[:, None]
    right = c - nor * hw[:, None]
    # round start cap
    a0 = math.atan2(nor[0, 1], nor[0, 0])
    cap = [
        c[0]
        + hw[0]
        * np.array([math.cos(a0 + math.pi * k / 10), math.sin(a0 + math.pi * k / 10)])
        for k in range(11)
    ]
    ae = math.atan2(-nor[-1, 1], -nor[-1, 0])
    capE = [
        c[-1]
        + hw[-1]
        * np.array([math.cos(ae + math.pi * k / 10), math.sin(ae + math.pi * k / 10)])
        for k in range(11)
    ]
    poly = list(left) + capE + list(right[::-1]) + cap
    return "M" + " L".join(f"{p[0]:.0f},{p[1]:.0f}" for p in poly) + "Z"


def _polyline(pts):
    out = []
    for a, b in itertools.pairwise(pts):
        for k in range(12):
            out.append((a[0] + (b[0] - a[0]) * k / 12, a[1] + (b[1] - a[1]) * k / 12))
    out.append(pts[-1])
    return out


def dot(x, y, r, seed=3):
    rng = random.Random(seed)
    pts = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        rr = r * (1 + 0.06 * math.sin(3 * a + rng.random()))
        pts.append((x + rr * math.cos(a), y + rr * 1.04 * math.sin(a)))
    return "M" + " L".join(f"{p[0]:.0f},{p[1]:.0f}" for p in pts) + "Z"

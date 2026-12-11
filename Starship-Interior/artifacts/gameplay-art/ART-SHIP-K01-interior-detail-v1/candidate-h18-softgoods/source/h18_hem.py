"""Prints how sharply the duvet hem turns, cell to cell, as solved and as built (plain python, reads sim/*.npz).

python -B h18_hem.py <package dir>
"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np

package = Path(sys.argv[1])


def ring(grid):
    nj, ni = grid.shape[:2]
    return np.array([grid[0, i] for i in range(ni)] + [grid[j, ni - 1] for j in range(1, nj)] +
                    [grid[nj - 1, i] for i in range(ni - 2, -1, -1)] + [grid[j, 0] for j in range(nj - 2, 0, -1)])


def report(label, grid, step=1.29):
    """Turning per `step` cm of hem, so that grids of different density compare."""
    hem = ring(grid)
    hem = np.concatenate([hem, hem[:1]])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(hem, axis=0), axis=1))])
    at = np.arange(0, along[-1], step)
    pts = np.stack([np.interp(at, along, hem[:, k]) for k in range(3)], 1)
    edge = np.diff(pts, axis=0)
    unit = edge / np.linalg.norm(edge, axis=1, keepdims=True)
    turn = np.degrees(np.arccos(np.clip((unit[:-1] * unit[1:]).sum(1), -1, 1)))
    free = pts[1:-1, 2] < 79.0                       # hanging part of the hem only
    worst = np.argsort(turn * free)[-4:][::-1]
    print(label, "hem", round(float(along[-1]), 1), "cm; hanging part: turn per", step, "cm  median",
          round(float(np.median(turn[free])), 1), "p95", round(float(np.percentile(turn[free], 95)), 1), "max", round(float(turn[free].max()), 1),
          "| worst at", [(np.round(pts[k + 1], 1).tolist(), round(float(turn[k]), 1)) for k in worst])
    return dict(median=round(float(np.median(turn[free])), 2), p95=round(float(np.percentile(turn[free], 95)), 2), max=round(float(turn[free].max()), 2))


report("solved", np.load(package / "sim/duvet.npz")["verts"].astype(float))
report("built ", np.load(package / "sim/duvet-built.npz")["base"].astype(float))

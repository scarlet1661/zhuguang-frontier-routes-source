"""Exact mesh distance with AABB lower-bound pruning for the MAIN577 checks.

Uses the caller's existing exact triangle predicate. AABB distance is a lower
bound, never a replacement result. No author files or running jobs are changed.
"""
import numpy as np


def mesh_dist(ta, tb, tri_dist, statistics=None):
    assert len(ta) and len(tb)
    la, ha = ta.min(axis=1), ta.max(axis=1)
    lb, hb = tb.min(axis=1), tb.max(axis=1)
    global_gap = np.maximum(0., np.maximum(lb.min(axis=0) - ha, la - hb.max(axis=0)))
    order = np.argsort(np.linalg.norm(global_gap, axis=1), kind='stable')
    best = None
    pairs = 0
    for i in order:
        if best is not None and np.linalg.norm(global_gap[i]) > best[0] + 1e-7:
            break  # All remaining global lower bounds are no smaller.
        lower = np.linalg.norm(np.maximum(0., np.maximum(lb - ha[i], la[i] - hb)), axis=1)
        select = np.arange(len(tb)) if best is None else np.flatnonzero(lower <= best[0] + 1e-7)
        if not len(select):
            continue
        distance, pa, pb = tri_dist(ta[i], tb[select])
        pairs += len(select)
        j = int(np.argmin(distance))
        if best is None or distance[j] < best[0]:
            best = (float(distance[j]), int(i), int(select[j]), pa[j], pb[j])
        if best[0] == 0.:
            break
    if statistics is not None:
        statistics.update(totalPairs=int(len(ta) * len(tb)), exactPairs=pairs,
                          prunedPairs=int(len(ta) * len(tb) - pairs))
    return best

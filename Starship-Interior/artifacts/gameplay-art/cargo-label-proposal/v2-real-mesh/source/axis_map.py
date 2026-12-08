# Cargo-label PROPOSAL v2 (Claude): find the transform from the imported FBX frame (Blender metres) to the case-local Unreal cm used
# by runtime-cargo-bindings.json, by testing every axis permutation / sign, with and without the model origin, against all 96 parts.
# Usage: python axis_map.py <cases-dump.json>
import json, sys, itertools
import numpy as np
D = json.load(open(sys.argv[1], encoding="utf-8"))["parts"]
best = []
for perm in itertools.permutations(range(3)):
    for sg in itertools.product((1, -1), repeat=3):
        for use_origin in (False, True):
            err = 0.0
            for p in D.values():
                V = np.array(p["verts"]) * 100.0; U = np.stack([sg[i] * V[:, perm[i]] for i in range(3)], 1)
                if use_origin: U = U + np.array(p["origin"])
                err = max(err, float(np.abs(U.min(0) - np.array(p["bindingsMin"])).max()), float(np.abs(U.max(0) - np.array(p["bindingsMax"])).max()))
            best.append((err, perm, sg, use_origin))
best.sort(key=lambda r: r[0])
for r in best[:4]: print("maxBoundsError_cm %.4f  UE[i] = sign[i] * B[perm[i]] * 100  perm %s sign %s  addOrigin %s" % r)

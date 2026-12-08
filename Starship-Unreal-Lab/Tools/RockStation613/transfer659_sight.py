"""Visibility of the direct mine transfer centreline in the two approved player views."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np

lab = Path(__file__).resolve().parents[2]
evidence = lab / "Automation/Evidence"


def read(path):
    return json.loads(path.read_bytes())


def mine_rows(task):
    packed = read(evidence / task / "normal/packaged-world/review.json")["actual"]
    path = Path(packed["path"])
    assert sha256(path.read_bytes()).hexdigest() == packed["sha256"]
    return {r["id"]: r for r in read(path)["pieces"] if r["site"] == "belt_mine"}


def site():
    prior, current = mine_rows("Mouth624"), mine_rows("Canopy657")
    assert {k: v for k, v in current.items() if k != "belt_mine/bridge637"} == prior
    bridge = current["belt_mine/bridge637"]
    assert bridge["asset"] == "/Game/World428/BinBridge637/SM_OreBinAccessBridgeEnds"
    bridge_lo, bridge_hi = np.array(bridge["boundsUeCm"])/100
    spec = read(evidence / "Transfer622/clear/blockout.json")
    with np.load(spec["siteFile"]) as stored:
        scene = dict(stored)
    scene["foundation574/rock00"] = np.load(evidence / "Rim621/candidate-rim.npy")
    scene["northWall"] = np.array(spec["vertices"])[spec["faces"]]
    scene["berth"][:, :, 2] = -1.655
    return scene, bridge_lo, bridge_hi


def main():
    scene, bridge_lo, bridge_hi = site()
    owner = np.repeat(list(scene), [len(t) for t in scene.values()])
    a, b, c = np.moveaxis(np.concatenate(list(scene.values())).astype(float), 1, 0)
    ab, ac = b - a, c - a

    def intersections(start, end):
        direction = end - start
        # The only new site piece is far south. Prove it cannot affect each query.
        moving = direction != 0
        times = (np.array([bridge_lo,bridge_hi])[:,moving] - start[moving])/direction[moving]
        parallel_miss = np.any((~moving) & ((start < bridge_lo) | (start > bridge_hi)))
        assert parallel_miss or max(0,times.min(axis=0).max()) > min(1,times.max(axis=0).min())
        p = np.cross(direction, ac)
        det = (ab*p).sum(1)
        valid = abs(det) > 1e-8
        den = np.where(valid, det, 1)
        offset = start - a
        u = (offset*p).sum(1)/den
        q = np.cross(offset, ab)
        v = (q*direction).sum(1)/den
        fraction = (q*ac).sum(1)/den
        ids = np.where(valid & (u >= 0) & (v >= 0) & (u+v <= 1) & (fraction > 0) & (fraction < 1))[0]
        return [(str(owner[i]), float(fraction[i])) for i in ids[np.argsort(fraction[ids])]]

    study = read(evidence/"FeedPocket629/study.json")
    start, end = (np.array(study[key]) for key in ("skipLip", "crusherHopperTop"))
    block, f = intersections(start, end)[0]
    result = dict(firstObstacle=block, firstContactSiteM=(start+f*(end-start)).tolist(), views={})
    photos = evidence / "BerthContact641/terminal/shipping/720"
    for shot in read(photos/"phase-108.json")["presentationMetrics"]["samples"]:
        if shot["file"] not in ("berth-wide.png", "approach-near.png"):
            continue
        eye = np.array([float(s.split("=")[1]) for s in shot["siteCameraCm"].split()])/100
        hits = Counter()
        for t in np.linspace(0, 1, 101):
            ray = intersections(eye, start+t*(end-start))
            hits[ray[0][0] if ray else "clear"] += 1
        photo = photos/shot["file"]
        digest = sha256(photo.read_bytes()).hexdigest()
        assert digest == read(photos/"originals.json")[shot["file"]]
        result["views"][shot["file"]] = dict(sceneHits=hits, photo=str(photo), sha256=digest)
    result["scope"] = "101 equally spaced samples, straight segment only. Two-sided site triangles; HUD, player ship, conveyor width and lighting excluded. Clear is an upper bound."
    out = evidence / "Transfer659"
    out.mkdir(exist_ok=True)
    (out/"direct-line.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8")
    print(block, {view: r["sceneHits"] for view,r in result["views"].items()})


if __name__ == "__main__":
    main()

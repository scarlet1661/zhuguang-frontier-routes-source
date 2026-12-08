"""Measure the rendered far silhouettes in a HUD-free crop of the player viewport."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image

OUT=Path(__file__).resolve().parents[2]/"Automation/Evidence/MiningGame283-20261101"


def compare(height):
    state=json.loads((OUT/f"shipping-{height}.json").read_bytes())
    assert state["passed"]
    shots=Path(state["out"])
    metrics=json.loads((shots/"phase-37.json").read_bytes())["presentationMetrics"]
    w,h=state["resolution"]
    def pixels(filename):
        with Image.open(shots/filename) as im:
            assert im.size==(w,h)
            roi=im.convert("RGB").crop((int(.12*w),int(.44*h),int(.76*w),int(.56*h)))
            return np.asarray(roi,dtype=np.float32)@np.array([.2126,.7152,.0722])

    def edge_difference(a,b,threshold=16.):
        x,y=a>threshold,b>threshold
        common=x.any(axis=0)&y.any(axis=0)
        assert common.sum()>w*.10, "Insufficient visible terrain in the crop"
        top_x=x.argmax(axis=0);top_y=y.argmax(axis=0)
        bottom_x=x[::-1].argmax(axis=0);bottom_y=y[::-1].argmax(axis=0)
        shifts=np.maximum(np.abs(top_x-top_y),np.abs(bottom_x-bottom_y))[common]
        def edge(mask):
            pad=np.pad(mask,1)
            return mask & ~(pad[:-2,1:-1] & pad[2:,1:-1] & pad[1:-1,:-2] & pad[1:-1,2:])
        def nearest(source,target):
            points=np.argwhere(target)
            missing=np.argwhere(source & ~target)
            nonzero=[np.sqrt(np.square(points-p).sum(axis=1).min()) for p in missing]
            return np.r_[np.zeros(np.count_nonzero(source)-len(missing)),nonzero]
        edge_x,edge_y=edge(x),edge(y)
        distances=np.r_[nearest(edge_x,edge_y),nearest(edge_y,edge_x)]
        return dict(commonColumns=int(common.sum()),maxEdgePx=int(shifts.max()),
                    p99EdgePx=float(np.percentile(shifts,99)),coverageXorPixels=int((x!=y).sum()),
                    appearedOrLostColumns=int((x.any(axis=0)!=y.any(axis=0)).sum()),
                    maxContourDistancePx=float(distances.max()),p99ContourDistancePx=float(np.percentile(distances,99)))

    indexed={row["file"]:row for row in metrics["images"]}
    pairs=[]
    for left,right in ((9,11),(13,15)):
        a,b=[f"mine283-{i:02d}.png" for i in (left,right)]
        eye_error_cm=max(abs(x-y) for x,y in zip(indexed[a]["eye"],indexed[b]["eye"]))
        assert eye_error_cm<.01 and abs(indexed[a]["fov"]-indexed[b]["fov"])<.001
        # The 105 km pair visits LOD1 first and LOD2 on return.
        assert (indexed[a]["westLod"],indexed[b]["westLod"])==((0,1) if left==9 else (1,2))
        pairs.append(dict(frames=[a,b],byLumaThreshold={str(t):edge_difference(pixels(a),pixels(b),t) for t in (8,16,24)}))
    bursts=[]
    for step in (20,21):
        rows=[r for r in metrics["transitions"] if r["step"]==step]
        assert len(rows)==13 and [r["age"] for r in rows]==list(range(25,38))
        assert [r["historyFrames"] for r in rows]==list(range(rows[0]["historyFrames"],rows[0]["historyFrames"]+13))
        changed=[i for i in range(1,len(rows)) if rows[i]["westLod"]!=rows[i-1]["westLod"]]
        assert len(changed)==1
        samples=[pixels(r["file"]) for r in rows]
        deltas=[edge_difference(a,b) for a,b in zip(samples,samples[1:])]
        i=changed[0];bursts.append(dict(step=step,switchDistanceM=rows[i]["distanceM"],
            lodValues=[r["westLod"] for r in rows],atSwitch=deltas[i-1],allConsecutive=deltas,
            first=rows[0]["file"],last=rows[-1]["file"]))
    report=dict(height=height,roiNormalized=[.12,.44,.76,.56],pairs=pairs,bursts=bursts,
        source=str(shots),actualTemporalAA="TSR with view history",wholeFrameOrVertexBound=False)
    (OUT/f"pixels-{height}.json").write_text(json.dumps(report,indent=2),"utf8")
    print(height,[(b["switchDistanceM"],b["atSwitch"]) for b in bursts],flush=True)


if __name__=="__main__":compare(int(sys.argv[1]))

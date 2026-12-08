"""Measure the working hook, keeper and parking pad on the re-opened Unreal vertices."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from TL26Survey.cart_dock.scope import ART,OUT,WHEELS,read,write
sys.path.insert(0,str(HERE.parent))
from measure import native_function


def main():
    native=read(OUT/"after/native-geometry.json")
    cycle=read(OUT/"playback-inputs/cycle.json")
    author=np.load(ART/WHEELS/"pieces_roll.npz",allow_pickle=False)
    starts=np.r_[0,np.cumsum(author["n"])]
    def piece(model,label):
        # Author labels identify points only. All triangles and distances come from UE.
        part="SM_TL26_"+model
        polys=np.flatnonzero((author["part"].astype(str)==part)&(author["piece"].astype(str)==label))
        refs=np.unique(np.concatenate([author["pts"][starts[i]:starts[i+1]] for i in polys]),axis=0)
        pts=np.asarray(native[part]["points"])
        indices=np.asarray(native[part]["indices"]).reshape(-1,3)
        marked=np.zeros(len(pts),dtype=bool)
        for point in refs:
            near=np.linalg.norm(pts-point,axis=1)<.003
            assert near.any(),(model,label,point)
            marked|=near
        result=pts[indices[marked[indices].all(1)]]
        assert len(result)>0,label
        return np.ascontiguousarray(result,dtype=float)
    hook=piece("CartLatch","mh_b_latch")
    bar=piece("Interior_Crew","mh_b_park_keeper_bar")
    pad=piece("CartFloorLock","mr_a_lock_pad")
    distance=native_function()
    def move(tris,m):
        return np.ascontiguousarray(tris@m[:3,:3].T + m[:3,3])
    matrices=np.asarray(cycle["frames"])
    def poses(part):
        return matrices[:,cycle["parts"].index("SM_TL26_"+part)]
    gaps=[float(distance(move(hook,m),bar)[0]) for m in poses("CartLatch")]
    pad_z=[float(move(pad,m)[:,:,2].min()) for m in poses("CartFloorLock")]
    travel=poses("ServiceCart")[:,0,3]
    moving=np.flatnonzero(abs(np.diff(travel))>1e-6)+1
    assert max(abs(pad_z[i]-2.5) for i in moving)<.005
    assert np.max(abs(matrices[76:146]-matrices[76]))<1e-6
    result=dict(frames=len(gaps),minInCm=min(gaps[:77]),minOutCm=min(gaps[145:]),
                lockedCm=gaps[86],exitCm=gaps[-1],padParkedCm=pad_z[86],padReleasedCm=pad_z[173],
                inStrokeCm=float(travel[0]-travel[43]),outStrokeCm=float(travel[-1]-travel[43]),
                nativeTriangleCounts=[len(hook),len(bar),len(pad)],parkedFrames=70)
    assert min(gaps)>.29 and max(abs(result[k]-.30) for k in ("minInCm","minOutCm"))<.01,result
    assert abs(pad_z[86]-.20)<.005 and gaps[-1]>12.3 and abs(result["inStrokeCm"]-15)<.005,result
    write(OUT/"native-hook-and-keeper.json",result)
    print(result,flush=True)


if __name__=="__main__":main()

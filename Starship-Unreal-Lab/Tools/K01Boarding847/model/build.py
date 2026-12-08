"""Form the visible doorway face around its original seal. Dimensions in ship cm."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding843.model import build as prior
from skin import Skin

io=prior.io
BASE=TOOLS/"K01Boarding846/model"
# In 846 the paint outside the seal occupies the last five of fourteen strips.
TRANSVERSE=(np.array([.32,.47,.55,.68,.87,1.])-.32)/.68
ANGLE=np.deg2rad([0.,13.,24.,47.,66.,90.])


def original_rows(faces):
    def opposite(triangle,neighbour):
        return next(p[:3] for p in triangle if not any(
            np.allclose(p[:3],q[:3],atol=.0001,rtol=0) for q in neighbour))
    rows=[]
    for i in range(22):
        band=faces[i*28+18:i*28+28]
        # The loader restores outward winding, so the order of the last two
        # corners is not stable. The outer foot belongs to this station.
        rows.append([f[0,:3] for f in band[::2]]+[opposite(band[-2],band[-1])])
    last=[opposite(b,a) for a,b in zip(band[::2],band[1::2])]
    last.append(next(p[:3] for p in band[-1][1:] if not np.allclose(p[:3],last[-1])))
    rows.append(last)
    assert abs(rows[5][-1][2]-218)<.01 and abs(rows[17][-1][2]-218)<.01
    return np.asarray(rows)


def corner(ri,edge,rows):
    """True quadrant in the plane of the door, tangent at the jamb and lintel."""
    local=min(ri,22-ri)
    if not 5<=local<=10:
        return edge
    side=-1 if ri<11 else 1
    post,head=(5,10) if side<0 else (17,12)
    sx=abs(rows[post,-1,0])
    cx=86.
    top=rows[head,-1,2]
    height=top-rows[post,-1,2]
    angle=np.interp(local,np.arange(5,11),ANGLE)
    return np.array([side*(cx+(sx-cx)*np.cos(angle)),edge[1],
                     top-height*(1.-np.sin(angle))])


def curved_band(rows,body,slot,*,fit=None):
    u=np.unique(np.r_[np.linspace(0.,1.,17),TRANSVERSE])
    segments=[6 if 5<=min(i,21-i)<10 else 3 for i in range(3,19)]
    stations=np.r_[np.concatenate([i+np.arange(n)/n for i,n in zip(range(3,19),segments)]),19.]
    grid=[]
    for ri in stations:
        i=int(ri)
        row=rows[i]+(rows[i+1]-rows[i])*(ri-i)
        a=row[0]
        b=corner(ri,row[-1].copy(),rows)
        # Join the straight top of the quadrant to the lintel centre.
        if 10<ri<12:
            side=-1 if ri<11 else 1
            b[0]=side*86.*abs(ri-11)
        active=np.clip(min(ri-3,19-ri),0.,1.)
        below=body.outer(b[0],b[2],1)
        if below is not None and 310<below<385:
            b[1]+=(below-.65-b[1])*active
        # The previous lip and the sill share vertices below this band.
        pts=np.column_stack([np.interp(u,TRANSVERSE,row[:,j]) for j in range(3)])
        chord=a[None,:]+(b-a)[None,:]*u[:,None]
        # A broad convex cross section turns back into the shell at its edge.
        # The crest continues into the lintel while its baseline follows the roof.
        slope=np.clip((a[2]-216.)/54,0.,1.)
        chord[:,1]+=(12.+4.*slope)*np.sin(np.pi*u)
        pts+=(chord-pts)*active
        grid.append(pts)
    grid=np.asarray(grid)
    if fit is not None:
        fit(grid,u)
    ds=np.gradient(grid,stations,axis=0)
    du=np.gradient(grid,u,axis=1)
    normal=io.norm(np.cross(ds,du))
    normal*=np.where(normal[:,:,1:2]<0,-1.,1.)
    out=io.Surface()
    for i in range(len(grid)-1):
        for j in range(len(u)-1):
            ids=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            p=np.array([grid[ix] for ix in ids])
            n=np.array([normal[ix] for ix in ids])
            if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),n.mean(axis=0))<0:
                p,n=p[::-1],n[::-1]
            uv=p[:,[0,2]]/70.
            out.add(np.column_stack([p,n,uv,uv]),slot)
    assert np.allclose(grid[:,0],np.stack([np.interp(stations,np.arange(23),rows[:,0,k]) for k in range(3)],axis=1))
    return out


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    io.ASSET="/Game/K01Windshield831"
    io.ORIGINS[prior.FORWARD]=np.zeros(3)
    mesh,spec,uv,meta=prior.load_mesh(BASE,prior.FORWARD,np.zeros(3))
    original=TOOLS/"K01Boarding845/model"
    hull,_,_,_=prior.load_mesh(original,prior.BODY,io.ORIGINS[prior.BODY])
    skin=Skin(np.asarray(hull.faces)[:,:,:3],1)
    start=meta["doorStart"]
    old_count=meta["doorFrameAdded"]
    rows=original_rows(mesh.faces[start:start+22*28])
    slot=spec["slots"].index("K01_Ivory")
    omit={start+i*28+j for i in range(3,19) for j in range(18,28)}
    assert all(mesh.slots[i]==slot for i in omit)
    new=curved_band(rows,skin,slot)
    result=io.Surface()
    for i,(f,s) in enumerate(zip(mesh.faces,mesh.slots)):
        if i==start+old_count:
            result.faces.extend(new.faces)
            result.slots.extend(new.slots)
        if i not in omit:
            result.faces.append(f)
            result.slots.append(s)
    row=io.register(prior.FORWARD,result,spec["slotAssets"],uv,spec["sha256"],{})
    row["sourcePivotCm"]=row["pivotCm"]
    report=dict(parts={prior.FORWARD:row},doorStart=start,
                doorFrameAdded=old_count-len(omit)+len(new.faces),
                removedPaintTriangles=len(omit),newPaintTriangles=len(new.faces))
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")


if __name__=="__main__": main()

"""Seat the painted upper return of the MAIN847 door in its actual roof and shoulder."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding847.model import build as curved

prior,io=curved.prior,curved.io
KEY=prior.FORWARD


def ease(value):
    t=np.clip(value,0.,1.)
    return t*t*(3.-2.*t)


def fit_to_shell(grid,u,hull,drive):
    old=grid.copy()
    for row in grid:
        ax,ay,az=row[0]
        left=ease((-ax-48.)/68.)
        upper=ease((az-(239.-50.*left))/(33.+12.*left))
        if upper==0:
            continue
        # Lengthen only the feathered outer landing at the shoulder. It laps
        # onto the supporting sheet before that sheet ends at x=-140.
        corner=left*ease((az-220.)/32.)
        row[:,0]-=12.*corner*ease((u-.21)/.79)
        row[:,2]+=3.5*corner*ease((u-.21)/.79)
        for j in range(1,len(u)):
            x,y,z=row[j]
            # Continue the roof plane across the hole using an intact section
            # of the same roof. Elsewhere the measured, local sheet takes over.
            liner=hull.outer(-180.,z,1)
            local=hull.outer(x,z,1)
            if local is not None and abs(local-liner)<4.:
                liner=local
            support=liner
            if x<-99.:
                measured=drive.outer(x,z,1) if x<=-140. else None
                if measured is not None:
                    support=max(liner,measured)
                # Carry the bearing plane across the last few cm of the
                # shoulder rather than letting its cut end indent the skin.
                bearing=drive.outer(min(x,-157.),z,1)
                if bearing is not None:
                    liner+=max(bearing-liner,0.)*ease((-99.-x)/46.)
            t=u[j]
            # Seat the outer half against the plating. The low bead peaks
            # toward the seal, with a gradual return in both directions.
            crown=(4.-2.*left)*np.sin(np.pi*t)**2
            seat=liner+.65+crown
            seal_return=ay+(seat-ay)*ease(t/.35)
            lap=ease((t-.82)/.18)
            target=(1.-lap)*seal_return+lap*(support-1.0)
            row[j,1]+=upper*(target-y)
    assert np.array_equal(grid[:,0],old[:,0])
    assert np.array_equal(grid[old[:,:,2]<205.],old[old[:,:,2]<205.])
    delta=old[:,:,1]-grid[:,:,1]
    mask=(old[:,:,0]<-108.)&(old[:,:,2]>238.)&(old[:,:,2]<286.)
    return dict(maxShoulderCornerSetbackCm=float(delta[mask].max()),
                maxUpperMiddleSetbackCm=float(delta[np.abs(old[:,:,0])<65.].max()))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    io.ASSET="/Game/K01Windshield831"
    io.ORIGINS[KEY]=np.zeros(3)
    mesh,spec,uv,meta=prior.load_mesh(TOOLS/"K01Boarding847/model",KEY,np.zeros(3))
    template,_,_,source=prior.load_mesh(curved.BASE,KEY,np.zeros(3))
    hull,_,_,_=prior.load_mesh(TOOLS/"K01Boarding845/model",prior.BODY,io.ORIGINS[prior.BODY])
    drive,_,_,_=prior.load_mesh(curved.BASE,"part_02488",io.ORIGINS["part_02488"])
    wall=curved.Skin(np.asarray(hull.faces)[:,:,:3],1)
    shoulder=curved.Skin(np.asarray(drive.faces)[:,:,:3],1)
    start=source["doorStart"]
    rows=curved.original_rows(template.faces[start:start+22*28])
    measured={}
    def fit(grid,u):
        measured.update(fit_to_shell(grid,u,wall,shoulder))
    band=curved.curved_band(rows,wall,spec["slots"].index("K01_Ivory"),fit=fit)
    end=meta["doorStart"]+meta["doorFrameAdded"]
    assert len(band.faces)==meta["newPaintTriangles"]
    begin=end-len(band.faces)
    assert mesh.slots[begin:end]==band.slots
    mesh.faces[begin:end]=band.faces
    row=io.register(KEY,mesh,spec["slotAssets"],uv,spec["sha256"],{})
    row["sourcePivotCm"]=row["pivotCm"]
    report={**meta,"parts":{KEY:row},"upperReturnCm":measured}
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(measured)


if __name__=="__main__":
    main()

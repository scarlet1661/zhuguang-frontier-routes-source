"""Form the two painted sheets at the shoulder end of the entry header together."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding848.model import build as shallow

curved,prior,io=shallow.curved,shallow.prior,shallow.io
ease=shallow.ease
DRIVE="part_02488"


def outer(x,z):
    # The side and pitched roof are tangent to one common rounded fold.
    # The fold climbs as the drive shoulder tapers toward the doorway.
    side=365.0+.41*np.maximum(-x-147.,0.)**2/(np.maximum(-x-147.,0.)+10.)
    pitch=1.163
    roof=360.+pitch*(286.-z)+4.8+4.0*ease((-x-160.)/65.)
    radius=18.
    outer_face=np.minimum(side,roof)-np.maximum(radius-np.abs(side-roof),0.)**2/(4*radius)
    # The forward upper edge lands directly on the unbroken roof sheet.
    landing=ease((x+176.)/49.)*ease((z-288.)/15.)
    roof_skin=360.+pitch*(286.-z)
    return outer_face+(roof_skin-.55-outer_face)*landing


def influence(x,z):
    return ease((x+263.)/47.)*(1.-ease((x+105.)/39.))*ease((z-201.)/42.)


def form_drive(p):
    x,y,z=p.T
    # Extend the hidden lip only above the sealed opening, into the roof
    # landing. The two parts overlap there without coplanar triangles.
    xx=x+35.*ease((x+180.)/40.)*ease((z-269.)/27.)
    weight=influence(x,z)
    return np.column_stack((xx,y+weight*(outer(xx,z)-.75-y),z))


def reform_apron(mesh,spec):
    slot=spec["slots"].index("K01_PanelPaint")
    first=len(mesh.slots)-1
    while first and mesh.slots[first-1]==slot:
        first-=1
    assert 13000<first<len(mesh.slots)-3000
    f=np.asarray(mesh.faces[first:])
    p=f[:,:,:3].reshape(-1,3)
    n=f[:,:,3:6].reshape(-1,3)
    new=form_drive(p)
    active=np.any(np.abs(new-p)>1e-9,axis=1)
    # Transport the actual sheet tangents, including where depth is fully
    # determined by the common fold and a general 3-D warp would be singular.
    old=n[active]
    tx=np.column_stack((old[:,1],-old[:,0],np.zeros(len(old))))
    tz=np.cross(tx,old)
    tx,tz=io.norm(tx),io.norm(tz)
    q=p[active]
    def tangent(v):
        return (form_drive(q+.002*v)-form_drive(q-.002*v))/.004
    mapped=io.norm(np.cross(tangent(tz),tangent(tx)))
    assert np.all(np.isfinite(mapped))
    n[active]=mapped
    f[:,:,:3]=new.reshape(f.shape[0],3,3)
    f[:,:,3:6]=n.reshape(f.shape[0],3,3)
    mesh.faces[first:]=list(f)
    return first


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    key=prior.FORWARD
    io.ORIGINS[key]=np.zeros(3)
    frame,fs,uv,meta=prior.load_mesh(TOOLS/"K01Boarding848/model",key,np.zeros(3))
    template,_,_,orig=prior.load_mesh(curved.BASE,key,np.zeros(3))
    hull,_,_,_=prior.load_mesh(TOOLS/"K01Boarding845/model",prior.BODY,io.ORIGINS[prior.BODY])
    drive,spec,drive_uv,_=prior.load_mesh(curved.BASE,DRIVE,io.ORIGINS[DRIVE])
    wall=curved.Skin(np.asarray(hull.faces)[:,:,:3],1)
    old_drive=curved.Skin(np.asarray(drive.faces)[:,:,:3],1)
    start=orig["doorStart"]
    rows=curved.original_rows(template.faces[start:start+22*28])
    def fit(grid,u):
        shallow.fit_to_shell(grid,u,wall,old_drive)
        x,y,z=grid.transpose(2,0,1)
        # Retain the original seal and transition into its machined reveal.
        w=influence(x,z)*ease(u/.43)[None,:]
        y+=w*(outer(x,z)-y)
    band=curved.curved_band(rows,wall,fs["slots"].index("K01_Ivory"),fit=fit)
    end=meta["doorStart"]+meta["doorFrameAdded"]
    begin=end-len(band.faces)
    assert len(band.faces)==meta["newPaintTriangles"] and frame.slots[begin:end]==band.slots
    frame.faces[begin:end]=band.faces
    io.ASSET="/Game/K01Windshield831"
    fr=io.register(key,frame,fs["slotAssets"],uv,fs["sha256"],{})
    first=reform_apron(drive,spec)
    io.ASSET="/Game/K01ShellMatch830"
    dr=io.register(DRIVE,drive,spec["slotAssets"],drive_uv,spec["sha256"],{})
    for r in (fr,dr):
        r["sourcePivotCm"]=r["pivotCm"]
    (HERE/"manifest.json").write_text(json.dumps({
        **meta,"parts":{key:fr,DRIVE:dr},"driveJointStart":first,
        "prior":{"frame":848,"drive":846}},indent=2),encoding="utf8")


if __name__=="__main__":
    main()

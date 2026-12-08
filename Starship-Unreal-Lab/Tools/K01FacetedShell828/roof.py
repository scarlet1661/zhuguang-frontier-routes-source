"""Add the cassette flashing and one folded joint cap on the actual K-01 roof skin."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from model import Surface, export_surface, read_surface, rectangle, source

OUT = LAB / "Automation/Evidence/K01FacetedShell828/roof"
FIXTURE = "part_02467"
HULL = "part_02484"
STOCK = LAB / f"Automation/Evidence/Exterior748/fbx/{FIXTURE}.fbx"
SKIN = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-stern-surface-p4/fbx/part_02484.fbx"


class TopSkin:
    def __init__(self, part, pivot):
        vertices = part["V"] * [100,-100,100] + pivot
        triangles = vertices[part["corners"][source.triangles(part)]]
        triangles = triangles[triangles[:,:,2].max(1)>340]
        a,b,c = triangles[:,0],triangles[:,1],triangles[:,2]
        u,v = b-a,c-a
        determinant = u[:,0]*v[:,1] - u[:,1]*v[:,0]
        usable = np.abs(determinant)>.01
        self.a,self.u,self.v,self.d = a[usable],u[usable],v[usable],determinant[usable]

    def height(self,x,y):
        a,u,v,d = self.a,self.u,self.v,self.d
        s = ((x-a[:,0])*v[:,1]-(y-a[:,1])*v[:,0])/d
        t = (u[:,0]*(y-a[:,1])-u[:,1]*(x-a[:,0]))/d
        inside = (s>=-1e-6)&(t>=-1e-6)&(s+t<=1+1e-6)
        return float((a[:,2]+s*u[:,2]+t*v[:,2])[inside].max())


def apron(mesh, skin):
    # The inner upstand meets the vertical wall of the installed dark tray;
    # the outer toe turns down into the real cambered deck at every corner.
    def loop(offset,height):
        outline=rectangle(-1005-offset,-870+offset,-100-offset,100+offset,
                          3+offset*.52,3+offset*.52)
        return np.array([(x,y,skin.height(x,y)+height) for x,y in outline])
    sections = [loop(6.8,-.23),loop(6.8,.50),loop(5.85,1.38),
                loop(1.15,1.38),loop(.40,2.05),loop(.40,3.15),loop(-.25,3.15)]
    for a,b in zip(sections,sections[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a)
            mid = (a[i]+a[j])*.5
            out=(mid[:2]-[-937.5,0]); out/=np.linalg.norm(out)
            mesh.facet([a[i],a[j],b[j],b[i]],[out[0],out[1],1.])


def add_joint(mesh,skin):
    # A folded raised seam cap with a short return on its outer end. Its ends
    # meet the cassette flange and the first steep roof facet respectively.
    width=[(-3.05,-.25),(-3.05,.62),(-1.9,1.82),(1.7,1.82),(2.65,.94),(2.65,-.25)]
    def section(y, factor):
        x=-888.+.09*(y-105.8)
        return np.array([(x+dx,y,skin.height(x+dx,y)+dz*factor) for dx,dz in width])
    # Locate the diagonal crease on each side of the hem, where the factory
    # roof slope visibly steepens. Stop along that same line across its width.
    def break_y(x):
        def dz(y):return (skin.height(x,y+.15)-skin.height(x,y-.15))/.3
        lo,hi=245.,287.
        assert dz(lo)>-.20 and dz(hi)<-.5
        for _ in range(18):
            m=(lo+hi)/2
            if dz(m)>-.40:lo=m
            else:hi=m
        return (lo+hi)/2
    edge = break_y(-873.)
    samples = [102.,106.8,113.,120.,130.,155.,180.,205.,230.,250.,edge-1.7]
    rings=[section(y,1.) for y in samples if y < edge-.2]
    last=section(edge,.42)
    for vertex,(dx,dz) in zip(last,width):
        vertex[1]=break_y(vertex[0])
        vertex[2]=skin.height(*vertex[:2])+dz*.42
    rings.append(last)
    for a,b in zip(rings,rings[1:]):
        for i in range(len(width)-1):
            normal=[-1,0,.35] if i==0 else ([1,0,.35] if i==4 else [0,0,1])
            mesh.facet([a[i],a[i+1],b[i+1],b[i]],normal)
    mesh.facet(last,[0,1,.09])
    return last[2].round(3).tolist()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    pivot=np.array(rows[FIXTURE]["origin"])
    original=source.batch_models(STOCK)[FIXTURE]
    skin=TopSkin(source.batch_models(SKIN)[HULL],rows[HULL]["origin"])
    mesh=read_surface(original,100,pivot)
    preserved=np.array(mesh.faces)
    apron(mesh,skin)
    end=add_joint(mesh,skin)
    dest=OUT/"fbx"/f"{FIXTURE}.fbx"
    dest.parent.mkdir(parents=True,exist_ok=True)
    data=export_surface(FIXTURE,mesh,pivot,original["slots"],list(original["UV"]),dest)
    out=source.batch_models(dest)[FIXTURE]
    loaded=read_surface(out,100,pivot)
    assert len(loaded.faces)==len(mesh.faces)
    before=np.array(loaded.faces[:len(preserved)])
    assert np.max(np.abs(before[:,:,:3]-preserved[:,:,:3]))<.002
    assert np.max(np.abs(before[:,:,6:]-preserved[:,:,6:]))<.00001
    assert original["slots"]==out["slots"] and list(original["UV"])==list(out["UV"])
    data.update(asset="/Game/Wayfarer/Meshes/batch_013_part_02467",pivot=pivot.tolist(),
                fbx="fbx/part_02467.fbx",baseTriangles=len(preserved),
                baseSha256=hashlib.sha256(STOCK.read_bytes()).hexdigest(),
                endOnRoofCreaseCm=end,basePositionMaxErrorCm=float(np.max(np.abs(before[:,:,:3]-preserved[:,:,:3]))),
                changed="Cassette flange and narrow folded seam cover. Five fins remain separate.")
    (OUT/"geometry.json").write_text(json.dumps({"parts":{FIXTURE:data}},indent=2),encoding="utf-8")
    print(data)


if __name__=="__main__":main()

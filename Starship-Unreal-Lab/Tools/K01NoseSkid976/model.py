"""Form one graphite cheek and its underbody return on each side of the K-01 nose."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01Nozzle832.model import build as io

ev = here.parents[1] / "Automation/Evidence"
out = ev / here.name / "model"
name = "SM_K01_ForwardShell829"
old = ev / "K01AftWell929/model"
before = ev / "K01Nozzle975/stern/cd171fccb328/1080/captures.json"


def tree_for(points):
    return BVHTree.FromPolygons(points.reshape(-1, 3).tolist(),
                                np.arange(points.shape[0]*3).reshape(-1, 3).tolist(), all_triangles=True)


def surface(tree, x, z, side):
    hit = tree.ray_cast((x, 640 * side, z), (0, -side, 0))[0]
    if hit is None or hit.y * side < 90:
        raise ValueError((x, z, side, "no cheek surface"))
    return np.array(hit)


def shoe(mesh, tree, side):
    # The fair face bridges the old side pressing. The turned hem actually runs
    # down the cheek and underneath. Its buried end follows the measured belly.
    stations = np.array([
        # ship X, top edge Z, upper tangent of the lower fold Z
        (850,-25,-29), (855,-18,-29.5), (875,12,-29), (898,46,-27),
        (918,70,-24), (924,72,-22), (953,63,-18), (986,52,-14),
        (1012,43,-8), (1035,35,-1), (1049,30,5), (1055,27,9)
    ], float)
    xs = np.unique(np.r_[stations[:,0], np.arange(850,1055,2.4)])
    # Reserve full small panels around the two attachment holes.
    holes = [(882.,889.,.49), (924.,931.,.79)]
    for lo, hi, _ in holes:
        xs = np.unique(np.r_[xs[(xs<=lo)|(xs>=hi)], lo, hi])
    top, bend = (np.interp(xs, stations[:,0], a) for a in stations.T[1:])
    rows = []
    for x, ztop, zfold in zip(xs,top,bend):
        zhigh = ztop-1.5
        casing = max(abs(surface(tree,x,z,side)[1]) for z in np.linspace(zfold,zhigh,17))
        # Roll the back of the leading edge into its seat at both end stations.
        fade = np.clip(min((x-xs[0])/6, (xs[-1]-x)/5),0,1)
        yface = casing+2.35
        zbottom = np.interp(x, [850,920,985,1035,1055], [-44,-43,-35,-29,-26])
        def point(z, desired):
            stock = abs(surface(tree,x,z,side)[1])
            return (x, side*((1-fade)*(stock-.75)+fade*desired), z)
        zlower = zfold-6
        ylower = max(yface-2.,abs(surface(tree,x,zlower,side)[1])+1.6)
        ztoe = .45*zlower+.55*zbottom
        ytoe = max(ylower-.84*(zlower-ztoe),abs(surface(tree,x,ztoe,side)[1])+2.)
        ybelly = abs(surface(tree,x,zbottom,side)[1])
        rows.append([
            point(ztop,abs(surface(tree,x,ztop,side)[1])-.65),
            point(zhigh,yface-.55),
            point(zfold,yface),
            # A shallow outward-facing brake before the downward return catches
            # the same hangar light as the top arris, even when the belly is dark.
            point(zfold-.85,yface+3.2),
            point(zfold-1.75,yface+3.65),
            point(zlower,ylower+1.65),
            point(ztoe,ytoe),
            point(zbottom,ybelly+1.5),
            point(zbottom-2.5,abs(surface(tree,x,zbottom-2.5,side)[1])-.75)])
    grid = np.array(rows)
    graphite, steel = 3, 1
    start = len(mesh.faces)
    def facet(poly, slot=graphite):
        for j in range(1,len(poly)-1):
            p=np.array([poly[0],poly[j],poly[j+1]])
            n = np.cross(p[1]-p[0],p[2]-p[0])
            if np.linalg.norm(n)<1e-8:
                continue
            if n[1]*side<0:
                p=p[[0,2,1]]
                n=-n
            n/=np.linalg.norm(n)
            uv=p[:,[0,2]]/70.
            mesh.add(np.column_stack([p,np.tile(n,(3,1)),uv,uv]),slot)
    for i in range(len(grid)-1):
        for j in range(grid.shape[1]-1):
            quad=grid[[i,i+1,i+1,i],[j,j,j+1,j+1]]
            opening = next((h for h in holes if h[0]==xs[i] and h[1]==xs[i+1]),None)
            if j!=1 or opening is None:
                facet(quad)
                continue
            # Cut a true countersink into this face. Match the rim to its four
            # surrounding edges and close the bottom with a recessed screw head.
            t=opening[2]
            center=(quad[0]+quad[1])*.5*t+(quad[2]+quad[3])*.5*(1-t)
            slope=((quad[1,1]-quad[0,1])*t+(quad[2,1]-quad[3,1])*(1-t))/(xs[i+1]-xs[i])
            rim=[]; inner=[]
            for corner in range(4):
                a=quad[corner]-center
                b=quad[(corner+1)%4]-center
                angles=np.unwrap(np.arctan2([a[2],b[2]],[a[0],b[0]]))
                for angle in np.linspace(*angles,5,endpoint=False):
                    dx,dz=np.cos(angle),np.sin(angle)
                    rim.append(center+np.array([dx,dx*slope,dz])*1.55)
                    inner.append(center+np.array([dx,dx*slope,dz])*1.04-[0,side*.62,0])
            for k in range(20):
                a,b=k,(k+1)%20
                facet([quad[k//5],rim[a],rim[b]])
                if b%5==0:facet([quad[k//5],rim[b],quad[b//5]])
                facet([rim[a],inner[a],inner[b],rim[b]],steel)
            facet(inner,steel)
    return dict(first=start,triangles=len(mesh.faces)-start,spanCm=float(np.ptp(xs)),fasteners=len(holes))


def build(mesh, tree, row, raw, baseline):
    regions = [shoe(mesh,tree,side) for side in (-1,1)]
    assert regions[0]["triangles"] == regions[1]["triangles"]
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out
    io.ASSET=row["asset"].split("/Meshes/")[0]
    io.ORIGINS[name]=np.array(row["pivotCm"])
    materials={s:baseline["materials"][s].split(".")[0] for s in row["slots"]}
    result=io.register(name,mesh,materials,list(raw["UV"]),row["sha256"],
                       dict(originalTriangles=row["triangles"],shoes=regions))
    (out/"manifest.json").write_text(json.dumps({"parts":{name:result}},indent=2))
    print(regions, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    row = json.loads((old/"manifest.json").read_bytes())["parts"][name]
    source = old / row["fbx"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == row["sha256"]
    raw = io.source.batch_models(source, {name})[name]
    mesh = io.read_surface(raw, 100, np.array(row["pivotCm"]))
    frames = json.loads(before.read_bytes())["samples"]
    baseline = next(s for s in frames if s["file"] == "haven-glass.png")["meshParts"]["forward"]
    assert len(mesh.faces) == baseline["triangles"] == row["triangles"]
    tree = tree_for(np.asarray(mesh.faces)[:, :, :3])
    if "--verify-file" in sys.argv:
        final = json.loads((out/"manifest.json").read_bytes())["parts"][name]
        file = out/final["fbx"]
        assert hashlib.sha256(file.read_bytes()).hexdigest()==final["sha256"]
        baked = io.source.batch_models(file,{name})[name]
        finished = io.read_surface(baked,100,np.array(row["pivotCm"]))
        n = len(mesh.faces)
        error = np.abs(np.array(mesh.faces)-np.array(finished.faces[:n])).max(axis=(0,1))
        assert max(error[:3])<.002 and max(error[3:])<.001
        assert list(mesh.slots)==list(finished.slots[:n]) and raw["slots"]==baked["slots"]
        assert set(raw["UV"])==set(baked["UV"])
        receipt=dict(originalTriangles=n,added=len(finished.faces)-n,
                     maxRetainedVertexErrorCm=float(max(error[:3])),
                     maxRetainedNormalOrUVError=float(max(error[3:])))
        (out/"corner-check.json").write_text(json.dumps(receipt,indent=2))
        print(receipt,flush=True)
        return
    build(mesh, tree, row, raw, baseline)


if __name__ == "__main__":
    main()

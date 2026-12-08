"""Kestrel A. Recess the core in its own casing while retaining the live plume sockets."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools"))
from K01Nozzle832.model import build as io

out = lab / "Automation/Evidence/K01AnnularCore982/model"
stock = lab / "SourceData/FBX/batch_013.fbx"
rows = {r["id"]: r for r in json.loads((lab / "SourceData/import-manifest.json").read_bytes())["parts"]}
materials = "/Game/Wayfarer/Materials/Instances/MI_"
graphite = "/Game/K01ShellMatch830/Materials/MI_K01_Graphite"
well_back = "/Game/K01ShellMatch830/Materials/MI_K01_VentWell"
segments = 72


def revolve(mesh, side, profile, slot):
    # Section travels from outer mouth toward the axis; the visible normals face the bore.
    angles = np.linspace(0, 2*np.pi, segments+1)
    c, s = np.cos(angles), np.sin(angles)
    for (x, r), (xn, rn) in zip(profile, profile[1:]):
        dx, dr = xn-x, rn-r
        normal = io.norm(np.column_stack(np.broadcast_arrays(dr, -dx*c, -dx*s)))
        rings = []
        for xx, radius in ((x,r), (xn,rn)):
            pts = np.column_stack(np.broadcast_arrays(xx, side*470+radius*c, 78+radius*s))
            uv = np.column_stack((.5+radius*c/190, .5+radius*s/190))
            rings.append(np.column_stack((pts,normal,uv,uv)))
        first, last = rings
        for j in range(segments):
            mesh.add([first[j],first[j+1],last[j+1],last[j]],slot)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE, io.ASSET = out, "/Game/Wayfarer"
    ids = [f"part_{i:05}" for i in (2511,2512,2513,2514,2517,2518,2519,2520)]
    originals = io.source.batch_models(stock,set(ids))
    stock_sha = hashlib.sha256(stock.read_bytes()).hexdigest()
    built = {}
    for side, start in ((-1,2511),(1,2512)):
        for offset in (0,2,6,8):
            key = f"part_{start+offset:05}"
            name = "batch_013_"+key
            m = originals[key]
            origin = np.array(rows[key]["origin"])
            io.ORIGINS[name] = origin
            mats = {slot:materials+slot for slot in m["slots"]}
            mesh = io.Surface()
            if offset==0:
                orig = io.read_surface(m,100,origin)
                faces = np.asarray(orig.faces)
                cap = np.max(abs(faces[:,:,0]+1190),axis=1)<.015
                assert cap.sum()==72 and set(np.array(orig.slots)[cap])=={1}
                # Reuse the exact outer vertices of the stock cap, including its angular phase.
                for face, mat, is_cap in zip(orig.faces,orig.slots,cap):
                    if not is_cap:
                        mesh.add(face,mat)
                        continue
                    radius = np.hypot(face[:,1]-side*470,face[:,2]-78)
                    edge = face[radius>89.9].copy()
                    assert len(edge)==2
                    inner = edge.copy()
                    inner[:,1:3] = np.array([side*470,78])+(edge[:,1:3]-[side*470,78])*45/90
                    mesh.add([edge[0],edge[1],inner[1],inner[0]],mat)
                # The inner liner overlaps the mounting land radially (different axial planes).
                revolve(mesh,side,[(-1190,45),(-1166,44),(-1164,42),(-1164,0)],1)
            elif offset==2:
                # Preserve the original bounds front and radial centre, used by DrivePlumes.
                x = rows[key]["boundsMin"][0]
                revolve(mesh,side,[(x,62.5),(x,56),(x+.4,53),(x+1.4,43),
                                   (x+2.6,41.5),(x+3.6,41.5)],0)
            elif offset==6:
                # The old pointed centre plug becomes a continuous, blind graphite well.
                mats = {"K01_Well":graphite,"K01_Back":well_back}
                revolve(mesh,side,[(-1193.6,41.5),(-1192.5,40.7),(-1189,39.4),
                                   (-1177,36.3),(-1170,35.8),(-1168.8,34)],0)
                revolve(mesh,side,[(-1168.8,34),(-1168.1,31),(-1167.8,0)],1)
            else:
                # Former radial stays become an annular retaining lip seated under the stock liner.
                mats = {"K01_Collar":graphite}
                revolve(mesh,side,[(-1202.2,66),(-1202.0,64.7),(-1201.4,63.6),
                                   (-1199.4,61.4),(-1198.0,60.8),(-1197.2,60.6)],0)
            built[name] = io.register(name,mesh,mats,list(m["UV"]),stock_sha,
                                      dict(sourceNode=key, originalTriangles=rows[key]["triangles"]))
    (out/"manifest.json").write_text(json.dumps(dict(parts=built,profile=dict(
        boreDiameterCm=83,lipToBackCm=34.4,emitterToBackCm=29.4,
        casingCapReplacedPerSide=72,outerLinersUnchanged=True)),indent=2),encoding="utf8")


if __name__=="__main__":
    build()

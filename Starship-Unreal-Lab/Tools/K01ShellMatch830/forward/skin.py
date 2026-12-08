"""Measure the MAIN828 forebody and glazing in ship centimetres."""
from pathlib import Path
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from model import source


def read():
    rows = {p["id"]:p for p in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    batch = LAB/"SourceData/FBX"
    ids = {f"part_{k:05}" for k in range(2452,2467)} | {"part_02477"}
    raw = source.batch_models(batch/"batch_013.fbx",ids)
    glass = {"part_01821","part_01822","part_01823","part_01839"}
    raw.update(source.batch_models(batch/"batch_010.fbx",glass))
    raw.update(source.batch_models(LAB/"Automation/Evidence/K01FacetedShell828/stern-r1/fbx/part_02484.fbx"))
    art = LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    raw.update(source.batch_models(art/"candidate-hood-surface-p6/fbx/part_02463.fbx"))
    triangles = {}
    for key, part in raw.items():
        v = part["V"]*[100,-100,100] + rows[key]["origin"]
        triangles[key] = v[part["corners"][source.triangles(part)]]
    return triangles


class Skin:
    def __init__(self, triangles, axis):
        self.axis = axis
        self.flat = [i for i in range(3) if i!=axis]
        a = triangles[:,0]
        u = triangles[:,1]-a
        v = triangles[:,2]-a
        p,q = self.flat
        det = u[:,p]*v[:,q] - u[:,q]*v[:,p]
        keep = abs(det)>1e-5
        self.a,self.u,self.v,self.det = a[keep],u[keep],v[keep],det[keep]

    def intersections(self,x,y):
        p,q = self.flat
        a,u,v,d = self.a,self.u,self.v,self.det
        h = ((x-a[:,p])*v[:,q] - (y-a[:,q])*v[:,p])/d
        k = (u[:,p]*(y-a[:,q])-u[:,q]*(x-a[:,p]))/d
        valid = (h>=-1e-5)&(k>=-1e-5)&(h+k<=1.00001)
        return (a[:,self.axis] + h*u[:,self.axis] + k*v[:,self.axis])[valid]

    def outer(self,x,y,side):
        ints=self.intersections(x,y)*side
        a=ints[ints>100]
        return float(a.max()) if len(a) else None


if __name__=="__main__":
    tri=read()
    body=np.concatenate([v for k,v in tri.items() if k>="part_02452" and k!="part_02477"])
    sk=Skin(body,1)
    for x in [-170,-151,-141,-126,-115,0,111,125,141,156,180,310,510,637,656,665,721,765,783,792,801,820,850,880,905,920,958,1010]:
        print(x,[round(a,1) if (a:=sk.outer(x,z,1)) else None for z in [-46,-20,0,20,40,72,110,142,180,215,242,260,279,289]])
    for k in ["part_01821","part_01822","part_01823"]:
        v=np.unique(tri[k].reshape(-1,3).round(1),axis=0)
        print(k,len(v),v[::max(1,len(v)//30)])
    roof=Skin(body,2)
    for x in [745,760,771,780,786,790,794,798,804,815,835,867,900]:
        print("roof",x,[round(a,1) if (a:=roof.outer(x,y,1)) else None for y in [0,80,155,180,187,199,220,250,275,285,295,305,315]])

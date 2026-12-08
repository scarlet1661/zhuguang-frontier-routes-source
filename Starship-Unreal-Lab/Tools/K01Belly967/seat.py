"""Locate the fixed rail in the installed shoulder section, in ship centimetres."""
import sys
from pathlib import Path
import numpy as np

tools=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(tools/"K01Belly966"))
import geometry as g

def shoulder():
    name="part_02488"
    raw=g.k1_fbx.batch_models(tools/"K01RubRail887/model"/(name+".fbx"),{name})[name]
    pivot=next(r["origin"] for r in g.read(g.lab/"SourceData/import-manifest.json")["parts"] if r["id"]==name)
    v=raw["V"]*[100,-100,100]+pivot
    tri=v[raw["corners"][g.k1_fbx.triangles(raw)]]
    return tri[(tri[:,:,0].max(1)>-390)&(tri[:,:,1].max(1)>250)&(tri[:,:,2].min(1)<30)]

def wall(tri,y,z):
    a,b,c=tri.transpose(1,0,2)
    p=b-a;q=c-a
    den=p[:,1]*q[:,2]-p[:,2]*q[:,1]
    valid=abs(den)>1.e-8
    den=np.where(valid,den,1)
    u=((y-a[:,1])*q[:,2]-(z-a[:,2])*q[:,1])/den
    v=((z-a[:,2])*p[:,1]-(y-a[:,1])*p[:,2])/den
    x=(a[:,0]+u*p[:,0]+v*q[:,0])[valid&(u>=0)&(v>=0)&(u+v<=1)]
    return max((i for i in x if i < -145),default=float("nan"))

if __name__=="__main__":
    tris=shoulder()
    for y in range(295,451,5):
        z=np.interp(y,[295,303,430,438],[-75,-73,-29,-21])
        print(y,round(z,1),[round(wall(tris,y,z+d),1) for d in (0,7,14,22,30,45)])

"""Identify old fixture fragments caught in the ordinary aisle camera of shelf A."""
from pathlib import Path
import sys,json
import numpy as np
from math import tan,radians
from importlib import reload
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,'C:/Program Files/Blender Foundation/Blender 5.2/5.2/scripts/addons_core/io_scene_fbx')
import fbx2json
m=json.loads((root/'SourceData/import-manifest.json').read_bytes())
O=np.array([0.,15.,160.])
def unit(v): return v/np.linalg.norm(v)
F=unit(np.array([210.,-234.,98.])-O); R=unit(np.cross((0.,0.,1.),F)); U=np.cross(F,R)
samples=[(606,110),(750,143),(823,141),(486,137),(660,100),(622,116),(808,140),(697,127)]
ds=np.array([unit(F+R*((x+.5-640)*tan(radians(38))/640)+U*((360-y-.5)*tan(radians(38))/640)) for x,y in samples])
targets={}
for row in m['parts']+m['labels']:
    lo,hi=np.array(row['boundsMin']),np.array(row['boundsMax'])
    a=(lo-O)/ds;b=(hi-O)/ds
    valid=np.minimum(a,b).max(axis=1)<=np.maximum(a,b).min(axis=1)
    if np.any(valid): targets.setdefault(row['fbx'],{})[row['id']]=row
hits=[[] for _ in ds]
for filename,rows in targets.items():
    doc,_=reload(fbx2json).parse(str(root/'SourceData/FBX'/filename),use_namedtuple=True)
    objects=next(x for x in doc.elems if x.id==b'Objects')
    for g in objects.elems:
        if g.id!=b'Geometry': continue
        name=g.props[1].split(b'\0')[0].decode()
        if name not in rows:continue
        row=rows[name]
        vals={e.id:e.props[0] for e in g.elems if e.id in (b'Vertices',b'PolygonVertexIndex')}
        verts=np.asarray(vals[b'Vertices']).reshape(-1,3)*[100,-100,100]+row['origin']
        idx=np.asarray(vals[b'PolygonVertexIndex']);tri=verts[np.where(idx<0,-idx-1,idx).reshape(-1,3)]
        e1=tri[:,1]-tri[:,0]; e2=tri[:,2]-tri[:,0]; tv=O-tri[:,0]; q=np.cross(tv,e1)
        for n,d in enumerate(ds):
            p=np.cross(d,e2);det=(e1*p).sum(1)
            det[np.abs(det)<1e-12]=np.nan
            u=(tv*p).sum(1)/det; v=(q*d).sum(1)/det; dist=(e2*q).sum(1)/det
            valid=(u>=0)&(v>=0)&((u+v)<=1)&(dist>0)
            if valid.any():
                hits[n].append((round(float(dist[valid].min()),1),name,row['sourcePath']))
for sample,hit in zip(samples,hits): print(sample,sorted(hit)[:12])


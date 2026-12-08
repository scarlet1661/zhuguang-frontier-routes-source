"""Check the aperture on the emitted FBX independently of its tessellation."""
import json
from pathlib import Path
import sys
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from K01GrilleSeat988.model import hull,out,row,mesh,faces,centre,outer,radius,edges,order

fit=json.loads((out/'fit.json').read_bytes());built=hull.io.source.batch_models(out/row['fbx'],{hull.part})[hull.part]
indices=built['corners'].reshape(-1,3);actual=(built['V']*hull.axis+hull.pivot)[indices]
assembled=hull.tree(actual[-fit['formedTriangles']:]); theta=np.arange(512)*2*np.pi/512+.00051
unit=np.stack([np.cos(theta),np.sin(theta)],axis=1)
# Start each ray at the installed gasket. Its trimmed corners differ from the
# original nominal octagon, and the shared boundary has 57 actual vertices.
ids={i for edge in edges(np.arange(40658,41423)) & edges(np.arange(41423,41670)) for i in edge}
rim=(mesh['V'][list(ids)]*hull.axis+hull.pivot)[:,:2];rim=rim[order(rim)]-centre
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
e=np.roll(rim,-1,axis=0)-rim;den=cross(unit[:,None,:],e);u=cross(rim,unit[:,None,:])/den;d=cross(rim,e)/den
inside=np.min(np.where((u>=0)&(u<=1)&(d>0),d,np.inf),axis=1);assert np.isfinite(inside).all()
outside=radius(outer,unit);hits=0
for t in (.002,.05,.5,.95,.998):
    for x,y in centre+(inside+t*(outside-inside))[:,None]*unit:
        assert assembled.ray_cast(Vector((x,y,610.)),Vector((0,0,-1)))[0] is not None,(x,y,t)
        hits+=1
dark=[mesh['slots'].index(k) for k in ('K01_Graphite','K01_VentWell')]
before=np.isin(mesh['mat'],dark);after=np.isin(built['mat'],dark)
assert np.array_equal(faces[before],indices[after])
for old,new in [(mesh['N'],built['N']),*[(mesh['UV'][k],built['UV'][k]) for k in mesh['UV']]]:
    assert np.array_equal(old.reshape(len(before),3,-1)[before],new.reshape(len(after),3,-1)[after])
report=dict(coveredSectionRays=hits,sampledAzimuths=len(theta),matchedDarkFaces=int(before.sum()),
            meshJointMaxErrorCm=fit['maxJointErrorCm'])
(out/'section-check.json').write_text(json.dumps(report,indent=2));print(report)

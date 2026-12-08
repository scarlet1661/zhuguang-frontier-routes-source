"""Only the new fixed triangles against the 937 interaction's moving surfaces."""
import json,sys
from pathlib import Path
from math import radians,sin
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence'
dirs=[ev/c/'model' for c in ('K01RoofService935','K01VentBay936','K01VentService937',here.name)]
def read(path):return json.loads(path.read_bytes())
rows={k:(d,r) for d in dirs for k,r in read(d/'manifest.json')['parts'].items()}
def mesh(short):
    k='SM_K01_'+short;d,r=rows[k]
    return np.asarray(io.read_surface(io.source.batch_models(d/r['fbx'],{k})[k],100,np.array(r['pivotCm'])).faces)[:,:,:3]
def tree(a):return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
def rot(a,p,u,angle):return (a-p)@np.asarray(Matrix.Rotation(radians(angle),3,Vector(u))).T+p
def ease(t):
    s=np.clip(t,0.,1.);return s*s*(3.-2.*s)
rig=read(dirs[1]/'rig.json');H=np.array(rig['hinge']);U=rig['axis'];L=np.array(rig['latch']);M=np.array(rig['pivots']['Cam'])
O=np.array(rig['shaft']);V=rig['shaftAxis'];P=np.array(rig['motorPin']);B=np.array(rig['rodPin'])
parts=mesh('Vent936Tray');zones=read(dirs[3]/'groups.json')
addition=tree(parts[min(v['start'] for v in zones.values()):])
lid,grip,pinion,cam,dogs,guides=[mesh(k) for k in ('Roof935Cover','Roof935Latch','Vent936Pinion','Vent936Cam','Vent936Dogs','Vent936Guides')]
motor,rod,rock,blade=[mesh('Vent936'+k) for k in ('Motor','Rod','Rotor','Blade')]
cart,switch,thumb=[mesh('Vent937'+k) for k in ('Cartridge','Disconnect','Thumb')]
pivot=np.array(read(dirs[2]/'mounts.json')['Disconnect'])
hits={'hatchAndLatches':[],'bladeRockerAndActuator':[],'cartridgeAndControls':[]}
def check(group,a):hits[group].append(len(addition.overlap(tree(a))))
for q in np.linspace(0.,1.,61):
    a=50*ease(q/.16)
    skin=np.concatenate((lid,guides,rot(grip,L,U,-a),rot(pinion,L,U,-a),rot(cam,M,U,a),dogs+[0,7.2*sin(radians(a)),0]))
    check('hatchAndLatches',rot(skin,H,U,-78*ease((q-.16)/.84)))
    pin=rot(B,O,V,-14.5*q)
    align=np.array(Vector(B-P).rotation_difference(Vector(pin-P)).to_matrix()).T
    check('bladeRockerAndActuator',np.concatenate((rot(rock,O,V,-14.5*q),rot(blade,O,V,-14.5*q),(motor-P)@align+P,(rod-B)@align+pin)))
    moved=cart+np.array([0,0,16])*ease(q*2)+np.array([28,-105,30])*ease(q*2-1)
    check('cartridgeAndControls',np.concatenate((moved,rot(switch,pivot,[0,0,1],90*q),thumb+[0,-3.8*q,0])))
print({k:max(v) for k,v in hits.items()})
(dirs[-1].parent/'clearance.json').write_text(json.dumps(hits,indent=2))
assert all(max(v)==0 for v in hits.values())
# Feet intentionally enter the pan. Beyond the floor only the terminal lead ends and their
# retainer are meant to enter the existing rear junction.
prior_tri=parts[49*53*2:min(v['start'] for v in zones.values())]
prior_fixed=tree(prior_tri);contacts={}
for name,zone in zones.items():
    new_tri=parts[zone['start']:zone['start']+zone['triangles']]
    pairs=tree(new_tri).overlap(prior_fixed)
    contacts[name]=len(pairs)
    if pairs:
        # The contact must be on the existing junction body or its cap, whose
        # supplied envelope is 11.2 x 8.8 cm at (-115,-193).
        other=[(i,j) for i,j in pairs if np.any(prior_tri[j].min(0)<[-121,-198,304]) or np.any(prior_tri[j].max(0)>[-109,-188,314])]
        for i,j in other[:3]:print('unintended fixed contact',new_tri[i].round(1),prior_tri[j].round(1))
        assert name=='TerminalBank' and not other
(dirs[-1].parent/'mount-contacts.json').write_text(json.dumps(contacts,indent=2))


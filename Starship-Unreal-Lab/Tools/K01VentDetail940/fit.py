"""Measure moving interfaces on the exported triangles, using the Shipping pivots and ease curves."""
from pathlib import Path
import json,sys
import numpy as np
from math import radians,sin
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence';out=ev/here.name
dirs=[ev/c/'model' for c in ('K01RoofService935','K01VentBay936','K01VentService937','K01VentBead939',here.name)]
rows={k:(d,r) for d in dirs for k,r in json.loads((d/'manifest.json').read_bytes())['parts'].items()}
def mesh(n):
    key='SM_K01_'+n if not n.startswith('part_') else n
    d,r=rows[key]
    return np.asarray(io.read_surface(io.source.batch_models(d/r['fbx'],{key})[key],100,np.array(r['pivotCm'])).faces)[:,:,:3]
def tree(a):return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
def rot(a,p,ax,deg):return (a-p)@np.asarray(Matrix.Rotation(radians(deg),3,Vector(ax))).T+p
def ease(t):t=np.clip(t,0,1);return t*t*(3-2*t)
v=json.loads((dirs[1]/'rig.json').read_bytes())
H,A,C,O,K,P,B,D=[np.array(v[k]) for k in ('hinge','axis','latch','shaft','shaftAxis','motorPin','rodPin')]+[np.array(v['pivots']['Cam'])]
lid,guides,dogs,cam,pinion,shaft,rod,motor,cart,slide,floor=[mesh(n) for n in ('Roof935Cover','Vent936Guides','Vent936Dogs','Vent936Cam','Vent936Pinion','Vent936Rotor','Vent936Rod','Vent936Motor','Vent937Cartridge','Vent937Thumb','Vent936Tray')]
tray=tree(floor);seat=tree(cart);thumb=tree(slide+[0,-3.8,0])
socket=np.array(json.loads((dirs[2]/'mounts.json').read_bytes())['Cartridge'])
# A 7 cm wide and 2 cm tall set of rays clears both sides of the exported grip.
for xx in np.linspace(-3.5,3.5,15):
    for zz in np.linspace(7.65,9.65,9):
        assert seat.ray_cast(Vector(socket+[xx,-10,zz]),Vector((0,1,0)),20)[0] is None,(xx,zz)
station=mesh('Roof935Station');skin=mesh('part_02484')
def region(x,lo,hi):return x[((x.max(1)>=lo)&(x.min(1)<=hi)).all(1)]
surround=tree(np.concatenate([region(a,[-135,-343,294],[-20,-172,375]) for a in [station,skin]]))
base_pan=json.loads((dirs[-2]/'manifest.json').read_bytes())['parts']['SM_K01_Vent936Tray']['triangles']
bearing=tree(floor[base_pan:])
new_guides=tree(guides[1472:])
checks={};first={}
def check(name,l,r,lp=None,rp=None):
    pairs=l.overlap(r);checks[name]=max(checks.get(name,0),len(pairs))
    if pairs and name not in first:
        i,j=pairs[0];first[name]=[float(t),i,j]
        if lp is not None:first[name].append(lp[i].mean(0).round(2).tolist())
        if rp is not None:first[name].append(rp[j].mean(0).round(2).tolist())
for t in np.linspace(0,1,61):
    a=50*ease(t/.16);h=-78*ease((t-.16)/.84)
    dg=dogs+[0,7.2*sin(radians(a)),0];cm=rot(cam,D,A,a)
    check('sliding_bar_vs_new_guide_bushings',tree(dg),new_guides)
    # Gears deliberately mesh; check the new crank and its yoke separately.
    check('crank_vs_slotted_yoke',tree(cm[284:]),tree(dg[456:]),cm[284:],dg[456:])
    hparts=rot(np.concatenate([lid,guides,dg,cm,rot(pinion,C,A,-a)]),H,A,h)
    openlid=tree(hparts)
    check('cover_assembly_vs_seated_module',openlid,seat,hparts,cart)
    check('cover_assembly_vs_new_bearing_and_guides',openlid,bearing)
    pin=rot(B,O,K,-14.5*t);align=np.array(Vector(B-P).rotation_difference(Vector(pin-P)).to_matrix()).T
    rk=rot(shaft,O,K,-14.5*t);rd=(rod-B)@align+pin
    check('cover_assembly_vs_output_rocker_and_index',openlid,tree(rk),hparts,rk)
    check('rocker_vs_fork',tree(rk),tree(rd),rk,rd)
    check('rod_vs_new_fixed_hardware',tree(rd),bearing)
    check('rocker_vs_new_fixed_hardware',tree(rk),bearing)
for t in np.linspace(0,1,61):
    cc=cart+[0,0,16*ease(t*2)]+np.array([28,-105,30])*ease(t*2-1)
    body=tree(cc)
    check('cartridge_vs_socket',body,tray,cc,floor)
    check('cartridge_vs_open_cover',body,openlid)
    check('cartridge_vs_hull_and_station',body,surround)
    check('cartridge_vs_released_latch',body,thumb)
print(checks,first,flush=True)
(out/'fit.json').write_text(json.dumps({'posesPerStroke':61,'maxIntersections':checks,'firstHits':first},indent=2))
assert not any(checks.values()),first


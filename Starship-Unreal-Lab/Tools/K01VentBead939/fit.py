"""Check the reshaped sheet against the existing mounting feet and the moving drive."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from math import radians
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence'
def read(p):return json.loads(p.read_bytes())
model=ev/here.name/'model';baseline=ev/'K01VentTrim938/model'
rows={k:(folder,r) for folder in [ev/'K01VentBay936/model',ev/'K01VentService937/model',model] for k,r in read(folder/'manifest.json')['parts'].items()}
def faces(d,r):
    return np.array(io.read_surface(io.source.batch_models(d/r['fbx'],{r['part']})[r['part']],100,np.array(r['pivotCm'])).faces)[:,:,:3]
def mesh(k):return faces(*rows['SM_K01_'+k])
def tree(a):return BVHTree.FromPolygons(a.reshape(-1,3).tolist(),np.arange(a.size//3).reshape(-1,3).tolist(),all_triangles=True)
r=read(model/'sheet.json')
sheet=tree(mesh('Vent936Tray')[:r['newSheetTriangles']])
old=tree(faces(baseline,read(baseline/'manifest.json')['parts']['SM_K01_Vent936Tray'])[:r['oldSheetTriangles']])
def hit(bvh,xy):return bvh.ray_cast((*xy,340),(0,0,-1),80)[0].z
feet=[(-85+dx,-198+dy) for dx in (-9.5,9.5) for dy in (-4.1,4.1)]
feet.extend([(-104-6.9,-201),(-104+6.9,-201),(-91-3.95,-222.7-2.75),(-91+3.95,-222.7+2.75)])
depths=[hit(sheet,xy)-hit(old,xy)+.18 for xy in feet]
print('floor depth at each foot centre',list(zip(feet,depths)))
# On an inclined rib a flat foot can make contact off-centre.
old_pan=faces(baseline,read(baseline/'manifest.json')['parts']['SM_K01_Vent936Tray'])
groups=read(baseline/'groups.json')
contacts=[]
for (x,y),label in zip(feet,['CoolingBlock']*4+['TerminalBank']*2+['CappedPort']*2):
    z0=hit(old,(x,y))-.18
    tr=old_pan[groups[label]['start']:groups[label]['start']+groups[label]['triangles']]
    mask=((np.abs(tr[:,:,0]-x)<1.17)&(np.abs(tr[:,:,1]-y)<1.17)).all(1)&(np.abs(tr[:,:,2].min(1)-z0)<.003)
    assert mask.any()
    contacts.append(len(sheet.overlap(tree(tr[mask]))))
assert min(contacts)>0,contacts
rig=read(ev/'K01VentBay936/model/rig.json')
O,P,B=[np.array(rig[k]) for k in ('shaft','motorPin','rodPin')]
motor,rock,blade,rod,cart=[mesh(k) for k in ('Vent936Motor','Vent936Rotor','Vent936Blade','Vent936Rod','Vent937Cartridge')]
hits=[];introduced=[];diagnosed=False
for t in np.linspace(0,1,61):
    turn=np.array(Matrix.Rotation(radians(-14.5*t),3,Vector(rig['shaftAxis']))).T
    pin=(B-O)@turn+O
    align=np.array(Vector(B-P).rotation_difference(Vector(pin-P)).to_matrix()).T
    posed=np.concatenate(((motor-P)@align+P,(rock-O)@turn+O,(blade-O)@turn+O,(rod-B)@align+pin,cart+[0,0,16*min(2*t,1)]+np.array([28,-105,30])*max(2*t-1,0)))
    tparts=tree(posed);now={b for a,b in sheet.overlap(tparts)};before={b for a,b in old.overlap(tparts)}
    hits.append(len(now));introduced.append(len(now-before))
    if now and not diagnosed:
        for j in sorted(now)[:4]:print('touch',t,j,posed[j].round(2),j in before)
        diagnosed=True
assert max(introduced)==0,(max(hits),max(introduced))
(model.parent/'fit.json').write_text(json.dumps({'footCenterEngagementCm':depths,'footTriangleContacts':contacts,'samples':len(hits),'maxIntersectingFaces':max(hits),'newlyIntersectingFaces':max(introduced)},indent=2))
print(min(depths),max(depths),max(hits))


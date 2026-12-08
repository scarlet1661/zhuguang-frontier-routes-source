"""Far-side display casting and a separate swept ear on the original pitch parent."""
from collections import Counter
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01RoofTurret842R3.model import build as form
from model import read_surface

s = form.s
ARM = 'SM_K01Def_arm'
UPPER = 'SM_K01Def_carrier'


def plate(mesh, outline, levels, face, holes=()):
    """Loft a chamfered X/Z profile toward the camera on the negative-Y side."""
    q = np.asarray(outline)
    rings = [s.xz(s.inset(q,cut) if cut else q, y) for y,cut,_ in levels]
    winding = np.sign(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))
    for a,b,(_,_,mat) in zip(rings,rings[1:],levels[1:]):
        for i in range(len(a)):
            j = (i+1)%len(a)
            poly = np.array([a[i],a[j],b[j],b[i]])
            edge = q[j]-q[i]
            normal = winding*np.array([edge[1],0.,-edge[0]])
            if abs(a[i,1]-b[i,1])<1.e-6:
                normal = [0,-1,0]
            mesh.skin(poly,normal,mat)
    for ring,sign,cutouts in ((rings[0],1,()),(rings[-1],-1,holes)):
        s.planar(mesh,[ring[:,[0,2]],*cutouts],lambda a:s.xz(a,ring[0,1]),[0,sign,0],face)


def oval(points, radius):
    # Already-rounded sections keep their arc vertices. Only break the hard corners.
    p = np.asarray(points,float)
    result=[]
    for a,b,c in zip(np.roll(p,1,axis=0),p,np.roll(p,-1,axis=0)):
        back,forward=form.norm(a-b),form.norm(c-b)
        if back@forward < -.96:
            result.append(b)
            continue
        trim=min(radius,.24*np.linalg.norm(a-b),.24*np.linalg.norm(c-b))
        for t in (0.,.5,1.):
            result.append((1-t)**2*(b+trim*back)+2*t*(1-t)*b+t*t*(b+trim*forward))
    return np.array(result)


def fixed_casting(mesh):
    c = np.array([0.,70.])
    # The graphite foot already belongs to the dolly. Give its top corner a
    # continuous raised shoulder aimed down the long, fixed return.
    crown = oval([(6,77),(38,75.2),(48.0,71.6),(53.8,66.1),(58,59),
                  (58,36),(54.1,30),(51.0,32.5),(50.4,55.4),(46.6,61),
                  (38,65),(16.0,66.7),(8,69.2)],2.3)
    plate(mesh,crown,[(-30.8,.5,s.DARK),(-32.2,0,s.DARK),(-33.7,.9,s.RIM)],s.DARK)
    # Circular stationary lip. Its rolled light rim continues behind the moving face.
    levels=[(-30.0,13.0,s.DARK),(-32.2,13.0,s.DARK),(-33.65,12.45,s.RIM),
            (-33.9,11.75,s.RIM),(-33.9,10.65,s.DARK),(-33.15,10.4,s.SEAM)]
    s.disk_y(mesh,c,levels,s.SEAM,-1)


def moving_ear(mesh):
    # In carrier coordinates, far outside the fixed cheek. The pale casting
    # changes silhouette as the shroud pitches. Its wide heel returns *into*
    # the rear shoulder, leaving a visible air opening below it.
    heel = oval([(-20.8,4.1),(-16.9,3.5),(-13.3,7.2),(-13.5,11.3),
                 (-16.1,13.0),(-20.7,11.3),(-21.9,8.3)],1.0)
    plate(mesh,heel,[(-16.2,.8,s.DARK),(-21.,0,s.RIM),(-34.5,0,s.RIM),
                     (-37.5,.5,s.RIM)],s.RIM)
    arc = [(9.2*np.cos(t),9.2*np.sin(t)) for t in np.linspace(-1.86,1.04,23)]
    contour = np.array([*arc,(-8.,10.4),(-14.,13.9),(-19.4,14.1),
                        (-22.1,11.5),(-22.2,7.4),(-20.4,4.5),(-13.8,1.0),(-8.4,-4.4)])
    outline = oval(contour,1.3)
    c = np.zeros(2)
    plate(mesh,outline,[(-34.7,.6,s.DARK),(-35.4,0,s.RIM),(-38.0,0,s.WHITE),
                         (-39.6,1.15,s.WHITE)],s.WHITE,[s.ring2(5.35,48)+c])
    # Real recessed front face inside the boss; the narrow off-centre return
    # on the neck gives a separate highlight from the circular hub.
    s.disk_y(mesh,c,[(-39.6,5.35,s.RIM),(-39.25,4.93,s.RIM),
                     (-39.13,4.10,s.DARK),(-39.49,3.85,s.RIM),(-39.60,3.35,s.RIM)],s.RIM,-1)
    rib = oval([(-16.8,10.95),(-14.8,10.88),(-7.2,7.1),(-5.9,5.9),
                (-7.8,6.0),(-16.4,9.2)],.5)
    plate(mesh,rib,[(-39.50,0,s.WHITE),(-39.91,.13,s.RIM)],s.RIM)


def bvh(faces):
    points = np.asarray([tri[:,:3] for tri in faces]).reshape(-1,3)
    tris = np.arange(len(points)).reshape(-1,3)
    return BVHTree.FromPolygons(points.tolist(),tris.tolist(),all_triangles=True)


def posed(faces,deg):
    co,si=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
    rot=np.array([[co,0,-si],[0,1,0],[si,0,co]])
    return [tri[:,:3]@rot.T+[0,0,70.] for tri in faces]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows, assets, added = {},{},{}
    for key,previous,dress in ((ARM,'K01RoofTurret842R5',fixed_casting),
                               (UPPER,'K01RoofTurret842R3',moving_ear)):
        folder = TOOLS/previous/'model'
        row = json.loads((folder/'manifest.json').read_bytes())['parts'][key]
        orig = read_surface(s.source.batch_models(folder/row['fbx'],{key})[key],100.,np.zeros(3))
        assets[key] = orig.faces
        mesh = s.Part()
        mesh.faces = list(orig.faces)
        mesh.slots = [row['slots'][index] for index in orig.slots]
        dress(mesh)
        added[key] = mesh.faces[len(orig.faces):]
        counts = Counter(mesh.slots)
        mesh.slots = [row['slots'].index(k) for k in mesh.slots]
        name = HERE/row['fbx']
        result = s.export_surface(key,mesh,np.zeros(3),row['slots'],['UVMap','UV1'],name)
        vertices = s.source.batch_models(name,{key})[key]['V']*[100.,-100.,100.]
        axes = [vertices[(vertices@v).argmax()].round(6).tolist()
                for v in ((-.7,.5,.68),(.9,-.67,.38),(-.21,-.43,-.78))]
        rows[key] = dict(row,**result,sectionTriangles=dict(counts),orientationWitnessesLocalCm=axes)
    fixed=bvh(assets[ARM]+added[ARM])
    extra=bvh(added[ARM])
    # Sample both endpoints and the movement between them, reporting only new intersections.
    collisions={}
    for pitch in range(-6,49):
        n=len(fixed.overlap(bvh(posed(added[UPPER],pitch))))
        n+=len(extra.overlap(bvh(posed(assets[UPPER],pitch))))
        if n: collisions[pitch]=n
    joints=bvh(assets[UPPER]).overlap(bvh(added[UPPER]))
    fixed_joint=bvh(assets[ARM]).overlap(extra)
    stats=dict(angles=[-6,48],step=1,newCrossings=collisions,upperToShroud=len(joints),
               fixedToArm=len(fixed_joint),addedTriangles={k:len(v) for k,v in added.items()})
    print('ARTWORK',stats,flush=True)
    assert not collisions and joints and fixed_joint,stats
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=rows,sweep=stats),indent=2),encoding='utf8')


if __name__=='__main__':
    main()

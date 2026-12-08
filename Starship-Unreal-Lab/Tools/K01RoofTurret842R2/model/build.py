"""Form the broad cheek and keep the selected C assembly's original component frame."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842R1.model import build as prior

stock = prior.stock
KEY = prior.KEY
PARENT = 'd681e62580382bb809e1849307f7b58eefe8c6b7a950b7a392aa942a28ea4784'


def face_plane(x,z):
    return 34.8+.07*x+.275*(z-70.)


def machine_back(mesh):
    """The entire visible cheek stays on one plane. Relieve the rear/hidden side."""
    result = stock.Part()
    for source, mat in zip(mesh.faces, mesh.slots, strict=True):
        pieces = [source]
        for h in (17.,25.,33.,50.,62.):
            pieces = [part for poly in pieces for part in
                      prior.split(poly,np.array([0., h]),np.array([1., h]))
                      if part is not None and len(part) >= 3]
        for poly in pieces:
            poly = poly.copy()
            x,z = poly[:,0],poly[:,2]
            front=face_plane(x,z)
            # Clearance relief is on the hidden inner face. Carry the full
            # visible bevel and recessed cover through this as one thickness.
            inner_limit=23.35-np.maximum(0,32-z)*1.1
            back=np.minimum(front-2.0,np.maximum(front-11.5,inner_limit))
            depth=36.3-poly[:,1]
            poly[:,1]=front-np.minimum(depth,1.7)-np.maximum(depth-1.7,0.)*(front-back-1.7)/9.8
            for j in range(1,len(poly)-1):
                tri=poly[[0,j,j+1]].copy()
                tri[:,3:6]=prior.norm(np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3]))
                result.add(tri,mat)
    return result


def broad():
    # Wide heel, narrow sole reveal and broad waist, rising to the existing axle.
    flange = [(-63.9,-11.15),(-10.,-11.15),(-10.,-9.85),(-14.9,-8.25),
              (-17.0,-5.4),(-17.8,-2.2),(-17.3,1.8),(-10.2,21.),
              (-3.9,37.),(3.2,52.),(9.1,60.3),(14.,64.5)]
    crown = [(15.2*np.cos(a),70.+15.2*np.sin(a)) for a in
             np.deg2rad(np.linspace(-19.,134.,28))]
    back = [(-19.9,71.),(-40.,52.4),(-58.,35.7),(-67.2,27.0),(-70.9,22.2),
            (-72.,17.8),(-71.7,12.),(-69.3,3.8),(-64.2,-6.8),(-63.9,-8.5)]
    outline = np.asarray(flange+crown+back)
    lid = np.asarray([[-59.2,2.0],[-32.,2.0],[-28.3,4.6],[-18.3,24.0],
                      [-19.0,26.5],[-23.,27.2],[-37.1,23.8],[-53.4,17.5],
                      [-59.5,9.0],[-60.0,4.7]])
    inner, outer = 24.8, 36.3
    rows = [(stock.inset(outline,1.10),inner),(outline,inner+1.3),
            (outline,outer-1.7),(stock.inset(outline,1.48),outer)]
    mesh = stock.Part()
    if np.sum(outline[:,0]*np.roll(outline[:,1],-1)-outline[:,1]*np.roll(outline[:,0],-1)) < 0:
        raise ValueError("Expected CCW pressed cheek")
    # Orient faceted side strips with the actual edge normal, including the heel notch.
    for (qa,ya),(qb,yb) in zip(rows,rows[1:]):
        a,b = stock.xz(qa,ya),stock.xz(qb,yb)
        for i,(dx,dz) in enumerate(np.roll(outline,-1,axis=0)-outline):
            j = (i+1)%len(a)
            mesh.skin([a[i],a[j],b[j],b[i]],[dz,0,-dx],stock.OLIVE)
    stock.planar(mesh,[rows[0][0]],lambda p:stock.xz(p,inner),[0,-1,0],stock.OLIVE)
    assert stock.edge_clearance(lid,rows[-1][0])>2
    stock.planar(mesh,[rows[-1][0],lid],lambda p:stock.xz(p,outer),[0,1,0],stock.OLIVE)
    # Turn the panel perimeter into the real shallow reveal retained from C.
    inset_lid = [(lid,outer),(stock.inset(lid,.60),outer-.74),
                 (stock.inset(lid,1.10),outer-.74),(stock.inset(lid,1.55),outer-.23)]
    for (qa,ya),(qb,yb) in zip(inset_lid,inset_lid[1:]):
        a,b=stock.xz(qa,ya),stock.xz(qb,yb)
        for i in range(len(lid)):
            j=(i+1)%len(lid)
            mesh.skin([a[i],a[j],b[j],b[i]],[0,1,0],stock.SEAM)
    stock.planar(mesh,[inset_lid[-1][0]],lambda p:stock.xz(p,outer-.23),
                 [0,1,0],stock.OLIVE)
    for c in ([-54.6,7.8],[-24.5,20.7]):
        assert stock.edge_clearance([c],inset_lid[-1][0])>1.3
        stock.disk_y(mesh,np.array(c),[(outer-.23,1.,stock.OLIVE),
                     (outer-.1,.87,stock.DARK),(outer-.06,.62,stock.RIM)],stock.RIM)
    return machine_back(mesh)


def far():
    # The established foot remains on the cap. Carry the upper elbow forwards
    # so the short descending section can be seen from behind the olive cheek.
    mesh = prior.formed_cheek()
    out = stock.Part()
    knots = np.array([-11.15, 12., 24., 30., 57., 78.])
    for tri,mat in zip(mesh.faces,mesh.slots,strict=True):
        new = tri.copy()
        x,z = tri[:,0],tri[:,2]
        # Introduce the move progressively toward the formed corner, leaving
        # the top journal and its mating face untouched.
        new[:,0] += np.interp(z,knots,[0.,0.,6.,11.,11.,3.])*np.clip((x-3.)/29.,0.,1.)
        new[:,2] -= np.interp(z,knots,[0.,0.,1.,1.4,1.4,0.])*np.clip((x-3.)/29.,0.,1.)
        face = prior.norm(np.cross(new[1,:3]-new[0,:3],new[2,:3]-new[0,:3]))
        new[:,3:6] = face
        out.add(new,mat)
    return out


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parent = json.loads((prior.HERE/'manifest.json').read_bytes())['parts'][KEY]
    assert sha256((prior.HERE/parent['fbx']).read_bytes()).hexdigest()==PARENT
    arm = broad()
    far_arm = far()
    near_count = len(arm.faces)
    arm.faces.extend(far_arm.faces)
    arm.slots.extend(far_arm.slots)
    # These two circular axle covers stay concentric with the original fixed pivot.
    for sign,r,ys in [(1,12.8,(29.,37.1,38.1,39.,39.45)),
                      (-1,8.0,(-31.6,-32.1,-32.5,-33.,-33.35))]:
        stock.disk_y(arm,np.array([0,70]),[(y,r*factor,m) for y,factor,m in
                 zip(ys,(1.,1.,.93,.88,.86),(stock.SEAM,stock.SEAM,stock.METAL,
                     stock.RIM,stock.DARK))],stock.DARK,sign)
    counts = Counter(arm.slots)
    slots = parent['slots']
    arm.slots = [slots.index(s) for s in arm.slots]
    dest = HERE/parent['fbx']
    result = stock.export_surface(KEY,arm,np.zeros(3),slots,['UVMap','UV1'],dest)
    fbx = stock.source.batch_models(dest,{KEY})[KEY]
    verts = fbx['V']*[100.,-100.,100.]
    witnesses = [verts[(verts@d).argmax()].round(6).tolist()
                 for d in ([-.7,.5,.68],[.9,-.67,.38],[-.21,-.43,-.78])]
    row = dict(parent,**result,sectionTriangles=dict(counts),orientationWitnessesLocalCm=witnesses)
    assert len(stock.source.triangles(fbx))==row['triangles'] and fbx['slots']==slots
    manifest=dict(parts={KEY:row},baselineArmSHA256=PARENT,
                  broadTriangles=near_count,farTriangles=len(far_arm.faces),
                  units='UE component-local centimetres')
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(row['sha256'], row['triangles'], flush=True)


if __name__=='__main__':
    main()

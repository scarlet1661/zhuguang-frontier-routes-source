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


def transverse_form(mesh, sections):
    """Fold a continuous sheet across the hull; retain the bevel and reveal UVs."""
    knots, lateral, depth = np.asarray(sections, float).T
    result = stock.Part()
    for source, mat in zip(mesh.faces, mesh.slots, strict=True):
        pieces = [source]
        for h in knots[1:-1]:
            pieces = [part for poly in pieces for part in
                      prior.split(poly,np.array([0., h]),np.array([1., h]))
                      if part is not None and len(part) >= 3]
        for poly in pieces:
            poly = poly.copy()
            z = poly[:,2]
            interval = np.searchsorted(knots[1:-1], z.mean())
            width_shift = np.interp(z,knots,lateral)
            ray_shift = np.interp(z,knots,depth)
            poly[:,:3] += np.column_stack((-.54*ray_shift,width_shift,.5*ray_shift))
            n = poly[:,3:6].copy()
            slope_y = np.diff(lateral)[interval]/np.diff(knots)[interval]
            slope_d = np.diff(depth)[interval]/np.diff(knots)[interval]
            n[:,2] = (n[:,2]+.54*slope_d*n[:,0]-slope_y*n[:,1])/(1.+.5*slope_d)
            poly[:,3:6] = prior.norm(n)
            result.add(poly, mat)
    return result


def broad():
    # Wide heel, narrow sole reveal and broad waist, rising to the existing axle.
    flange = [(-64.0,-11.15),(-2.0,-11.15),(-2.0,-9.9),(-8.6,-8.0),
              (-12.2,-5.7),(-13.5,-1.8),(-13.1,2.8),(-5.3,27.0),
              (1.5,41.),(10.,55.7),(14.,63.5)]
    crown = [(15.2*np.cos(a),70.+15.2*np.sin(a)) for a in
             np.deg2rad(np.linspace(-19.,134.,28))]
    back = [(-22.,66.),(-43.5,47.),(-59.,30.8),(-66.7,18.8),
            (-68.3,13.9),(-68.2,8.6),(-65.9,.9),(-63.7,-6.6),(-64.,-8.5)]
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
    # Move the midsection along the roof eye's depth direction to clear the
    # moving decorative housing while retaining the selected wide silhouette.
    return transverse_form(mesh,[(-11.15,-32.,0.),(6.,-30.,0.),(17.,-13.,13.),
                      (25.,0.,23.),(27.,0.,22.3),(42.,0.,11.),
                      (50.,0.,5.1),(57.,0.,0.),(85.2,0.,0.)])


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
    for sign,r,ys in [(1,12.8,(35.85,37.1,38.1,39.,39.45)),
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

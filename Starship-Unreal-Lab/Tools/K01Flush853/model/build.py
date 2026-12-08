"""Seat the K-01 upper windshield surround in the roof skin, using the MAIN852 glazing."""
from pathlib import Path
import sys
import json
import numpy as np
import bpy
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Brow852.model import build as canopy, header
from K01Brow852 import lip
from K01Canopy851 import aperture
door=canopy.door
io=door.io
KEY=door.FORWARD
prior=TOOLS/'K01Brow852/model'
case=TOOLS.parent/'Automation/Evidence/K01Flush853'
def context():
    scene=lip.parts()
    support=aperture.tre([scene[k] for k in ('part_01838','part_02460','part_02462','part_02463')])
    rings,slots,side=header.sections(canopy,support)
    shell,row,uv,_=door.load_mesh(prior,KEY,np.zeros(3))
    frame=door.frame.Windshield()
    frame.formed_sweep(rings,slots,side)
    n=len(frame.mesh.faces)
    assert np.allclose(np.sort(np.asarray(shell.faces[-n:])[:,:,:3],axis=1),
                       np.sort(np.asarray(frame.mesh.faces)[:,:,:3],axis=1),atol=.006)
    del shell.faces[-n:],shell.slots[-n:]
    scene[KEY]=np.asarray(shell.faces)[:,:,:3]
    return scene,shell,row,uv,rings,slots,side

def surface_height(tree,x,y):
    hit=tree.ray_cast((x,y,340.),(0,0,-1),170.)[0]
    return hit.z if hit is not None else None


def main():
    scene,shell,row,uv,old_rings,slots,side=context()
    # Keep the actual MAIN852 painted roof as the broad face. The replacement
    # begins on its slope, just before the windshield opening.
    roof=aperture.tre([t for k,t in scene.items() if k not in aperture.pane and k!=KEY])
    glass=aperture.tre([scene[k] for k in aperture.pane])
    q0=old_rings[:,0,1]
    middle=np.flatnonzero(abs(q0)<280.)
    lo,hi=middle[0],middle[-1]+1
    # Down each jamb the path curls back inward. Keep those original rings
    # in their drawn order. Only the roof span is monotonic in ship Y.
    extra=np.arange(-270.,271.,3.)
    extra=extra[np.min(abs(extra[:,None]-q0[lo:hi]),axis=1)>.8]
    mid=np.sort(np.r_[q0[lo:hi],extra])
    interp=np.stack([np.stack([np.interp(mid,q0[lo:hi],old_rings[lo:hi,j,k]) for k in range(3)],axis=1) for j in range(18)],axis=1)
    qs=np.r_[q0[:lo],mid,q0[hi:]]
    rings=np.concatenate([old_rings[:lo],interp,old_rings[hi:]])
    assert np.array_equal(rings[:lo],old_rings[:lo]) and np.array_equal(rings[-(len(q0)-hi):],old_rings[hi:])
    steps=np.array([0.,0.,.035,.07,.10,.11,.12,.13,.14,.40,.54,.66,.77,.87,.94,.985,1.,0.])
    offsets=np.array([-.65,-.09,.08,.14,.17,.19,.2,.21,.22,.23,.24,.25,.26,.24,.17,.05,-.04,-1.35])
    for i,q in enumerate(qs):
        blend=np.interp(abs(q),[0.,244.,260.,275.],[1.,1.,.72,0.])
        if not blend:continue
        end=rings[i,15].copy()
        x_end,y=end[:2]
        width=24.
        x_start=x_end-width
        z_start=surface_height(roof,x_start,y)
        z_back=surface_height(roof,x_start-3.,y)
        assert z_start is not None and z_back is not None
        slope=(z_start-z_back)/3.
        pane_z=surface_height(glass,x_end,y)
        # At a mullion use the same bonded edge as on either side of it.
        z_end=end[2]-1.5
        if pane_z is not None:
            z_end=max(z_end,pane_z+.55)
        for j,t in enumerate(steps):
            x=x_start+width*t
            # Cubic blend leaves the host skin tangentially and turns down
            # toward the glass. At the rear the tiny buried edge feathers
            # into the white roof rather than drawing another dark joint.
            z=(2*t**3-3*t**2+1)*z_start+(t**3-2*t**2+t)*width*slope+(-2*t**3+3*t**2)*z_end+(t**3-t**2)*width*(-.82)
            host=surface_height(roof,x,y)
            if host is not None and j not in (0,17):
                z=max(z,host)
            target=np.array([x,y,z+offsets[j]])
            rings[i,j]+=blend*(target-rings[i,j])
    frame=door.frame.Windshield()
    top_slots=([door.frame.base.PAINT]*4+[door.frame.SEAL]*4+
               [door.frame.base.PAINT]*4+[door.frame.PRESS]*3+[door.frame.SEAL]*3)
    palettes=[top_slots if max(abs(a),abs(b))<=271 else slots for a,b in zip(qs,qs[1:])]
    frame.formed_sweep(rings,slots,side,span_slots=palettes)
    shell.faces.extend(frame.mesh.faces)
    shell.slots.extend(frame.mesh.slots)
    io.ORIGINS[KEY]=np.zeros(3)
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0]
    io.HERE=HERE
    part=io.register(KEY,shell,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=[0,0,0]))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:part}),indent=2),encoding='utf8')
    data=case/'review';data.mkdir(parents=True,exist_ok=True)
    curve=[]
    for y in [0.,105.,180.,205.,224.,242.]:
        idx=np.argmin(abs(qs-y))
        r=rings[idx]
        at=surface_height(roof,*r[1,:2])
        old=old_rings[np.argmin(abs(q0-y)),4]
        curve.append(dict(stationY=float(y),rearJointVerticalOffsetCm=float(r[1,2]-at),
                          formerRaisedEdgeCm=float(old[2]-surface_height(roof,*old[:2]))))
    (data/'fit.json').write_text(json.dumps(curve,indent=2),encoding='utf8')
    print('flush fit',curve)
if __name__=='__main__':main()

"""Independent display-only fit of three tank saddles on Beichen's north deck."""
import math
import os
import sys
from pathlib import Path

import numpy as np

from tank_lod647 import retained
from hangar646 import L, game, normal, out as hangar, probe, seed, validate, read, ref, sha, write

out=hangar.parent/'Tank647/feet'
asset='/Game/World428/Tanks647/SM_HubTankSupports'
scene=out.parent/'geometry/scene.npz'
materials=['/Game/Wayfarer/Materials/Instances/MI_mat_'+n for n in ('0237','0238')]
native=Path(__file__).with_name('tank_mesh647.py')


def heights(tri,point):
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    cross=lambda u,v:u[:,0]*v[:,1]-u[:,1]*v[:,0]
    den=cross(b-a,c-a)
    den[np.abs(den)<1e-9]=np.nan
    u=cross(point-a[:,:2],c-a)/den
    v=cross(b-a,point-a[:,:2])/den
    hit=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)
    return (a[:,2]+u*(b[:,2]-a[:,2])+v*(c[:,2]-a[:,2]))[hit]


def geometry():
    with np.load(scene) as s:
        tris=s['b_tris']/100
        labels=s['b_inst']
    tank=tris[labels=='outer_hub/reuse00']
    deck=tris[labels=='outer_hub/008']
    points=[];faces=[];slots=[];contacts=[]
    # Find the three elevated pole vertices directly in the placed low-detail mesh.
    poles=np.unique(tank.reshape(-1,3),axis=0)
    centres=poles[np.isclose(poles[:,2],3.85),:2]
    assert len(centres)==3
    def ring(center,r,t,width,depth,z):
        xy=[center+u*width*r/2+v*depth*t/2 for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        return [[*p,float(z(p) if callable(z) else z)] for p in xy]
    def prism(lower,upper,slot):
        start=len(points);points.extend(lower+upper)
        for a,b,c,d in [(3,2,1,0),(4,5,6,7),*((i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4))]:
            faces.extend([[start+a,start+b,start+c],[start+a,start+c,start+d]]);slots.extend([slot,slot])
    for center in centres:
        for angle in (30,150,270):
            theta=math.radians(angle);r=np.array([math.cos(theta),math.sin(theta)]);t=np.array([-r[1],r[0]])
            foot=center+r*7.35;top=center+r*6.15
            base=lambda xy:heights(deck,xy).max()
            z=base(foot)
            assert abs(z+2.05)<.001
            lower=ring(foot,r,t,2.65,2.55,base)
            assert max(abs(p[2]-z) for p in lower)<.001
            prism(lower,ring(foot,r,t,2.65,2.55,z+.42),0)
            bearing=lambda xy:heights(tank,xy).min()
            shoulder=bearing(top)-1.0
            prism(ring(foot,r,t,1.65,1.6,z+.40),ring(top,r,t,1.65,1.6,shoulder+.04),1)
            cap=ring(top,r,t,2.65,2.6,lambda xy:bearing(xy)+.16)
            prism(ring(top,r,t,1.68,1.64,shoulder),cap,0)
            contacts.append(dict(footSiteM=lower,bearingSiteM=cap,deckZ=z,bodyTopZ=shoulder))
    write(out/'geometry.json',dict(points=points,faces=faces,slots=slots,contacts=contacts,scene=ref(scene),
          asset=asset,materials=materials,tankPoleGapM=5.90))


def identity():
    return dict(base=ref(normal),seed=ref(seed),observer=ref(hangar/'build/build.json'),table=ref(out/'bundle/assembly.json'),
                mesh=ref(out/'asset.json'),overlay=ref(out/'bundle/files.json'))


def prepare():
    out.mkdir(exist_ok=True)
    geometry()
    game.guard.idle(game.host)
    with game.reserve('texture'):
        game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(native),
            *game.guard.FLAGS],game.host,'import',out,dict(os.environ,WF_TANK647=str(out),WAYFARER_COMMANDLET='1'))
    info=read(out/'asset.json');table=read(hangar/'bundle/assembly.json')
    assert info['counts']==[216,108] and info['collision']==False
    # Site-coordinate mesh; invert the renderer's WORLD04 import yaw.
    table['pieces'].append(dict(id='outer_hub/tank647/feet',site='outer_hub',asset=asset,forcedLod=1,scale=1,
        locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],zAxisUe=[0,0,1],boundsUeCm=info['bounds']))
    table['instances']=len(table['pieces'])
    game.bundle(out,Path(asset[6:]),'Tank647FootCook',assembly=table,extra_assets=['/Game/Inspection646/SM_W10_NeighbourHangar_Grey'])
    (out/'build').mkdir(exist_ok=True)
    for f in ('build.json',probe.EXE.name):
        retained(hangar/'build'/f,out/'build'/f)
    write(out/'inputs.json',identity())


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare()
    else:
        probe.capture(out,normal,identity,validate,'MAIN647-feet',bundle=out/'bundle',seed=seed,height=int(sys.argv[1]))

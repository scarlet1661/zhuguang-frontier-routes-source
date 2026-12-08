"""Model the selected single upholstered backrest and its folded shelf in K-01 ship cm."""
from math import cos, exp, pi, sin, sqrt
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sliding_fronts as mesh

OUT=mesh.STUDY/'bedside-wall-b'
LAB=mesh.LAB
CLOTH='mat_0017'
DARK='mat_0000'
SHELF='mat_0020'
CX,CZ=235.,127.
HW,HH,R=94.5,34.,7.2
SWATCH_CM=32.

def half_width(z):
    dz=max(0.,abs(z-CZ)-HH+R)
    return HW-R+sqrt(max(0.,R*R-dz*dz))

def seam_x(i,z):
    t=(z-93.)/68.
    return (203.5,266.5)[i]+(.34 if i==0 else -.29)*sin(pi*t)+.13*sin(2*pi*t)

def face(x,z):
    # Lumbar fullness falls toward the top. The darts compress one sheet of foam.
    xdist=max(0.,half_width(z)-abs(x-CX))
    zdist=max(0.,HH-abs(z-CZ))
    u=(x-CX)/HW
    turn=3.3*exp(-xdist/2.05)+3.1*exp(-zdist/2.15)
    lumbar=1.58*exp(-((z-113.)/14.)**2)*(1.-.22*u*u)
    shoulder=.48*(1.-u*u)-.95*(z-CZ)/68.
    relaxed=.11*sin(.083*x+.035*z)+.07*cos(.11*z-.039*x)
    darts=0.
    for i in range(2):
        d=x-seam_x(i,z)
        darts+=(1.15*exp(-(d/1.07)**2)+.49*exp(-(d/3.)**2))*(.42+.58*min(1.,zdist/7.))
    return -288.6+lumbar+shoulder+relaxed-turn-darts

def tube(part,path,radius,closed=False):
    loops=[]
    for i,p in enumerate(path):
        a=Vector(path[(i-1)%len(path) if closed else max(0,i-1)])
        b=Vector(path[(i+1)%len(path) if closed else min(len(path)-1,i+1)])
        tangent=(b-a).normalized()
        side=tangent.cross(Vector((0,1,0))).normalized()
        normal=side.cross(tangent).normalized()
        loops.append([tuple(Vector(p)+radius*(cos(k*pi/3)*normal+sin(k*pi/3)*side)) for k in range(6)])
    part.loft(loops,CLOTH,closed,not closed)

def cushion():
    part=mesh.Part('part_00153')
    xs=sorted(set([round(x,3) for x in np.linspace(-1.,1.,61)]+[
        round((center+dx-CX)/HW,5) for center in (203.5,266.5) for dx in (-3,-1.4,-.62,0,.62,1.4,3)]))
    zs=sorted(set([round(z,4) for z in np.linspace(93,161,29)]+[93.35,94.02,95.1,97.25,99.6,154.4,156.75,158.9,159.98,160.65]))
    grid=[]
    for z in zs:
        half=half_width(z)
        row=part.loop([(CX+u*half,face(CX+u*half,z),z) for u in xs])
        grid.append(row)
    for low,high in zip(grid,grid[1:]):
        for j in range(len(xs)-1):part.face([low[j],low[j+1],high[j+1],high[j]],CLOTH)
    edge=grid[0]+[row[-1] for row in grid[1:]]+grid[-1][-2::-1]+[row[0] for row in grid[-2:0:-1]]
    previous=edge
    for inset,y in ((-.26,-294.8),(0.,-297.),(.40,-301.8),(1.15,-304.95),(1.7,-305.65)):
        new=part.loop([(CX+(part.v[i][0]-CX)*(1.-inset/HW),y,CZ+(part.v[i][2]-CZ)*(1.-inset/HH)) for i in edge])
        for k in range(len(edge)):
            j=(k+1)%len(edge)
            part.face([previous[k],previous[j],new[j],new[k]],CLOTH)
        previous=new
    rear=part.loop([(CX,-305.65,CZ)])[0]
    for i,n in enumerate(previous):part.face([n,previous[(i+1)%len(previous)],rear],CLOTH)
    # A cloth welt follows the turn, and two lines of sewn thread sit in the darts.
    welt=[]
    for i in edge:
        x,_,z=part.v[i]
        x=CX+(x-CX)*(1.-1.15/HW);z=CZ+(z-CZ)*(1.-1.15/HH)
        # Rounded-rectangle ends share the same original X. Keep only distinct vertices.
        p=(x,face(x,z)+.015,z)
        if not welt or (Vector(p)-Vector(welt[-1])).length>.04:welt.append(p)
    tube(part,welt,.21,True)
    for i in range(2):
        for z in np.arange(96.5,157.5,.88):
            coords=[]
            for t in (0.,.5,1.):
                zt=float(z+.52*t)
                x=seam_x(i,zt)+.56
                coords.append((x,face(x,zt)+.08*sin(pi*t),zt))
            tube(part,coords,.058)
    obj=part.object()
    for poly in obj.data.polygons:poly.use_smooth=True
    # Physical tile size is independent of the span of the new combined mesh.
    for uv in obj.data.uv_layers[0].data:uv.uv*=100./SWATCH_CM
    return obj

def mounts():
    top=mesh.Part('part_00152');bottom=mesh.Part('part_00154')
    for p,z0 in ((top,148.5),(bottom,101.5)):
        # Recessed rail anchored to the wall, with two rubber stand-offs touching the back.
        yz=[(-309.48,z0-1.65),(-309.48,z0+1.6),(-307.85,z0+1.6),(-307.85,z0+.9),
            (-308.75,z0+.9),(-308.75,z0-1.),(-307.25,z0-1.),(-307.25,z0-1.65)]
        p.loft([[(x,y,z) for y,z in yz] for x in (151.5,318.5)],DARK,False,True)
        for x in (162.7,306.8):
            p.box(x-3.,x+3.,-308.85,-305.64,z0-1.,z0+1.,CLOTH)
    return top.object(),bottom.object()

def shelf():
    p=mesh.Part('part_00155')
    # Bent tray section. The narrow under-return gives the lip real thickness in side view.
    yz=[(-308.4,186.02),(-265.1,186.02),(-264.22,185.83),(-263.6,185.25),
        (-263.52,184.52),(-263.52,182.95),(-263.87,182.49),(-265.65,182.49),
        (-265.65,182.94),(-264.13,182.94),(-264.04,184.56),(-264.48,185.29),
        (-265.16,185.47),(-308.4,185.47)]
    p.loft([[(x,y,z) for y,z in yz] for x in (180.55,315.45)],SHELF,False,True)
    # Book liner and two pressed shelf brackets. The lower edge clears the padded back.
    p.box(184.,312.,-306.35,-265.55,186.04,186.69,DARK)
    for x in (185.8,310.2):
        profile=[(-308.38,185.47),(-308.38,180.0),(-305.65,180.0),(-277.3,183.72),(-270.15,185.10),(-270.15,185.47)]
        p.loft([[(a,y,z) for y,z in profile] for a in (x-.38,x+.38)],SHELF,False,True)
        p.box(x-1.5,x+1.5,-308.48,-307.8,180.,185.45,SHELF)
    return p.object()

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    OUT.mkdir(exist_ok=True,parents=True)
    objects=[cushion(),*mounts(),shelf()]
    # The original six fine strips stay inside the foam, including the ends at oblique angles.
    covers=[]
    for n in range(1301,1307):
        row=mesh.rows[f'part_{n:05}'];lo,hi=row['boundsMin'],row['boundsMax']
        covers.append(min(face(x,z)-hi[1] for x in np.linspace(lo[0],hi[0],41) for z in np.linspace(lo[2],hi[2],5)))
    assert min(covers)>1.0,covers
    scene=OUT/'K01-Bedside-Continuous-B.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT=OUT
    assets=mesh.export(objects)
    assets['part_00153']['bindings']={CLOTH:'/Game/Wayfarer/BunkWall783/M_K01_WovenBolster'}
    data=dict(design='B',blendSha256=mesh.digest(scene),assets=assets,tileCm=SWATCH_CM,
              widthCm=189,heightCm=68,sewnDarts=2,existingStripCoverCm=covers,
              shelfSupportTopCm=186.69)
    (OUT/'geometry.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print('Bedside B',[(n,v['triangles']) for n,v in assets.items()],min(covers))

if __name__=='__main__':main()

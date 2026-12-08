"""K-01 option C. Four independent display meshes, in their original T2 component frames.

Author in UE local centimetres. +Y is the near cheek in the 841 roof-service camera.
The two parallel tubes and their sockets remain in the stock fifth component.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
LAB=TOOLS.parent
sys.path[:0]=[str(TOOLS/'Exterior748'),str(TOOLS/'K01LowRidgeA1')]
from model import Surface, export_surface, source
from check_mesh import Roof

MATERIALS={name:'/Game/K01ShellMatch830/Materials/MI_K01_'+name
           for name in ('Sage','Ivory','Graphite','SkirtMetal','FootSteel','VentWell')}
OLIVE,WHITE,DARK,RIM,METAL,SEAM=MATERIALS.keys()
TAU=2*np.pi


class Part(Surface):
    def skin(self,points,out,mat):
        start=len(self.faces)
        self.facet(points,out)
        self.slots[start:]=[mat]*(len(self.faces)-start)


def inside(p,loop):
    x,y=p
    a=loop
    b=np.roll(a,-1,axis=0)
    crossed=(a[:,1]>y)!=(b[:,1]>y)
    return np.count_nonzero(x < a[crossed,0]+(y-a[crossed,1])*
                            (b[crossed,0]-a[crossed,0])/(b[crossed,1]-a[crossed,1]))%2


def planar(mesh,loops,space,out,mat):
    # CDT gives clean closed inner boundaries for the inset lid and twin sockets.
    loops=[np.asarray(q,float) for q in loops]
    vertices=[]
    edges=[]
    for loop in loops:
        start=len(vertices)
        vertices.extend(Vector(v) for v in loop)
        edges.extend((start+i,start+(i+1)%len(loop)) for i in range(len(loop)))
    coords,_,faces,*_=delaunay_2d_cdt(vertices,edges,[],0,1.e-6)
    for face in faces:
        q=np.asarray([tuple(coords[i]) for i in face])
        c=q.mean(axis=0)
        if inside(c,loops[0]) and not any(inside(c,h) for h in loops[1:]):
            mesh.skin(space(q),out,mat)


def strip(mesh,a,b,mat,interior=None):
    center=np.vstack((a,b)).mean(0) if interior is None else np.asarray(interior)
    for j in range(len(a)):
        k=(j+1)%len(a)
        quad=np.array([a[j],a[k],b[k],b[j]])
        mesh.skin(quad,quad.mean(0)-center,mat)


def inset(p,w):
    # Parallel polygon offset. Outline may be CW or CCW.
    p=np.asarray(p,float)
    prev=p-np.roll(p,1,axis=0)
    prev/=np.linalg.norm(prev,axis=1)[:,None]
    normal=np.stack((-prev[:,1],prev[:,0]),axis=1)
    area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
    normal*=np.sign(area)
    after=np.roll(normal,-1,axis=0)
    return p+w*(normal+after)/(1+(normal*after).sum(1))[:,None]


def xz(q,y):
    q=np.asarray(q)
    return np.column_stack((q[:,0],np.full(len(q),y),q[:,1]))


def edge_clearance(points,polygon):
    loop=np.asarray(polygon)
    a,b=loop,np.roll(loop,-1,axis=0)
    edge=b-a
    result=[]
    for p in points:
        f=np.clip(((p-a)*edge).sum(1)/(edge*edge).sum(1),0,1)
        dist=np.linalg.norm((a+f[:,None]*edge)-p,axis=1).min()
        result.append(float(dist) if inside(p,loop) else -float(dist))
    return min(result)


def yz(q,x):
    q=np.asarray(q)
    return np.column_stack((np.full(len(q),x),q[:,0],q[:,1]))


def ring2(r,n=56,phase=0):
    t=np.arange(n)*TAU/n+phase
    return np.column_stack((r*np.cos(t),r*np.sin(t)))


def disk_y(mesh,c,levels,material,side=1):
    # Visible centre cap with a narrow broken highlight along the turned edge.
    regs=[xz(ring2(r)+c,y) for y,r,_ in levels]
    for i,(a,b) in enumerate(zip(regs,regs[1:])):
        t=levels[i+1][2]
        for j in range(len(a)):
            k=(j+1)%len(a)
            quad=[a[j],a[k],b[k],b[j]]
            radial=np.asarray(quad).mean(0)-[c[0],np.asarray(quad)[:,1].mean(),c[1]]
            mesh.skin(quad,radial+[0,side*.1,0],t)
    planar(mesh,[ring2(levels[-1][1])+c],lambda q:xz(q,levels[-1][0]),[0,side,0],material)


def plinth_outline(radius,octagonal=False):
    t=np.arange(96)*TAU/96
    # A very soft octagon: its broad facets echo the shoulder caps.
    sec=(t+np.pi/8)%(np.pi/4)-np.pi/8
    r=radius*((.32+.68*np.cos(np.pi/8)/np.cos(sec)) if octagonal else 1)
    return np.column_stack((r*np.cos(t),r*np.sin(t)))


def horizon(q,z):
    return np.column_stack((q,np.broadcast_to(z,len(q))))


def top(mesh,xyz,mat,up=True):
    center=xyz.mean(0)
    for a,b in zip(xyz,np.roll(xyz,-1,axis=0)):
        mesh.skin([center,a,b],[0,0,1 if up else -1],mat)


def base(roof):
    mesh=Part()
    # The fixed skirt covers the variable crown gap. Every point along its foot
    # is sampled on the native 840r1 skin, including the underside closure.
    levels=[]
    for r,d,mat in [(83.8,-.80,DARK),(84.7,.26,DARK),(85.1,1.1,DARK),
                    (85.4,2.35,DARK),(85.15,3.,DARK)]:
        q=plinth_outline(r)
        height=np.array([roof.hit(x-300,y)-373 for x,y in q])
        levels.append((horizon(q,height+d),mat))
    for r,z,mat in [(83.4,4.6,DARK),(82.8,5.6,RIM),(81.3,6.5,RIM),
                    (78.2,7.8,RIM),(75.7,8.35,RIM),(74.8,8.45,SEAM),
                    (71.2,8.45,SEAM)]:
        levels.append((horizon(plinth_outline(r),z),mat))
    for (a,_),(b,mat) in zip(levels,levels[1:]):
        strip(mesh,a,b,mat,[0,0,-35])
    top(mesh,levels[0][0],DARK,False)
    top(mesh,levels[-1][0],SEAM)
    return mesh


def yaw():
    mesh=Part()
    profile=[(71.0,-1.18,DARK,False),(72.6,-.65,DARK,False),
             (73.8,.5,DARK,False),(74.4,2.0,RIM,False),
             (74.2,3.0,RIM,False),(73.0,4.4,RIM,True),
             (71.4,7.2,WHITE,True),(70.6,8.6,WHITE,True),
             (70.,9.1,WHITE,True),(69.,9.55,WHITE,True)]
    levels=[(horizon(plinth_outline(r,o),z),mat) for r,z,mat,o in profile]
    for (a,_),(b,m) in zip(levels,levels[1:]):
        strip(mesh,a,b,m,[0,0,-2])
    top(mesh,levels[0][0],DARK,False)
    top(mesh,levels[-1][0],WHITE)
    return mesh


def cheek(mesh,q,near,far,mat,hatch=None):
    q=np.array(q,float)
    direction=np.sign(near-far)
    rows=[(inset(q,1.15),far),(q,far+direction*1.25),
          (q,near-direction*1.65),(inset(q,1.45),near)]
    shell=[xz(row,y) for row,y in rows]
    for a,b in zip(shell,shell[1:]):
        strip(mesh,a,b,mat)
    planar(mesh,[rows[0][0]],lambda p:xz(p,far),[0,-direction,0],mat)
    contours=[rows[-1][0]]
    if hatch is not None:
        # Include each aperture edge, since its near corner borders the
        # outward bevel of the leaning arm. Nothing may cut the bevel.
        samples=[p*(1-t)+q*t for p,q in zip(hatch,np.roll(hatch,-1,axis=0))
                 for t in np.linspace(0,1,17)]
        assert edge_clearance(samples,contours[0]) >= 2.5
        contours.append(hatch)
    planar(mesh,contours,lambda p:xz(p,near),[0,direction,0],mat)
    if hatch is not None:
        # A real shallow reveal, with the removable panel face below the cheek.
        for a,b,p,d in [(hatch,inset(hatch,.55),near,near-.72),
                        (inset(hatch,.55),inset(hatch,1.02),near-.72,near-.72),
                        (inset(hatch,1.02),inset(hatch,1.48),near-.72,near-.23)]:
            sa,sb=xz(a,p),xz(b,d)
            for j in range(len(a)):
                k=(j+1)%len(a)
                mesh.skin([sa[j],sa[k],sb[k],sb[j]],[0,1,0],SEAM)
        panel=inset(hatch,1.48)
        planar(mesh,[panel],lambda p:xz(p,near-.23),[0,1,0],mat)
        for c in [[-41.,1.],[-29.,12.]]:
            assert edge_clearance([c],panel)>=2.25
            disk_y(mesh,np.array(c),[(near-.23,1.0,mat),(near-.10,.87,DARK),
                                       (near-.06,.62,RIM)],RIM)


def arm():
    mesh=Part()
    # Profile in X,Z local to the arm flange. Its rearward foot and forwards
    # leaning spine make a clear diagonal from the roof-service/boarding side.
    arc=[(14*np.cos(t),70+14*np.sin(t)) for t in np.deg2rad(np.linspace(5,135,20))]
    broad=[(-57,-11.15),(-16,-11.15),(-16,-9.6),(-23,-7.),(-24.5,-4.0),
           (-24.2,-.4),(-9,38),(4.8,55.5),(12.2,61.5),*arc,
           (-36.,44.),(-52.5,19.),(-54.8,13.),(-54.8,-3.5),(-55.6,-7.1),(-57.,-9.)]
    hatch=np.asarray([[-48.,-3.8],[-33.,-3.8],[-30.8,-1.8],[-22.,17.1],
                      [-23.1,18.8],[-33.8,17.],[-43.,12.],[-48.3,3.2]])
    cheek(mesh,broad,36.3,24.8,OLIVE,hatch)
    # Far cheek is an offset return pressing. It shows through the opening.
    light=[(22,-11.15),(43,-11.15),(43,-9.2),(36.5,-6.3),(34.8,-1.8),
           (34.5,10.7),(32.8,13.8),(10.6,34.1),(7.8,39.6),(7.8,70),
           *[(8*np.cos(t),70+8*np.sin(t)) for t in np.deg2rad(np.linspace(15,180,13))],
           (-8.,35.7),(-6.4,30.3),(19.0,6.0),(21.7,1.7)]
    cheek(mesh,light,-32.0,-24.8,DARK)
    for sign,r,ys in [(1,12.8,(35.85,37.1,38.1,39.,39.45)),
                      (-1,8.0,(-31.6,-32.1,-32.5,-33.,-33.35))]:
        disk_y(mesh,np.array([0,70]),[(y,r*factor,m) for y,factor,m in
               zip(ys,(1.,1.,.93,.88,.86),(SEAM,SEAM,METAL,RIM,DARK))],DARK,sign)
    return mesh


def carrier():
    mesh=Part()
    # A narrow folded, split shroud. Facets converge towards the tail and
    # towards the two real tube sockets at the nose.
    def section(w,zlo,zhi,haunch):
        return np.array([[-w+3,zlo],[w-3,zlo],[w,zlo+3.],[w,zhi-haunch],
                         [w-haunch,zhi],[-w+haunch,zhi],[-w,zhi-haunch],[-w,zlo+3.]])
    sections=[(-39,section(14,-6.7,9.,4.2)),(-35.8,section(18.,-11.,13.,5.)),
              (-24.,section(21.,-13.3,18.,7.6)),(-19.,section(21.4,-13.3,19.2,7.5)),
              (11.4,section(21.4,-12.5,17.6,7.5)),(15.0,section(21.,-12.5,16.9,6.)),
              (15.45,section(20.5,-11.9,16.28,5.9)),(16.25,section(20.5,-11.9,16.28,5.9)),
              (17.0,section(21.,-12.5,16.9,6.0)),(30.,section(20.6,-11.8,14.3,4.8)),
              (34.2,section(18.6,-10.0,11.2,3.5))]
    for i,((x,q),(y,r)) in enumerate(zip(sections,sections[1:])):
        a,b=yz(q,x),yz(r,y)
        for j in range(8):
            k=(j+1)%8
            quad=np.array([a[j],a[k],b[k],b[j]])
            out=quad.mean(0)-[quad[:,0].mean(),0,0]
            mesh.skin(quad,out,SEAM if i in (5,6) else RIM if j in (0,1,7) else WHITE)
    x,q=sections[0]
    planar(mesh,[q],lambda v:yz(v,x),[-1,0,0],WHITE)
    x,q=sections[-1]
    socket_centers=[np.array([v,0.0]) for v in (-9.5,9.5)]
    holes=[ring2(6.56)+c for c in socket_centers]
    planar(mesh,[q,*holes],lambda v:yz(v,x),[1,0,0],DARK)
    for c in socket_centers:
        rows=[(34.14,8.15),(36.65,8.15),(37.35,7.66),(37.35,6.75),(36.95,6.56),(34.18,6.56)]
        for j,((left,r0),(right,r1)) in enumerate(zip(rows,rows[1:])):
            a,b=yz(ring2(r0)+c,left),yz(ring2(r1)+c,right)
            for h in range(len(a)):
                k=(h+1)%len(a);quad=np.array([a[h],a[k],b[k],b[h]])
                n=quad.mean(0)-[quad[:,0].mean(),*c]
                n=-n if j>=3 else n
                if abs(right-left)<.01:n=np.array([1,0,0])
                mesh.skin(quad,n,RIM if j<2 else DARK)
    for sign in (-1,1):
        disk_y(mesh,np.array([0,0]),[(sign*21.15,7.2,DARK),(sign*24.95,7.2,DARK)],DARK,sign)
    return mesh


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roof_path=TOOLS/'K01Roof840r1/model'
    spec=json.loads((roof_path/'manifest.json').read_bytes())['parts']['part_02484']
    roof_source=roof_path/spec['fbx']
    assert sha256(roof_source.read_bytes()).hexdigest()==spec['sha256']
    r=Roof(source.batch_models(roof_source,{'part_02484'})['part_02484'],spec['pivot'])
    parts={}
    old=json.loads((HERE/'manifest.json').read_bytes())['parts'] if '--arm-only' in sys.argv else {}
    for name,z,mesh in [('base_T2',373,base(r)),('yaw',382.5,yaw()),('arm',403,arm()),('carrier',473,carrier())]:
        key='SM_K01Def_'+name
        if old and name!='arm':
            row=old[key]
            assert sha256((HERE/row['fbx']).read_bytes()).hexdigest()==row['sha256']
            parts[key]=row
            continue
        slots=list(dict.fromkeys(mesh.slots))
        counts=Counter(mesh.slots)
        mesh.slots=[slots.index(name) for name in mesh.slots]
        dest=HERE/(key+'.fbx')
        row=export_surface(key,mesh,np.zeros(3),slots,['UVMap','UV1'],dest)
        m=source.batch_models(dest,{key})[key]
        local=m['V']*np.array([100.,-100.,100.])
        witnesses=[local[(local@d).argmax()].round(6).tolist() for d in ([-.7,.5,.68],[.9,-.67,.38],[-.21,-.43,-.78])]
        assert slots==m['slots'] and len(m['UV'])==2 and len(source.triangles(m))==len(mesh.faces)
        row.update(fbx=dest.name,asset='/Game/Turret250/Meshes/'+key,part=key,
                   slotAssets={s:MATERIALS[s] for s in slots},sectionTriangles=dict(counts),
                   orientationWitnessesLocalCm=witnesses,uvChannels=2,pivot=[-300,0,z],
                   pivotCm=[-300,0,z],sourcePivotCm=[-300,0,z])
        parts[key]=row
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts,roofSHA256=spec['sha256'],
        barrels='/Game/Turret251/Meshes/SM_K01Def_barrels',units='component-local UE centimetres'),indent=2),encoding='utf8')
    print({k:r['triangles'] for k,r in parts.items()})


if __name__=='__main__':
    main()

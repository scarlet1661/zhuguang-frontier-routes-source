"""K-01 C revision, using the fixed roof-camera traces to lay out the visible casting and base."""
from collections import Counter
from pathlib import Path
import json
import sys
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842R2.model import build as last
from model import norm
from mathutils import Vector
from mathutils.geometry import convex_hull_2d, delaunay_2d_cdt

s = last.stock
DECK = -13.8  # all design heights in the arm component's centimetres
SOLE = DECK - .2
CAM = np.array([-646., 1151., 598.])
pitch, yaw = np.deg2rad([-25.217077, -43.208224])
FW = np.array([np.cos(yaw)*np.cos(pitch), np.sin(yaw)*np.cos(pitch), np.sin(pitch)])
RIGHT = np.array([-np.sin(yaw), np.cos(yaw), 0.])
UP = np.cross(FW, RIGHT)
LENS = 960/np.tan(np.deg2rad(47/2))
FACE_NORMAL = np.array([.043, 1., -.24])
FACE_OFFSET = 11.5 + .24*14.


def onto(pixels, normal, offset):
    uv = np.atleast_2d(pixels)
    rays = FW + ((uv[:, 0:1]-890)*RIGHT - (uv[:, 1:2]-280)*UP)/LENS
    return CAM + rays*((offset-CAM@normal)/(rays@normal))[:,None]


def face_y(q):
    return FACE_OFFSET - .043*q[:,0] + .24*q[:,1]


def smooth_polygon(points, trim):
    # True arcs between the straight edges of the top plate.
    points = np.asarray(points)
    arcs = []
    for prev, p, after in zip(np.roll(points,1,axis=0), points, np.roll(points,-1,axis=0)):
        offset = min(trim, .25*np.linalg.norm(prev-p), .25*np.linalg.norm(after-p))
        left,right = p+norm(prev-p)*offset,p+norm(after-p)*offset
        for t in np.linspace(0,1,7):
            arcs.append((1-t)**2*left+2*(1-t)*t*p+t*t*right)
    return np.asarray(arcs)


def outline():
    # Read the front facets at their actual height. Mirror them about the existing yaw pivot.
    uv = [(165,351),(228,361),(305,357.7),(369.5,332),(387,316),(393,298),(389,288)]
    q = onto(uv,np.array([0.,0.,1.]),DECK)[:,:2]
    q = np.vstack([q,-q,[-78.8,8.5],[78.8,-8.5],[-77.2,20.],[77.2,-20.]])
    hull=q[list(convex_hull_2d([Vector(p) for p in q]))]
    if np.sum(hull[:,0]*np.roll(hull[:,1],-1)-hull[:,1]*np.roll(hull[:,0],-1)) < 0:
        hull=hull[::-1]
    return smooth_polygon(hull, 3.8)


def platform(roof):
    q=outline()
    fixed=s.Part()
    # Keep the entire metal chamfer on the fixed conforming shoe. Only the
    # thin ivory cover and the hidden circular bearing turn above its gasket.
    bottom=[]
    for scale,delta in ((1.048,-.65),(1.061,.35)):
        xy=q*scale
        bottom.append(s.horizon(xy,[roof.hit(x-300,y)-373+delta for x,y in xy]))
    fixed_profile=[(1.068,1.25,s.SEAM),(1.066,2.05,s.DARK),(1.056,2.6,s.DARK),
                   (1.055,2.95,'DoorReturn'),(1.052,3.8,'DoorReturn'),
                   (1.019,12.1,'DoorReturn'),(1.015,12.55,s.RIM),
                   (1.010,12.8,'DoorReturn'),(.993,12.82,s.DARK)]
    for scale,z,_ in fixed_profile:
        bottom.append(s.horizon(q*scale,z))
    for a,b,mat in zip(bottom,bottom[1:],[s.SEAM]+[m for _,_,m in fixed_profile]):
        s.strip(fixed,a,b,mat,[0,0,-40])
    s.top(fixed,bottom[0],s.DARK,False)
    s.top(fixed,bottom[-1],s.SEAM)
    # Dark skirt, broad sloped metal perimeter, fine shadow at the lid, ivory deck.
    deck=s.Part()
    ztop=DECK+20.5
    levels=[(.89,2.9,s.DARK),(.89,3.65,s.DARK),(.994,3.65,s.DARK),
            (1.,3.95,s.RIM),(1.002,4.5,s.WHITE),(.999,6.05,s.WHITE),(.992,ztop,s.WHITE)]
    rings=[s.horizon(q*scale,z) for scale,z,_ in levels]
    for a,b,(_,_,mat) in zip(rings,rings[1:],levels[1:]):
        s.strip(deck,a,b,mat,[0,0,-24])
    s.top(deck,rings[0],s.DARK,False)
    holes=[]
    for px in ((190,347),(370,323),(351,279),(217,281)):
        pos=onto(px,np.array([0.,0.,1.]),DECK)[0,:2]
        hole=s.ring2(2.55,24)+pos
        if s.edge_clearance(hole,q*.992)<.8: continue
        holes.append(hole)
        lips=[s.horizon(s.ring2(radius,24)+pos,ztop+h) for radius,h in
              ((2.55,0.),(2.2,-.34),(1.72,-.75),(1.31,-.53))]
        for a,b,mat in zip(lips,lips[1:],(s.RIM,s.DARK,s.RIM)):
            for i in range(24):
                j=(i+1)%24
                deck.skin([a[i],a[j],b[j],b[i]],[0,0,1],mat)
        s.top(deck,lips[-1],s.RIM)
    s.planar(deck,[q*.992,*holes],lambda p:s.horizon(p,ztop),[0,0,1],s.WHITE)
    return fixed,deck


def broad():
    # Manual trace of the near face, including its flanged heel and rounded
    # head. The exposed thickness on its left is a separate return surface.
    uv=[(170,354),(246,324),(243.5,322),(241,318),(238.7,312),(237.3,306),
        (237.3,298),(238.5,291),(242,282),(251,259),(265,229),(275,214),
        (280.9,207),(282.8,199),(281,191),(276,185),(271,181.5),(264,180.8),
        (257,182),(252,184.5),(247,189.5),(241,198),(227,218),(185,277),
        (166.5,303.5),(162.5,310.7),(160.7,316),(160.7,323.8),(161.5,331.5),
        (164.2,338.8),(167.8,345.5)]
    q=onto(uv,FACE_NORMAL,FACE_OFFSET)[:,[0,2]]
    q[:2,1]=SOLE
    # Sink the cover face into the parent plate.
    lid=onto([(179,317),(211,307.8),(216,302),(230.8,278.6),(232,274),
              (230.5,269.5),(228,268.4),(224.5,268.8),(196.2,277.2),
              (192.8,280),(179.6,298.3),(177,302.4)],FACE_NORMAL,FACE_OFFSET)[:,[0,2]]
    mesh=s.Part()
    def wrap(flat,offset):
        x,z=flat.T; y=face_y(flat)+offset
        return np.column_stack((x,y,z))
    # Local relief faces towards the casing. The outside and its inset lid
    # remain one uninterrupted plane under raking light.
    def inner(flat, bevel=0.):
        x,z=flat.T
        outside=face_y(flat)
        limit=np.minimum(22.9, 22.9-1.0*np.maximum(0.,36.-z))
        # The thick rearward edge is outside the upper shroud's footprint.
        # Relieve only its concealed portion adjacent to the joint.
        radial=np.hypot(np.minimum(x,0.),z-70.)
        w=np.clip((51.-radial)/12.,0,1)
        w=w*w*(3.-2.*w)
        uncut=outside-21.8
        inside=np.minimum(outside-2.3,uncut+w*np.maximum(0.,limit-uncut))
        # When thinning the hidden shoulder, keep the long outside edge on
        # the intended sightline. Squeezing in Y alone cuts a notch in it.
        nominal=np.column_stack((x,uncut+bevel,z))
        fraction=(inside-uncut)/(CAM[1]-nominal[:,1])
        return nominal+(CAM-nominal)*fraction[:,None]
    aq=s.inset(q,1.)
    # Sample both outlines at identical edge parameters, preserving the curved
    # rear relief all the way to the side wall.
    pieces=[max(1,int(np.ceil(np.linalg.norm(d)/5.))) for d in np.roll(q,-1,axis=0)-q]
    def resample(loop):
        return np.asarray([a+(b-a)*t for a,b,n in zip(loop,np.roll(loop,-1,axis=0),pieces)
                           for t in np.arange(n)/n])
    q,aq=resample(q),resample(aq)
    faces=[inner(aq),inner(q,1.1),wrap(q,-1.4),wrap(aq,0.)]
    winding=np.sign(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))
    edges=np.roll(q,-1,axis=0)-q
    edge_normals=norm(winding*np.column_stack((edges[:,1],np.zeros(len(q)),-edges[:,0])))
    for band,(a,b) in enumerate(zip(faces,faces[1:])):
        for i,n in enumerate(edge_normals):
            j=(i+1)%len(q)
            # Weight normals along the length of the casting. The concealed
            # cutaway tapers in thickness and must not break its long rolled edge.
            def edge_light(adjacent):
                smooth=norm(n+adjacent) if n@adjacent>.86 else n
                return norm(smooth+np.array([0.,(-.76,0.,.76)[band],0.]))
            ni,nj=edge_light(edge_normals[i-1]),edge_light(edge_normals[j])
            verts=np.array([a[i],a[j],b[j],b[i]])
            tex=verts[:,[0,2]]/70.
            mesh.add(np.column_stack((verts,[ni,nj,nj,ni],tex,tex)),s.OLIVE)
    grid=[np.array([x,z]) for x in np.arange(-95.,19.,4.) for z in np.arange(-13.,90.,4.)
          if s.inside((x,z),aq)]
    points=[Vector(v) for v in [*aq,*grid]]
    coords,_,back_faces,*_=delaunay_2d_cdt(points,[(i,(i+1)%len(aq)) for i in range(len(aq))],[],0,1.e-6)
    for face in back_faces:
        t=np.asarray([tuple(coords[i]) for i in face])
        if not s.inside(t.mean(0),aq): continue
        dx=inner(t+[.02,0])-inner(t-[.02,0])
        dz=inner(t+[0,.02])-inner(t-[0,.02])
        n=norm(np.cross(dx,dz))
        mesh.add(np.column_stack((inner(t),n,t/70.,t/70.)),s.OLIVE)
    s.planar(mesh,[aq,lid],lambda t:wrap(t,0),FACE_NORMAL,s.OLIVE)
    steps=[(lid,0.),(s.inset(lid,.43),-.55),(s.inset(lid,.8),-.55),(s.inset(lid,1.16),-.18)]
    for (p,d),(v,e) in zip(steps,steps[1:]):
        a,b=wrap(p,d),wrap(v,e)
        for i in range(len(p)):
            j=(i+1)%len(p);mesh.skin([a[i],a[j],b[j],b[i]],FACE_NORMAL,s.SEAM)
    s.planar(mesh,[steps[-1][0]],lambda t:wrap(t,-.18),FACE_NORMAL,s.OLIVE)
    # Inspection cap on the outside of the stationary cheek. The retained
    # interior shaft is concentric with the original moving presentation.
    hub=onto((264,205.5),FACE_NORMAL,FACE_OFFSET+2.8)[0,[0,2]]
    def countersunk_disc(pos,profile,face_mat):
        rings=[wrap(s.ring2(rad)+pos,d) for rad,d,_ in profile]
        for a,b,(_,_,mat) in zip(rings,rings[1:],profile[1:]):
            for i in range(len(a)):
                j=(i+1)%len(a);quad=np.array([a[i],a[j],b[j],b[i]])
                radial=(quad[:,[0,2]].mean(0)-pos)
                mesh.skin(quad,[radial[0],1.,radial[1]],mat)
        s.planar(mesh,[s.ring2(profile[-1][0])+pos],lambda t:wrap(t,profile[-1][1]),FACE_NORMAL,face_mat)
    countersunk_disc(hub,[(14.6,-.22,s.DARK),(14.6,.65,s.SEAM),(14.0,1.45,s.METAL),
                          (13.1,2.6,s.RIM),(12.65,2.82,s.RIM)],s.DARK)
    for pixel in ((183,311.5),(225.5,274.3)):
        pos=onto(pixel,FACE_NORMAL,FACE_OFFSET-.18)[0,[0,2]]
        countersunk_disc(pos,[(.93,-.22,s.OLIVE),(.88,-.1,s.DARK),(.57,.07,s.RIM)],s.RIM)
    # Roll the bottom of the front face into the deck so the casting shows a
    # continuous foot highlight. Keep the relief on the rear of the casting.
    rolled=s.Part()
    for payload,mat in zip(mesh.faces,mesh.slots):
        sections=[payload]
        for h in (SOLE+1.2,SOLE+2.6,SOLE+4.9,SOLE+8.):
            sections=[piece for poly in sections for piece in
                      last.prior.split(poly,np.array([0.,h]),np.array([1.,h]))
                      if piece is not None and len(piece)>=3]
        for poly in sections:
            poly=poly.copy()
            x,y,z=poly[:,:3].T.copy()
            depth=face_y(np.column_stack((x,z)))-y
            k=np.clip(1.-depth/10.,0.,1.)
            t=np.clip(1.-(z-SOLE)/8.,0.,1.)
            poly[:,1]+=3.0*k*t*t*t
            # Inverse-transposed first derivative for the rolled finish.
            ny=poly[:,4].copy()/(1.+.30*t*t*t*((depth>=0)&(depth<10)))
            poly[:,3]-=ny*.30*.043*t**3*((depth>=0)&(depth<10))
            poly[:,5]+=ny*(1.125*k*t*t+.30*.24*t**3*((depth>=0)&(depth<10)))
            poly[:,4]=ny
            poly[:,3:6]=norm(poly[:,3:6])
            rolled.add(poly,mat)
    return rolled


def parts():
    spec=json.loads((TOOLS/'K01Roof840r1/model/manifest.json').read_bytes())['parts']['part_02484']
    roof=s.Roof(s.source.batch_models(TOOLS/'K01Roof840r1/model'/spec['fbx'],{'part_02484'})['part_02484'],spec['pivot'])
    base,deck=platform(roof)
    arm=broad()
    front_count=len(arm.faces)
    far=last.far()
    for tri,mat in zip(far.faces,far.slots):
        v=tri.copy()
        v[:,2]-=2.85*np.clip((8.-v[:,2])/19.15,0,1)
        arm.add(v,mat)
    # Inner boss stays on the existing axis; only the visible arm is dressed.
    for sign,ys in ((1,(22.0,23.8,25.2)),(-1,(-31.6,-32.5,-33.35))):
        s.disk_y(arm,np.array([0,70]),[(j,8.-.32*i,s.DARK) for i,j in enumerate(ys)],s.DARK,sign)
    # Shorten the overhanging back of the ivory housing; the front sockets,
    # underside of the joint and the tube assets keep the original assembly.
    head=s.carrier()
    for tri in head.faces:
        x=tri[:,0]
        select=x<-10.
        x[select]=-10.+.50*(x[select]+10.)
        n=tri[select,3:6].copy(); n[:,0]*=2.;tri[select,3:6]=norm(n)
    return [base,deck,arm,head],front_count,len(far.faces)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=json.loads((s.HERE/'manifest.json').read_bytes())['parts']
    meshes,near_count,far_count=parts();result={}
    for label,mesh in zip(('base_T2','yaw','arm','carrier'),meshes):
        name='SM_K01Def_'+label
        parent=old[name]
        slots=list(parent['slots'])
        bindings=dict(parent['slotAssets'])
        if label=='base_T2':
            slots.append('DoorReturn')
            bindings['DoorReturn']='/Game/K01ShellMatch830/Materials/MI_K01_DoorReturn'
        counts=Counter(mesh.slots)
        assert set(slots)==set(counts), (name,counts)
        mesh.slots=[slots.index(k) for k in mesh.slots]
        path=HERE/parent['fbx']
        exported=s.export_surface(name,mesh,np.zeros(3),slots,['UVMap','UV1'],path)
        fbx=s.source.batch_models(path,{name})[name]
        v=fbx['V']*[100.,-100.,100.]
        witnesses=[v[(v@d).argmax()].round(6).tolist() for d in ([-.7,.5,.68],[.9,-.67,.38],[-.21,-.43,-.78])]
        result[name]=dict(parent,**exported,sectionTriangles=dict(counts),orientationWitnessesLocalCm=witnesses)
        result[name].update(slots=slots,slotAssets=bindings)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=result,nearTriangles=near_count,
        farTriangles=far_count,deckZRelativeArm=DECK),indent=2),encoding='utf8')


if __name__=='__main__':
    main()

"""Press the aft canopy, socket side cheek and slanted mounting foot on both K-01 engines."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure as survey

BASE=survey.BASE
loader=importlib.util.spec_from_file_location("build832",BASE/"build.py")
previous=importlib.util.module_from_spec(loader)
loader.loader.exec_module(previous)
Surface=previous.Surface
face=previous.stern.facet
base=json.loads((BASE/'manifest.json').read_bytes())['parts']['part_02484']
camera=survey.Camera('boarding')
FEATHER='K01_LipShade'
SLATE='K01_CastSlate'
SAGE='K01_SageFrame'
MAT=previous.PREVIOUS_MAT
def board_points(contour,y):
    """Trace correspondence on a real ship longitudinal Y plane."""
    return np.array([camera.intersect(*survey.from_board(x,h),1,y)[[0,2]] for x,h in contour])

def ring_y(xz,y,side):
    return np.column_stack([xz[:,0],np.full(len(xz),side*y),xz[:,1]])

def face_cap(mesh,xz,ring,s,slot):
    for ids in tessellate_polygon([[Vector((p[0],p[1],0)) for p in xz]]):
        face(mesh,ring[list(ids)],[0,s,0],slot)

def formed_cheek(mesh,contour,near,side,depth,slot,bevel=3,edge_slot=None,slope=(0,0)):
    """Section through an outboard pressing, including its shallow rolled perimeter."""
    poly=board_points(contour,near)
    center=poly.mean(0)
    reach=np.maximum(np.linalg.norm(poly-center,axis=1),1.)
    inset=poly-(poly-center)*(bevel/reach[:,None])
    # The back face sits under its neighbouring casting. The perimeter facets
    # and bevel share their exact boundary with the outer painted face.
    rings=[ring_y(poly+np.array(slope),near-depth,side),
           ring_y(poly,near-bevel,side),ring_y(inset,near,side)]
    face_cap(mesh,poly,rings[0],-side,slot)
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(poly)):
            n=(i+1)%len(poly);out=(poly[i]+poly[n])*.5-center
            normal=[out[0],side*(bevel if j else 0),out[1]]
            face(mesh,[a[i],a[n],b[n],b[i]],normal,slot if edge_slot is None or j else edge_slot)
    face_cap(mesh,inset,rings[-1],side,slot)

def canopy(mesh,side):
    # Outer yz taper faces the original boarding camera. The skirt at the near
    # edge retains depth even under the bright overhead hangar illumination.
    outer=np.array([[-1144,239],[-1102,268],[-1001,273],[-960,216]],float)
    shoulder=np.array([[-1141,318],[-1104,330],[-1024,337],[-973,278]],float)
    spine=np.array([[-1141,322],[-1105,331],[-1019,339],[-969,281]],float)
    offsets=np.array([-155.,-151.,-132.,-57.,-29.,29.,57.,132.,151.,155.])
    bands=np.array([.0,.024,.19,1,1,1,1,.19,.024,.0])
    sections=[]
    for q,t in zip(offsets,bands):
        xz=outer+(shoulder-outer)*t
        if abs(q)<50:xz=spine
        sections.append(ring_y(xz,470+q,side))
    def outer_face(row,t,which):
        return row[which]+t*(row[which+1]-row[which])
    def hatch(i,a,b):
        # Through-pocket and pressed inset on the broad slope. Coordinates span only
        # this panel from the rear crease to the forward crease.
        def project(q,d):
            u,v=q
            p=outer_face(a,u,1)*(1-v)+outer_face(b,u,1)*v
            pu=(a[2]-a[1])*(1-v)+(b[2]-b[1])*v
            pv=outer_face(b,u,1)-outer_face(a,u,1)
            no=np.cross(pu,pv);no/=np.linalg.norm(no)
            if no[2]<0:no=-no
            return p+no*d
        unit=np.array([(0,0),(1,0),(1,1),(0,1)],float)
        v0,v1=(.20,.94) if offsets[i]>0 else (.06,.8)
        clip=previous.stern.clipped(.18,.80,v0,v1,.045,.05)
        inside=previous.stern.inset(clip,.036)
        floor=previous.stern.inset(clip,.065)
        for tri in previous.stern.tessellate(unit,[clip],None):
            face(mesh,[project(q,0) for q in tri],[0,side*np.sign(offsets[i])*.6,1],previous.UPPER)
        for perimeter,next_one,h0,h1,mat in ((clip,inside,0,-1.0,previous.LOWER),
                                               (inside,floor,-1.0,-3.1,previous.LOWER)):
            for j in range(len(clip)):
                k=(j+1)%len(clip)
                face(mesh,[project(perimeter[j],h0),project(perimeter[k],h0),project(next_one[k],h1),
                           project(next_one[j],h1)],[0,side*np.sign(offsets[i])*.6,1],mat)
        face(mesh,[project(q,-3.1) for q in floor],[0,side*np.sign(offsets[i])*.6,1],previous.UPPER)
    under=[]
    for q,a in zip(offsets,sections):
        b=a.copy();b[:,2]-=12.5
        b[:,1]-=np.sign(q)*side*2.5
        under.append(b)
    for i,(a,b) in enumerate(zip(sections,sections[1:])):
        c,d=under[i:i+2]
        for j in range(3):
            if j==1 and np.isclose(abs((offsets[i]+offsets[i+1])*.5),94.5):
                hatch(i,a,b)
            else:
                face(mesh,[a[j],a[j+1],b[j+1],b[j]],[0,side*np.sign(offsets[i])*.5,1],previous.UPPER)
            face(mesh,[c[j],d[j],d[j+1],c[j+1]],[0,0,-1],previous.LOWER)
        for j,sign in ((0,-1),(3,1)):
            lip_a=a[j]+.68*(c[j]-a[j]);lip_b=b[j]+.68*(d[j]-b[j])
            face(mesh,[a[j],b[j],lip_b,lip_a],[sign,0,0],previous.UPPER)
            face(mesh,[lip_a,lip_b,d[j],c[j]],[sign,0,-.3],previous.LOWER)
    for j,s in ((0,-1),(-1,1)):
        a,c=sections[j],under[j]
        for k in range(3):
            face(mesh,[a[k],a[k+1],c[k+1],c[k]],[0,s*side,0],previous.UPPER)

def bracket(mesh,side):
    # The deep ring-facing saddle carries the inboard half of the drive. Pull
    # the old outer strap inside the new foot so it cannot hide the rising toe.
    nested=Surface()
    previous.saddle(nested,side)
    for old,sl in zip(nested.faces,nested.slots):
        f=old.copy();y=f[:,1]*side
        frac=np.clip((y-468)/110,0,1)
        f[:,1]-=side*frac*40.
        f[:,0]+=np.clip((-1035-f[:,0])/130,0,1)*frac*77
        f[:,2]+=frac*12
        mesh.add(f,sl)
    outline=[(96,384),(99,378),(113,374),(128,351),(165,351),
             (178,341),(178,365),(169,379),(146,428),(135,425),(112,412),(97,394)]
    formed_cheek(mesh,outline,637.,side,59.,previous.LOWER,3.,slope=(-4.,3.))
    # A single sloped land is visible between the vertical socket and the raked
    # block. Its lower edge is the brake line of the cap, its upper edge the seat.
    def point(u,v,y):
        x,_,z=camera.intersect(*survey.from_board(u,v),1,y)
        return np.array([x,side*y,z])
    a,b,c,d=[point(*p) for p in ((128,351,637),(165,351,637),(176,333,615),(143,333,615))]
    upper=[a,b,c,d];bottom=[v-[0,0,3.3] for v in upper]
    face(mesh,upper,[0,side*.3,1],previous.LOWER)
    face(mesh,bottom,[0,0,-1],previous.LOWER)
    for i,j in ((0,1),(1,2),(2,3),(3,0)):
        center=(upper[i]+upper[j])*.5-np.mean(upper,axis=0)
        face(mesh,[upper[i],upper[j],bottom[j],bottom[i]],center,previous.LOWER)

def housing(mesh,side,slots):
    slate,frame,graph=[slots.index(k) for k in (SLATE,SAGE,FEATHER)]
    # The socket wraps the intact round sleeve. Three planes describe the
    # downturned inside of the hood, the upright wall, and its folded end.
    def point(u,v,y):
        x,_,z=camera.intersect(*survey.from_board(u,v),1,y)
        return np.array([x,side*y,z])
    # Share the same two edge vertices at the crease between the inclined upper
    # return and the vertical cheek. The return disappears into the canopy.
    upper=[point(*q) for q in [(103,172,610),(115,146,604),(166,147,604),
             (196,180,613),(201,203,618),(180,230,627),(145,230,627),(113,194,615)]]
    lower=[upper[6],upper[5],upper[4],point(202,345,622),point(161,350,627),point(145,333,627)]
    for ring in (upper,lower):
        uv=np.asarray(ring)[:,[0,2]]
        face_cap(mesh,uv,np.asarray(ring),side,slate)
        back=np.asarray(ring)-np.array([0,side*35.,0])
        face_cap(mesh,uv,back,-side,graph)
        for i,q in enumerate(ring):
            j=(i+1)%len(ring)
            n=(q+ring[j])*.5-np.mean(ring,axis=0)
            face(mesh,[q,ring[j],back[j],back[i]],n,graph)
    # Build the narrow jamb against the actual measured leading edge of 02488.
    # Each forward end lies under the 830 frame, including the inclined top end
    # beneath its existing shoulder lid. It cannot emerge across that lid.
    bands=[
        (-976.,-937.,8.,646.),(-972.,-937.,22.,644.),(-966.,-937.,162.,644.),
        (-963.,-936.,177.,644.),(-943.,-926.,210.,640.),
        (-935.,-910.,230.,632.),(-929.,-902.,252.,614.),
        (-920.,-894.,263.,603.),(-901.,-884.,274.,586.)]
    loops=[]
    for x,right,z,y in bands:
        loops.append(np.array([(x,side*(y-13),z),(x,side*(y-3.),z),
                               (x+3.,side*y,z),(right,side*y,z),(right,side*(y-13),z)]))
    for a,b in zip(loops,loops[1:]):
        for j,n in enumerate(([-1,0,0],[-.7,side*.7,0],[0,side,0],[1,0,0],[0,-side,0])):
            k=(j+1)%5
            face(mesh,[a[j],a[k],b[k],b[j]],n,frame)
    for r,n in ((loops[0],[0,0,-1]),(loops[-1],[0,0,1])):
        face(mesh,r,n,frame)
    # Captive fixings sit only on the vertical socket and the outer shoe,
    # separated from the uninterrupted bright sleeve and existing shoulder hatch.
    for p in [(162,251),(162,316)]:
        x,z=board_points([p],627.)[0]
        def pose(q,depth):
            return np.array([q[0],side*(627.+depth),q[1]])
        previous.stern.stud(mesh,np.array([x,z]),2.4,pose,.05,.65,graph)

def export(key,mesh,slots,uv,donor,info):
    previous.HERE=HERE
    previous.ASSET='/Game/K01Cowl833'
    return previous.register(key,mesh,slots,uv,sha256(donor.read_bytes()).hexdigest(),info)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts={}
    oldfile=BASE/'part_02484.fbx'
    assert sha256(oldfile.read_bytes()).hexdigest()==base['sha256']
    stern=previous.source.batch_models(oldfile)['part_02484']
    hull=previous.read_surface(stern,100,previous.ORIGINS['part_02484'])
    assert len(hull.faces)==base['triangles']
    keep=base['protectedTriangles']
    hull.faces=hull.faces[:keep];hull.slots=hull.slots[:keep]
    features={}
    for side,tag in ((1,'starboard'),(-1,'port')):
        for fn,label in ((canopy,'Canopy'),(bracket,'Shoe')):
            first=len(hull.faces);fn(hull,side)
            features[tag+label]=dict(firstTriangle=first,triangles=len(hull.faces)-first)
    parts['part_02484']=export('part_02484',hull,base['slotAssets'],list(stern['UV']),oldfile,
                             dict(protectedTriangles=keep,features=features))
    for key,donor in survey.COWLS.items():
        side=1 if key.endswith('79') else -1
        old=previous.source.batch_models(donor)[key]
        stock=previous.read_surface(old,100,previous.ORIGINS[key]);mesh=Surface()
        mats=dict.fromkeys(old['slots'],'/Game/Exterior408/Materials/MI_K01Port')
        mats.update({SLATE:'/Game/K01Cowl833/Materials/MI_K01_SocketMatte',SAGE:MAT+'SageFrame',FEATHER:MAT+'Graphite'})
        # Move only the original outboard apron underneath the new socket. Its
        # original longitudinal forward flange, bore, UVs and stations stay seated.
        for f,sl in zip(stock.faces,stock.slots):
            p=f.copy()
            weight=np.clip((p[:,1]*side-480.)/116.,0,1)
            p[:,0]+=.79*weight*np.maximum(0,-930.-p[:,0])
            mesh.add(p,sl)
        first=len(mesh.faces)
        housing(mesh,side,list(mats))
        parts[key]=export(key,mesh,mats,list(old['UV']),donor,dict(sourceTriangles=len(stock.faces),
                     features={'socketAndJamb':dict(firstTriangle=first,triangles=len(mesh.faces)-first)}))
    out=dict(parts=parts,base='MAIN832 c7eba00c0a80',units='UE centimetres, X forward, Y starboard, Z up',
             retainedRings=['part_02475','part_02476'],collision='NoCollision')
    (HERE/'manifest.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print({k:(v['triangles'],v['sha256']) for k,v in parts.items()})

if __name__=='__main__':main()

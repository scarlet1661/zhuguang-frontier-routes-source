"""Build Red Kestrel's removable console surfaces against its installed strainers and sheet metal, in ship cm."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[1]/'K01HelmClayOptions'))
from r8_cockpit_returns import perimeter
from detail_measure import pieces, bounds, deck

PAINT='K01 quadrant | graphite blue cast enamel'
DARK='Binnacle | dark microporous hard anodise'
EDGE='Cabin | charcoal anodised rail'
TOUCH='Coaming finish | low sheen black stipple'
MAT='K01 quadrant | replaceable charcoal rubber'
RAW='Field | directionally brushed clip steel'
MODULE='R18 | Formed console working surfaces'
HOST_MODULE='R13 | Console-to-wall shoulder closures'

def ease(x):
    x=max(0.,min(x,1.));return x*x*(3-2*x)

def slot(mesh,name):
    i=mesh.materials.find(name)
    if i<0:mesh.materials.append(bpy.data.materials[name]);i=len(mesh.materials)-1
    return i

def rebuild_mesh(ob,points,faces,indices,materials):
    m=bpy.data.meshes.new(ob.name+' | formed in R18');m.from_pydata(points,[],faces)
    for name in materials:m.materials.append(bpy.data.materials[name])
    m.polygons.foreach_set('material_index',indices)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    m.update();m.set_sharp_from_angle(angle=math.radians(40))
    for face in m.polygons:face.use_smooth=True
    ob.modifiers.clear();ob.data=m

def rolled_body(ob,loops,indices,mats,closed=True):
    n=len(loops[0]);count=len(loops);faces=[];slots=[]
    for i in range(count if closed else count-1):
        for j in range(n):
            k=(i+1)%count;l=(j+1)%n
            faces.append((i*n+j,i*n+l,k*n+l,k*n+j));slots.append(indices[i])
    if not closed:
        faces.extend((tuple(reversed(range(n))),tuple(range((count-1)*n,count*n))));slots.extend([indices[0],indices[-1]])
    rebuild_mesh(ob,[p for loop in loops for p in loop],faces,slots,mats)

def capture_skin(ob):
    # Re-evaluate after the sheet has been pressed. Coordinates are ship coordinates in this asset.
    if ob.matrix_world.translation.length>.001:raise ValueError(ob.name)
    return ob.evaluated_get(bpy.context.evaluated_depsgraph_get())

def landing(obj,x,y):
    ok,p,n,_=obj.ray_cast(Vector((x,y,160)),Vector((0,0,-1)))
    if not ok:raise ValueError((obj.name,x,y))
    return p.z

def sections(sheet):
    n=38;verts=sheet.data.vertices
    assert len(verts)%n==0
    return [(verts[i].co.x,abs(verts[i].co.y),abs(verts[i+16].co.y)) for i in range(0,len(verts),n)]

def width(rows,x):
    for (l,a,b),(h,c,d) in zip(rows,rows[1:]):
        if l<=x<=h and h>l:
            v=(x-l)/(h-l);return a+(c-a)*v,b+(d-b)*v
    raise ValueError(('unknown section',x))

def shoulder(sheet,side,tag,collection):
    rows=sections(sheet);points=sheet.data.vertices
    def place_xy(x,v):
        a,b=width(rows,x);return side*(a+(b-a)*v)
    # A press in the original sheet, including the underside, creates a seating floor with a load-bearing rim.
    for row,(x,a,b) in enumerate(rows):
        for j in range(38):
            v=points[row*38+j];t=(abs(v.co.y)-a)/(b-a)
            end=ease((x-673.5)/6.)*ease((734.4-x)/6.)
            shore=ease((t-.06)/.13)*ease((.94-t)/.13)
            v.co.z-=1.18*end*shore
    m=sheet.data;i=slot(m,PAINT);old=m.materials.find('Instrument bridge | blue graphite powder coat')
    for face in m.polygons:
        if face.material_index==old:face.material_index=i
    m.update();bpy.context.view_layer.update();host=capture_skin(sheet)
    # Removable shallow insert follows this exact deformed floor. Width tapers at
    # both ends. Dense grid follows the underlying compound curvature without a fan-shaped flat cap.
    nx=80;ny=36;verts=[];faces=[];mats=[]
    for is_top in (True,False):
        for i in range(nx+1):
            u=i/nx;x=678.7+50.6*u
            corner=.13*(1-(max(0.,1.-(abs(2*u-1.)**12)))**.50)
            for j in range(ny+1):
                q=j/ny;thumb=(.095*math.exp(-((u-.22)/.085)**2)*(1-q)**3) if side>0 else 0.
                v=.16+corner+(.67-2*corner)*q+thumb;y=place_xy(x,v)
                edge=min(u*50.6,(1-u)*50.6,q*(width(rows,x)[1]-width(rows,x)[0])*.67,(1-q)*(width(rows,x)[1]-width(rows,x)[0])*.67)
                # A flat backing, moulded spill lip, service mat/fine thumb land. The
                # perimeter feathers into the parent surface, retaining the finish outside the draw.
                base=landing(host,x,y)
                lip=.25*math.exp(-((edge-.39)/.25)**2)
                field=ease((edge-.60)/.4)
                rib=0.
                if side>0:
                    # Broad shallow flutes restrain small fasteners placed down during maintenance.
                    # Change spacing and stop them short of the operator's lift corner.
                    for mark in (.26,.42,.58,.74):
                        rib+=.145*math.exp(-((q-mark-.045*math.sin(math.pi*u))/.043)**2)*ease((u-.12)/.12)*ease((.87-u)/.12)
                else:
                    # Starboard's channel cover has a single shallow stiffening draw leading to its flush latch.
                    rib=.29*math.exp(-((q-.48)/.21)**4)*ease((u-.20)/.20)*ease((.83-u)/.20)
                top=.06+.25*ease(edge/.37)+lip+.075*field+rib
                if side<0:
                    for sx in (683.8,724.2):
                        sy=place_xy(sx,.495);dist=math.hypot(x-sx,y-sy)
                        top-=.19*(1-ease((dist-.70)/.9))
                verts.append((x,y,base+(top if is_top else -.075)))
    stride=ny+1;layer=(nx+1)*stride
    for i in range(nx):
        for j in range(ny):
            a=i*stride+j;quad=(a,a+stride,a+stride+1,a+1)
            for bottom in (False,True):
                faces.append(tuple(k+layer for k in reversed(quad)) if bottom else quad)
                mats.append(1 if bottom or min(i,nx-1-i)<2 or min(j,ny-1-j)<1 else 0)
    perimeter_ids=[i*stride for i in range(nx+1)]+[nx*stride+j for j in range(1,ny+1)]+[i*stride+ny for i in reversed(range(nx))]+list(reversed(range(1,ny)))
    for a,b in zip(perimeter_ids,perimeter_ids[1:]+perimeter_ids[:1]):faces.append((a,b,b+layer,a+layer));mats.append(1)
    obj=bpy.data.objects.new('R18 | '+tag+(' removable fluted work liner' if side>0 else ' formed cable service cover'),bpy.data.meshes.new('blank'))
    collection.objects.link(obj);rebuild_mesh(obj,verts,faces,mats,[TOUCH if side>0 else DARK,MAT if side>0 else EDGE]);out=[obj]
    if side<0:
        bpy.context.view_layer.update();surface=capture_skin(obj)
        for sx in (683.8,724.2):
            y=place_xy(sx,.495);z=landing(surface,sx,y)
            # Captive flush head with a real recessed rectangular drive and blackened slot floor.
            cap=bpy.data.objects.new('R18 | captive cable cover drive '+str(round(sx)),bpy.data.meshes.new('blank'))
            collection.objects.link(cap);loops=[];n=48
            for rad,thick,slit in ((1.03,-.09,False),(1.03,.035,False),(.86,.102,False),(.68,.115,False),(.52,.111,True),(.48,.018,True)):
                loop=[]
                for j in range(n):
                    a=2*math.pi*j/n;dx,dy=math.cos(a),math.sin(a)
                    if slit:
                        size=min(.14/max(1e-8,abs(dy)),rad/max(1e-8,abs(dx)));dx*=size;dy*=size
                    else:dx*=rad;dy*=rad
                    # Sit on the local pitch of the cap and leave only the rolled crown exposed.
                    base=landing(surface,sx+dx,y+dy)
                    loop.append((sx+dx,y+dy,base+thick))
                loops.append(loop)
            rolled_body(cap,loops,[1,0,0,0,1,1],[RAW,DARK],closed=False);out.append(cap)
    return out


def draw_end_cheek(ob):
    # Replace the same gauge sheet with a pressing, rather than piling a free-standing brace on its face.
    # The stiffening draw widens into the lower bearing and terminates below the upper turned flange.
    old=ob.data;assert len(old.vertices)==11*18
    source=[[old.vertices[row*18+j].co.copy() for j in range(9)] for row in range(11)]
    rear=[[old.vertices[row*18+17-j].co.copy() for j in range(9)] for row in range(11)]
    nr,nv=45,39;points=[]
    def sample(grid,t,v):
        ar=min(9,int(10*t));bv=min(7,int(8*v));return grid[ar][bv].lerp(grid[ar][bv+1],8*v-bv).lerp(grid[ar+1][bv].lerp(grid[ar+1][bv+1],8*v-bv),10*t-ar)
    for grid in (source,rear):
        for r in range(nr):
            t=r/(nr-1)
            for j in range(nv):
                v=j/(nv-1);p=sample(grid,t,v)
                center=.43+.21*t;w=.15+.09*(1.-t);dist=abs(v-center)/w
                draw=1.-ease((dist-.30)/.70)
                p.x+=1.28*draw*ease((t-.11)/.16)*ease((.85-t)/.18)
                points.append(p)
    layer=nr*nv;faces=[];indices=[]
    for r in range(nr-1):
        for j in range(nv-1):
            k=r*nv+j;quad=(k,k+1,k+1+nv,k+nv)
            faces.extend([quad,tuple(i+layer for i in reversed(quad))]);indices.extend([0,1])
    ring=list(range(nv))+[r*nv+nv-1 for r in range(1,nr)]+[(nr-1)*nv+j for j in reversed(range(nv-1))]+[r*nv for r in reversed(range(1,nr-1))]
    for a,b in zip(ring,ring[1:]+ring[:1]):faces.append((a,b,b+layer,a+layer));indices.append(2)
    rebuild_mesh(ob,points,faces,indices,['Cabin | dark olive service panel',EDGE,DARK]);return ob

def form_pillar_tray(ob):
    # The four existing fixings stay at the two end lands. Between them a drawn
    # flange follows the strip next to the window; the centre remains unobstructed.
    rows=sections(ob);m=ob.data
    for i,(x,a,b) in enumerate(rows):
        longitudinal=ease((x-750.0)/9.0)*ease((811.-x)/9.)
        for j in range(38):
            p=m.vertices[38*i+j].co;t=(abs(p.y)-a)/(b-a)
            ledge=ease((t-.28)/.17)*ease((.87-t)/.19)
            p.z-=.73*longitudinal*ledge
    m.update();return ob

def service_saddle(name,sign):
    # The existing two fixings and the through-opening are real. Carry the rolled hole
    # right through to its rear flare and return the outer lip down to the same backing.
    # A shallow drawn ridge frames the service opening without crossing the cable passage.
    ob=bpy.data.objects[name]
    def local(y,h,d):
        t=(y-78.7)/50.;return (873-10.6*t+.104*h-d,sign*y,94.5+22*t+h)
    rings=[]
    for cy,h,w,H,R,d in [(103.3,8,45.4,17.3,3.55,-.65),(103.3,8,45.7,17.6,3.60,-.12),
                           (103.3,8,45.62,17.53,3.56,.20),(103.3,8,45.25,17.16,3.50,.34),
                           (103.3,8,44.05,16.0,3.21,.71),(103.3,8,43.65,15.60,3.10,.78),
                           (103.,7.95,33.0,12.0,4.3,.78),(102.9,7.90,31.95,11.05,4.18,.55),
                           (102.7,7.9,30.65,10.1,4.06,.57),(102.6,7.9,29.62,9.32,4.05,.87),
                           (102.6,7.9,28.92,8.75,4.12,.92),(102.6,7.9,28.24,8.05,3.77,.64),
                           (102.6,7.9,27.55,7.35,3.45,-.16),(102.6,7.9,27.18,6.98,3.35,-1.),
                           (102.6,7.9,27.9,7.6,3.58,-1.03),(103.3,8.,44.2,16.1,3.24,-.61)]:
        rings.append([local(y,z,d) for y,z in perimeter(cy,h,w,H,R)])
    rolled_body(ob,rings,[2,2,1,0,0,0,0,2,2,0,0,1,2,2,2,2],[PAINT,EDGE,DARK]);return ob

def dye_decks():
    rack=bpy.data.objects['Reference rack, pedal shaft and side stations'];m=rack.data;dest=slot(m,PAINT);changed=0
    for island in pieces(rack):
        if island.mat!='Deck finish | grey-green baked enamel, service polish':continue
        s=-1 if island.xyz[:,1].mean()>0 else 1;c,d=bounds(island,deck(s))
        if d[0]<65 or d[1]<145 or d[2]>12:continue
        for i in island.faces:
            face=m.polygons[i]
            if (rack.matrix_world.to_3x3()@face.normal).z>.72:face.material_index=dest;changed+=1
    if changed<4:raise ValueError(('Unable to identify the original two worktop islands',changed))
    cover=bpy.data.objects['K01 selector | removable instrument cover'];q=cover.data;dest=slot(q,PAINT);old=q.materials.find('K01 hand | fine-grain cabinet enamel')
    for face in q.polygons:
        if face.material_index==old and (cover.matrix_world.to_3x3()@face.normal).z>.68:face.material_index=dest
    return [rack.name,cover.name]

def apply():
    if bpy.data.collections.get(MODULE):raise ValueError('R18 worktops already present')
    coll=bpy.data.collections.new(MODULE);bpy.context.scene.collection.children.link(coll)
    changes=dye_decks()
    for side,tag in [(1,'Port'),(-1,'Starboard')]:
        shoulder_o=bpy.data.objects[tag+' | aft equipment shoulder'];inserts=shoulder(shoulder_o,side,tag,coll)
        changes.append(shoulder_o.name);changes.extend(dict(module=HOST_MODULE,object=o.name,action='add') for o in inserts)
        changes.append(draw_end_cheek(bpy.data.objects[tag+' | rolled aft end cheek and lower return']).name)
        changes.append(form_pillar_tray(bpy.data.objects[tag+' | pillar service tray']).name)
        changes.append(service_saddle('R8 | '+tag.lower()+' formed service saddle and rolled cable window',side).name)
    bpy.context.view_layer.update();return changes

"""Put a flush, removable service cover in the existing inner wall below the K01 cabin air distributor."""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from r18_roof_hatch import Metalwork, rounded
from r18_console_worktops import slot

HOST='Hull lining | CockpitWallReturnRight'
BOX='Cabin | lining, side services and window header'
COVER='K01 cabin air | removable plenum access cover and finger well'
LOCKS='K01 cabin air | captive quarter-turn studs and receptacles'
MOLD='Window return | non-reflective moulded windscreen trim'
CLEAR='Field | deep-drawn grey route pocket'
STEEL='Cabin | charcoal anodised rail'
DARK='Cabin | compressed shadow seal'
ALLOY='Binnacle | bead-blasted cut aluminium'
PALETTE=[MOLD,STEEL,DARK,ALLOY,'Cabin | warm grey glass-reinforced trim']
U=Vector((1,0,0))
CENTER_X=678.1;CENTER_Z=118.4


def mounting(o):
    hit,p,n,i=o.ray_cast(Vector((CENTER_X,-165,CENTER_Z)),Vector((0,-1,0)))
    if not hit or n.y<.72:raise ValueError('Air duct lower return not found')
    # Positive T runs uphill on the actual raked wall; positive N points towards the player.
    return p,n.cross(U).normalized()*-1,n,i


def local(p,mount):
    o,t,n,_=mount;v=Vector(p)-o
    return v@U,v@t,v@n


def global_pt(p,mount):
    o,t,n,_=mount
    return o+U*p[0]+t*p[1]+n*p[2]


def finish_new(geo,name,mount):
    # UVs are laid out on the developed panel, then the complete fitting is moved
    # on to the as-installed aircraft surface. No parent transform is required at runtime.
    geo.make(name);obj=bpy.data.objects[name]
    for v in obj.data.vertices:v.co=global_pt(v.co,mount)
    # The developed plate runs +X and uphill, with its visible normal towards
    # the cabin; these local axes form a left-handed frame.
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    unseen=set(bm.faces)
    while unseen:
        todo=[unseen.pop()];patch=[]
        while todo:
            f=todo.pop();patch.append(f)
            for e in f.edges:
                for nbr in e.link_faces:
                    if nbr in unseen:unseen.remove(nbr);todo.append(nbr)
        origin=patch[0].verts[0].co.copy();volume=0.
        for f in patch:
            vs=[v.co-origin for v in f.verts]
            volume+=sum(vs[0].dot(u.cross(v)) for u,v in zip(vs[1:-1],vs[2:]))
        if volume<0:bmesh.ops.reverse_faces(bm,faces=patch)
    bm.to_mesh(obj.data);bm.free()
    for j,m in enumerate(PALETTE):obj.data.materials[j]=bpy.data.materials[m]
    for c in list(obj.users_collection):c.objects.unlink(obj)
    bpy.data.collections[BOX].objects.link(obj);obj.data.update()
    return dict(action='add',object=name,module=BOX)


def aperture(host,mount):
    # The original ship lining is a triangle sheet. Replace only the one planar face
    # that physically contains this aperture; the original outline vertices, other triangles
    # and their triangle normals remain exactly as authored.
    original=host.data;face=original.polygons[mount[3]]
    if len(face.vertices)!=3 or original.uv_layers or original.has_custom_normals:
        raise ValueError('Unexpected retained liner topology')
    ids=list(face.vertices)
    g=Metalwork()
    corners=g.loop([local(original.vertices[v].co,mount) for v in ids])
    mouth=g.loop(rounded(0,0,37.8,11.2,2.10,0));g.cut_sheet(corners,[mouth],0)
    from mathutils.geometry import intersect_point_tri_2d
    corners_2d=[Vector(g.points[i][:2]) for i in corners]
    if not all(intersect_point_tri_2d(Vector(g.points[j][:2]),*corners_2d) for j in mouth):
        raise ValueError('Aperture leaves retained face')
    for w,h,r,d,mat in ((37.43,10.83,1.94,-.08,0),(37.23,10.63,1.85,-.27,0),
                         (37.19,10.59,1.83,-.43,1),(36.98,10.38,1.74,-.54,1),
                         (34.4,7.8,1.38,-.54,2),(34.05,7.45,1.26,-.69,1),(34.05,7.45,1.26,-2.73,1)):
        rnext=g.loop(rounded(0,0,w,h,r,d));g.join(mouth,rnext,mat);mouth=rnext
    g.face(mouth,1)
    verts=[v.co.copy() for v in original.vertices]
    translate=ids+[len(verts)+i-3 for i in range(3,len(g.points))]
    verts.extend(global_pt(p,mount) for p in g.points[3:])
    faces=[];draw=[]
    for f in original.polygons:
        if f.index!=face.index:
            faces.append(tuple(f.vertices));draw.append((f.material_index,f.use_smooth))
    for f,i,sm in zip(g.faces,g.slots,g.smooth):
        q=[translate[j] for j in f]
        if len(set(f)&set(corners)) or (i==0 and all(abs(g.points[j][2])<.0001 for j in f)):
            # This constrained triangle lies in the old liner plane.
            a,b,c=(verts[j] for j in q[:3]); 
            if (b-a).cross(c-a)@mount[2]<0:q.reverse()
        else:
            q.reverse()
        faces.append(tuple(q));draw.append((i,sm))
    m=bpy.data.meshes.new('K01 air bay | cockpit inner wall and swaged flange')
    m.from_pydata(verts,[],faces)
    for n in (original.materials[0].name,STEEL,DARK):m.materials.append(bpy.data.materials[n])
    for f,(i,sm) in zip(m.polygons,draw):f.material_index=i;f.use_smooth=sm
    m.update();host.data=m


def disk(geo,x,t,r,d,n=48):
    return geo.loop([(x+r*math.cos(j*math.tau/n),t+r*math.sin(j*math.tau/n),d) for j in range(n)])


def cover(mount):
    g=Metalwork()
    def border(w,h,r,z):return g.loop(rounded(0,0,w,h,r,z))
    face=border(36.65,10.05,1.78,-.06)
    thumb=g.loop(rounded(-.6,.0,10.1,3.35,1.6,-.06))
    studs=[disk(g,x,.25,.49,-.06) for x in (-15.05,15.05)]
    g.cut_sheet(face,[thumb,*studs],0)
    # Broad curved recess and a turned, undercut ledge on its upper side accommodate
    # a fingertip without leaving a projecting handle in the work space.
    p=thumb
    for cy,w,h,r,z in ((.03,9.8,3.08,1.46,-.14),(.10,9.53,2.85,1.32,-.34),
                       (.28,9.45,2.76,1.29,-.76),(.42,9.1,2.72,1.25,-1.32),
                       (.50,8.64,2.45,1.1,-1.56)):
        n=g.loop(rounded(-.6,cy,w,h,r,z));g.join(p,n,1 if z>-.35 else 0);p=n
    g.face(p,0)
    rim=face
    for w,h,r,d in ((36.79,10.19,1.85,-.09),(36.92,10.32,1.91,-.18),(36.92,10.32,1.91,-.43)):
        q=border(w,h,r,d);g.join(rim,q,0);rim=q
    # Actual sheet thickness through the whole drawn cup and the two fastener holes.
    n=len(g.points);surfaces=list(zip(g.faces,g.slots,g.smooth))
    g.points.extend((x,y,z-.12) for x,y,z in g.points[:n])
    for f,k,s in surfaces:g.face([i+n for i in reversed(f)],k,s)
    g.join(rim,[i+n for i in rim],1)
    for screw in studs:g.join(screw,[i+n for i in screw],2)
    return finish_new(g,COVER,mount)


def hardware(mount):
    g=Metalwork()
    for x in (-15.05,15.05):
        # Blind countersunk recep­tacle, based on the real back pan. The captive
        # spindle passes through the cover and into its bore with radial clearance.
        rings=[disk(g,x,.25,r,z) for r,z in
               ((.94,-2.78),(.94,-2.66),(.73,-2.50),(.64,-.56),(.59,-.40),(.445,-.40),(.435,-2.50))]
        g.face(rings[0],1)
        for a,b in zip(rings,rings[1:]):g.join(a,b,1)
        g.face(rings[-1],2)
        rings=[disk(g,x,.25,r,z) for r,z in ((.38,-1.12),(.405,-1.07),(.405,-.11),
                                               (.73,-.07),(.75,-.021),(.69,.035),(.57,.054))]
        g.face(rings[0],1)
        for a,b in zip(rings,rings[1:]):g.join(a,b,3)
        p=rings[-1]
        # The tool drive is a blind recessed slot in one continuous head.
        for d,length,w in ((.054,.47,.095),(-.038,.44,.077)):
            q=[]
            for j in range(48):
                c,s=math.cos(j*math.tau/48),math.sin(j*math.tau/48);r=min(length/max(abs(c),1e-6),w/max(abs(s),1e-6))
                q.append((x+r*c,.25+r*s,d))
            q=g.loop(q);g.join(p,q,3 if d>0 else 2);p=q
        g.face(p,2)
    return finish_new(g,LOCKS,mount)


def apply():
    if bpy.data.objects.get(COVER):raise ValueError('K01 cabin air service cover is already present')
    host=bpy.data.objects[HOST];m=mounting(host)
    aperture(host,m);changes=[host.name,cover(m),hardware(m)]
    # The optical-service bays share the same formed hood. Use the established
    # clean deep-drawn coating in this one mounting region and preserve the four
    # formed hems, seams, dark drives, interior lips and front glazing fittings.
    for tag in ('Port','Starboard'):
        obj=bpy.data.objects[tag+' | pillar service tray']
        old=obj.data.materials.find('K01 quadrant | graphite blue cast enamel');dst=slot(obj.data,CLEAR)
        selected=[p for p in obj.data.polygons if p.material_index==old]
        if not selected:raise ValueError(obj.name+' has no original blue metal field')
        for p in selected:p.material_index=dst
        obj.data.update();changes.append(obj.name)
    bpy.context.view_layer.update()
    return changes

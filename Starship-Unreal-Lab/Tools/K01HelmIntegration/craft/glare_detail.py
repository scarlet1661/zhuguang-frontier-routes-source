"""Removable crash pad, outlet finger saddle and drawn demist mouths. All sizes in cm."""
import math

import bmesh
import bpy
from mathutils import Vector


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3.-2.*x)


def build():
    group = bpy.data.collections.new("R7 | Glare shield and demist")
    bpy.context.scene.collection.children.link(group)
    mats = bpy.data.materials
    pad = mats["Binnacle | charcoal short-pile glare shelf"]
    edge = mats["Binnacle | black elastomer welt"]
    alloy = mats["Binnacle | warm charcoal anodised aluminium"]
    anodised = mats["Binnacle | dark microporous hard anodise"]
    casting = mats["K01 quadrant | graphite blue cast enamel"]
    rubber = mats["K01 quadrant | replaceable charcoal rubber"]

    def make(label, vertices, faces, materials, indices, smooth=True):
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(vertices, [], faces)
        for material in materials:
            mesh.materials.append(material)
        for face, idx in zip(mesh.polygons, indices, strict=True):
            face.material_index = idx
            face.use_smooth = smooth
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        ob = bpy.data.objects.new(label, mesh)
        group.objects.link(ob)
        return ob

    def tube(name, rings, materials, bands, close=False):
        n = len(rings[0])
        faces = []
        slots = []
        for i in range(len(rings) if close else len(rings)-1):
            k = (i+1) % len(rings)
            for j in range(n):
                j1 = (j+1) % n
                faces.append((i*n+j,i*n+j1,k*n+j1,k*n+j))
                slots.append(bands[i])
        if not close:
            faces.extend((tuple(reversed(range(n))), tuple(range((len(rings)-1)*n,len(rings)*n))))
            slots.extend((bands[0],bands[-1]))
        return make(name,[p for r in rings for p in r],faces,materials,slots)

    caster = bpy.data.objects["Binnacle | flight top casting"]
    vent = bpy.data.objects["Binnacle | berth top casting"]
    # Sample the actual fitted castings, including the locally lowered glass-side vertices.
    def hit(ob,x,y):
        inv = ob.matrix_world.inverted()
        ok, p, _, _ = ob.ray_cast(inv @ Vector((x,y,192)),inv.to_3x3() @ Vector((0,0,-1)))
        if not ok:
            raise ValueError(f"No parent metal below {ob.name} at {x:.3f}, {y:.3f}")
        return (ob.matrix_world @ p).z

    def line_limits(y):
        rows = limits
        for (lo,a,b),(hi,c,d) in zip(rows,rows[1:]):
            if lo <= y <= hi:
                f = (y-lo)/(hi-lo)
                return a+(c-a)*f,b+(d-b)*f
        raise ValueError(y)

    by_y = {}
    for v in caster.data.vertices:
        p = caster.matrix_world @ v.co
        by_y.setdefault(round(p.y,4),[]).append(p.x)
    limits = sorted((y,min(xs),max(xs)) for y,xs in by_y.items())
    # One deep-drawn, foam-backed brow sleeve. The ends turn away several
    # centimetres before the existing pressure shoes and the two shell joints.
    rings = []
    for i in range(145):
        y = -36.9+115.6*i/144
        end = min(y+36.9,78.7-y)
        blend = ease(end/7.0)
        a,b = line_limits(y)
        fore = a+1.05 + 2.55*(1-blend)
        aft = b-1.1-2.0*(1-blend)
        # Height is measured above sheet metal. The lower return enters its seat.
        section = [(0.,-.13),(.002,.08),(.011,.25),(.028,.44),(.058,.56),
                   (.105,.64),(.18,.71),(.29,.76),(.44,.76),(.61,.70),
                   (.76,.59),(.87,.47),(.94,.33),(.978,.21),(.995,.095),(1.,-.105)]
        loop = []
        for t,h in section:
            x = fore+(aft-fore)*t
            pressed = h if h<0 else .07+(h-.07)*(.24+.76*ease(end/1.6))
            loop.append(Vector((x,y,hit(caster,x,y)+pressed)))
        rings.append(loop)
    n = len(rings[0])
    surfaces = []
    slots = []
    for i in range(len(rings)-1):
        for j in range(n):
            j1 = (j+1)%n
            surfaces.append((i*n+j,i*n+j1,(i+1)*n+j1,(i+1)*n+j))
            slots.append(1 if j in (0,1,2,13,14,15) else 0)
    surfaces.extend((tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))))
    slots.extend((1,1))
    make("R7 brow | moulded anti-glare sleeve and skived return",
         [p for r in rings for p in r],surfaces,[pad,edge],slots)

    # Sample the intact sides of the berth casting. Inside the hole this interpolates
    # the original mould surface across the vane, without relying on world-up offsets.
    vent_rows={}
    for pt in vent.data.vertices:
        p=vent.matrix_world@pt.co
        vent_rows.setdefault(round(p.y,4),[]).append(p)
    stations=sorted(vent_rows)
    vent_bounds={}
    for yy,row in vent_rows.items():
        mini=min(p.x for p in row); maxi=max(p.x for p in row)
        vent_bounds[yy]=(mini,maxi,max(p.z for p in row if abs(p.x-mini)<.0001),
                         max(p.z for p in row if abs(p.x-maxi)<.0001))
    def deck(u,v,h):
        y = -65+u
        def cross(yy):
            mini,maxi,zf,zb=vent_bounds[yy]
            t = .535+v/30
            return Vector((mini+(maxi-mini)*t,yy,zf+(zb-zf)*t+.62*math.sin(math.pi*t)*(1-.22*(abs(yy)/90)**2)+h))
        lo = max(s for s in stations if s<=y)
        hi = min(s for s in stations if s>=y)
        return cross(lo) if lo==hi else cross(lo).lerp(cross(hi),(y-lo)/(hi-lo))

    # A thumb saddle wraps ONE existing moving vane. Its skirt passes down both
    # faces of that vane, so the saddle does not bridge across a second vane.
    def oval(cx,cy,rx,ry):
        return [(cx+rx*math.copysign(abs(math.cos(a))**.65,math.cos(a)),
                 cy+ry*math.copysign(abs(math.sin(a))**.65,math.sin(a)))
                for a in [2*math.pi*i/48 for i in range(48)]]
    def saddle_ring(w,d,z):
        return [deck(u,v,z) for u,v in oval(-6.,-3.68,w/2,d/2)]
    tube("R7 air control | finger saddle with captured vane clip",
         [saddle_ring(w,d,z) for w,d,z in ((5.8,.89,-.87),(6.25,1.29,-.47),(7.6,2.49,-.19),(7.65,2.58,.10),
                                           (7.38,2.48,.32),(6.85,2.11,.39))],
         [alloy,rubber],[0,0,0,1,1])
    for pos in (-2.15,-1.08,0,1.08,2.15):
        def rib(w,d,z):
            return [deck(u,v,z) for u,v in oval(-6+pos,-3.68,w/2,d/2)]
        tube("R7 air control | thumb serration",
             [rib(.25,1.75,.28),rib(.26,1.65,.43),rib(.13,1.48,.49)], [rubber],[0,0])

    # Rolled rectangular demist mouths. Their complete mounting faces follow the
    # fitted, removable shelf, with a true opening through to the existing blades.
    def rounded(w,h,r):
        result=[]
        for x,y,start in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),
                          (-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            for j in range(9):
                angle=math.radians(start+j*90/8)
                result.append((x+r*math.cos(angle),y+r*math.sin(angle)))
        # Subdivide long straight edges to track the curved sill.
        pts=[]
        for p,q in zip(result,result[1:]+result[:1]):
            count=max(1,math.ceil(math.dist(p,q)/1.25))
            pts.extend((p[0]+(q[0]-p[0])*k/count,p[1]+(q[1]-p[1])*k/count) for k in range(count))
        return pts
    for yl,yr in [(-147,-119),(-63,-22),(22,63),(119,147)]:
        yc=(yl+yr)*.5
        shelf=bpy.data.objects["Instrument joint | removable demist shelf "+str(1 if yc<-103 else 3 if yc>103 else 2)]
        # Each covered opening is on a 0.60 to 0.78 fore-aft interval. Use
        # vertices on this ship's current parent rather than the unfitted source sheet.
        bounds={}
        for v in shelf.data.vertices:
            p=shelf.matrix_world@v.co
            bounds.setdefault(round(p.y,3),[]).append(p)
        def sill_at(y,t):
            lo=max(k for k in bounds if k<=y)
            hi=min(k for k in bounds if k>=y)
            def row(k):
                pts=bounds[k]
                x0=min(p.x for p in pts); x1=max(p.x for p in pts)
                z0=max(p.z for p in pts if abs(p.x-x0)<.006)
                z1=max(p.z for p in pts if abs(p.x-x1)<.006)
                return Vector((x0+(x1-x0)*t,k,z0+(z1-z0)*t+.16*math.sin(math.pi*t)))
            return row(lo) if hi==lo else row(lo).lerp(row(hi),(y-lo)/(hi-lo))
        mid=sill_at(yc,1).x-sill_at(yc,0).x
        contour=rounded(yr-yl,.18*mid,.47)
        sections=[]
        # The two 41 cm apertures have a shallower shelf above their fixed vanes.
        # Their lower hem rolls back towards the well wall to clear the blade ends.
        lower_hem=(.025,-.155) if yr-yl==41 else (-.09,-.30)
        for expand,z in ((.96,-.10),(.96,.08),(.86,.20),(.55,.27),(.13,.27),(-.02,.13),lower_hem):
            loop=[]
            for u,v in contour:
                y=yc+u*(1+expand*2/(yr-yl))
                t=.69+v/mid*(1+expand*2/(mid*.18))
                loop.append(sill_at(y,t)+Vector((0,0,z)))
            sections.append(loop)
        # Keep the narrow crest satin, while the flat land and inside return
        # carry the same low-gloss anodise as the louvres they surround.
        tube("R7 demist | rolled outlet flange "+str(yl),sections,[edge,alloy,anodised],
             [0,2,1,2,2,2,0],close=True)
    centre=bpy.data.objects["Instrument joint | removable demist shelf 2"]
    # Spread each bow-foot load into the crown of the plenum. The return is a
    # closed, tapered pressing; its inner edge is buried beneath the existing
    # shoe. Stop at the rubber rebate rather than making contact with the glass.
    for cy in (-75.658,78.166):
        contour=rounded(12.85,15.7,1.75)
        collars=[]
        for inset,level in ((0.,-.12),(0.,.07),(.13,.18),(.31,.27),(.59,.32),
                             (.94,.32),(1.31,.22),(1.51,-.09)):
            loop=[]
            for u,v in contour:
                x=906.20+u*(1-2*inset/12.85)
                y=cy+v*(1-2*inset/15.7)
                loop.append((x,y,hit(centre,x,y)+level))
            collars.append(loop)
        tube("R7 demist | flanged bow foot doubler "+str(round(cy)),
             collars,[edge,alloy,casting],[0,2,1,2,2,2,2,0],close=True)
    # The two service joints have an underlap set deep in the old plenum.
    # Bridge the gap with an actual compressed seal that catches diffuse light
    # just below the adjacent surfaces, including the slope down to the wing.
    for side in (-1,1):
        y=103*side
        other=bpy.data.objects["Instrument joint | removable demist shelf "+("1" if side==-1 else "3")]
        inner_y=y-side*.42; outer_y=y+side*.42
        # Sample the shared length. Panel corners fold down beyond this interval.
        rings=[]
        for j in range(65):
            x=876.70+(911.9-876.70)*j/64
            zi=hit(centre,x,inner_y)
            zo=hit(other,x,outer_y)
            loop=[]
            for dy,dz in ((-.315,-.70),(-.315,-.27),(-.238,-.215),
                          (0.,-.200),(.238,-.215),(.315,-.27),(.315,-.70)):
                f=.5+dy/.84
                loop.append((x,y+dy*side,zi+(zo-zi)*f+dz))
            rings.append(loop)
        tube("R7 demist | compressible panel joint "+str(side),rings,[edge],[0]*(len(rings)-1))
    bpy.context.view_layer.update()
    return group

"""Form the side-console shoulder against the real K-01 pressure shell, in hull cm."""
import math
import json
import sys
from functools import lru_cache
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


GROUP="R13 | Console-to-wall shoulder closures"
BREAKS=(739.8,821.4)


def build():
    if GROUP in bpy.data.collections:
        raise ValueError("Console shoulders already fitted")
    group=bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    mats=bpy.data.materials
    palette=(mats["Cabin | warm grey glass-reinforced trim"],
             mats["Cabin | dark olive service panel"],
             mats["Cabin | charcoal anodised rail"],
             mats["Cabin | compressed shadow seal"],
             mats["Cabin | champagne anodised retainer"])
    deps=bpy.context.evaluated_depsgraph_get()
    body_names=("Hull lining | CockpitLowerPressureSkin","Hull lining | CockpitWindowReturn","Hull lining | CockpitWallReturn",
                "Quarter light return | formed inner cheek")
    hosts=[o.evaluated_get(deps) for o in bpy.context.scene.objects
           if o.type=="MESH" and o.name.startswith(body_names)]
    lower=[o.evaluated_get(deps) for o in bpy.context.scene.objects if o.name.startswith("Lower sill | pressed and hemmed")]
    # The live pressure-junction ribs are retained original actors. The stock
    # author display file includes some, but never duplicates these two ribs.
    here=Path(__file__).resolve().parent
    sys.path.insert(0,str(here.parent/"fit"))
    from door_glass_clearance import native_triangles
    source=json.loads((here.parents[2]/"SourceData/import-manifest.json").read_bytes())["parts"]
    ribs={}
    for name,tris in native_triangles([r for r in source if r["id"] in {"part_00127","part_00128"}]).items():
        vs=(tris*[1,-1,1]).reshape(-1,3)
        ribs[-1 if name=="part_00128" else 1]=BVHTree.FromPolygons(vs,[tuple(range(i,i+3)) for i in range(0,len(vs),3)],all_triangles=True)

    def sweep(name, sections, slots, face_slots=None):
        n=len(sections[0])
        faces=[]
        ids=[]
        for i in range(len(sections)-1):
            for j in range(n):
                a=i*n+j
                b=i*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
                ids.append(face_slots(i,j) if face_slots else slots[j])
        faces.extend((tuple(reversed(range(n))),tuple(range((len(sections)-1)*n,len(sections)*n))))
        ids.extend((slots[0],slots[0]))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([p for profile in sections for p in profile],[],faces)
        for material in palette:
            mesh.materials.append(material)
        mesh.polygons.foreach_set("material_index",ids)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            poly.use_smooth=len(poly.vertices)==4
            k=max(range(3),key=lambda i:abs(poly.normal[i]))
            u,v=((1,2),(0,2),(0,1))[k]
            for li in poly.loop_indices:
                p=mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv=(p[u]/22.,p[v]/22.)
        mesh.set_sharp_from_angle(angle=math.radians(42))
        ob=bpy.data.objects.new(name,mesh)
        group.objects.link(ob)
        return ob

    def cast(ob,pt,axis):
        m=ob.matrix_world
        inv=m.inverted()
        ok,p,_,_=ob.ray_cast(inv@Vector(pt),(inv.to_3x3()@Vector(axis)).normalized())
        return m@p if ok else None

    def lerp(table,x):
        for (a,lo),(b,hi) in zip(table,table[1:]):
            if x<=b:
                return lo+(hi-lo)*(x-a)/(b-a)
        return table[-1][1]

    for side,tag in ((-1,"Starboard"),(1,"Port")):
        base=bpy.data.objects["Side console | formed cabin return"+("" if side<0 else ".001")].evaluated_get(deps)
        def wall_at(x,z,include_liner=False):
            start=(x,side*155,z);direction=(0,side,0)
            hits=[cast(h,start,direction) for h in (hosts+lower if include_liner else hosts)]
            rib,_,_,_=ribs[side].ray_cast(Vector(start),Vector(direction))
            ys=[abs(p.y) for p in [*hits,rib] if p is not None and abs(p.y)>184.]
            if not ys or min(ys)>303:
                raise ValueError(f"{tag} opaque pressure shell missing at {x}/{z}: {ys}")
            return min(ys)
        @lru_cache(None)
        def section(x):
            # Pick the top and then the *outer* bearing face on the actual
            # formed console profile. It is not a constant-width extrusion.
            center_y=lerp(((665,157),(724,171),(790,184),(858,203),(905,204)),x)
            crest=cast(base,(x,side*(center_y+4.2),170),(0,0,-1))
            if crest is None:
                raise ValueError(f"{tag} console crest missing at X{x}")
            notch=max(0.,min(1.,(x-808)/16.,(859-x)/17.))
            notch=notch*notch*(3.-2.*notch)
            zi=crest.z-2.15-4.2*notch
            inner=cast(base,(x,side*(center_y+27),zi),(0,-side,0))
            if inner is None:
                raise ValueError(f"{tag} console outside face missing at X{x}")
            # The skin under the old A-pillar turns away from the wing. Follow
            # it down under the actual window; neither pane is used as a mount.
            zo=lerp(((665.,105.8),(742.,105.8),(755.,105.8),
                     (790.,105.8),(835.,96.20),(866.,93.45),(887.,90.7)),x)
            return abs(inner.y),zi,wall_at(x,zo)-.10,zo

        def top(x,f,dx=0.,dz=0.):
            a,za,b,zb=section(x)
            # A curved change of pitch enters the panel at the inner bearing,
            # then flattens into the shell heel in lieu of the old visible void.
            t=f*f*(3.-2.*f)
            z=za+(zb-za)*t-.65*math.sin(math.pi*f)**2
            # A single shallow draw stiffens the removable middle field. Its
            # ends die before the two access joints and meet them tangentially.
            e=max(0.,min(1.,(x-744.)/12.,(816.-x)/12.))
            e=e*e*(3.-2.*e)
            s=max(0.,min(1.,(f-.36)/.20,(.88-f)/.18))
            z-=1.12*e*s*s*(3.-2.*s)
            return (x+dx,side*(a+(b-a)*f),z+dz)

        fvals=(0,.008,.020,.043,.08,.14,.22,.34,.48,.62,.75,.86,.925,.965,.984,.994,1.)
        lands=(.12,.26,.42,.53,.52,.42,.33,.24,.21,.20,.23,.31,.42,.44,.37,.26,.14)
        # Three board-length access skins, each retaining a real folded
        # cross-section. The two intervening seams expose their sprung splice.
        for panel,(lo,hi) in enumerate(((665.45,BREAKS[0]-.16),(BREAKS[0]+.16,BREAKS[1]-.16),
                                        (BREAKS[1]+.16,887.38))):
            xs=sorted({lo,lo+.16,lo+.43,lo+.85,hi-.85,hi-.43,hi-.16,hi,
                       *(x for x in range(math.ceil(lo+1),math.floor(hi-1)+1,2)),
                       *(x for x in (704.9,712.9,739.9,746.,753.9,754.95,755.12,756.4,787.8,789.9,790.2,858.05)
                         if lo+.85<x<hi-.85)})
            sections=[]
            for x in xs:
                # The port and starboard wall profiles are measured separately.
                a,_,b,_=section(x)
                gutter=(b-a)
                edge=min(1.,(x-lo)/.83,(hi-x)/.83)
                lip=-.18*(1-edge)**2
                pts=[top(x,f,dz=h+lip) for f,h in zip(fvals,lands)]
                # Recessed, dark contact roll tucked into the original wall.
                pts.extend([top(x,1+.14/gutter,dz=-.06),top(x,1+.14/gutter,dz=-.36),
                            top(x,1-.29/gutter,dz=-.61)])
                pts.extend(top(x,f,dz=h-.82) for f,h in reversed(tuple(zip(fvals[1:-1],lands[1:-1]))))
                pts.extend([top(x,-.04/gutter,dz=-.62),top(x,-.26/gutter,dz=-.49),
                            top(x,-.25/gutter,dz=-.13)])
                sections.append(pts)
            count=len(sections[0])
            finish=0 if panel!=1 else 1
            slots=[finish]*16+[3,3,2]+[2]*(count-22)+[3,3,2]
            assert len(slots)==count
            ob=sweep(tag+" | "+("aft equipment shoulder","pillar service tray","forward sill shoulder")[panel],
                     sections,slots)
            if panel==1:
                tray=ob

        # Four captive studs go into the field-service panel, in its landed
        # edge outside the draw. Cut the driver slot into each crown profile.
        bpy.context.view_layer.update()
        for x in (748.2,813.2):
            for f in (.20,.82):
                _,y,_=top(x,f)
                ok,p,n,_=tray.ray_cast(Vector((x,y,164)),Vector((0,0,-1)))
                if not ok: raise ValueError("Missing service-panel fastener land")
                n.normalize()
                if n.z<0:n=-n
                u=(Vector((1,0,0))-n*n.x).normalized()
                v=n.cross(u).normalized()
                rows=[]
                for a in (-.824,-.78,-.70,-.55,-.30,-.155,-.105,.105,.155,.30,.55,.70,.78,.824):
                    w=math.sqrt(.83**2-a*a)
                    cut=.052 if abs(a)<.14 else .205
                    profile=((-w,-.065),(-w,.036),(-w*.96,.126),(-w*.87,.161),
                             (-w*.72,.207),(-w*.58,cut),(w*.58,cut),(w*.72,.207),
                             (w*.87,.161),(w*.96,.126),(w,.036),(w,-.065))
                    rows.append([p+u*a+v*b+n*d for b,d in profile])
                sweep(tag+f" | captive service fastener {int(x)} {round(f*100)}",rows,
                      (2,2,4,2,2,2,2,2,4,2,2,2))

        for x in BREAKS:
            rows=[]
            for f in fvals:
                section2=[(-1.32,-.63),(-1.31,-.43),(-1.05,-.40),(-.90,-.70),(-.40,-.75),
                          (-.22,-.56),(.22,-.56),(.40,-.76),(.90,-.70),(1.05,-.42),
                          (1.32,-.44),(1.32,-.64),(.78,-.98),(-.78,-.98)]
                rows.append([top(x,f,dx=du,dz=dz) for du,dz in section2])
            sweep(tag+f" | pressed splice and panel gasket {int(x)}",rows,[3]*12+[2,2])

        # The driver-facing web wraps the bottom of the tray into a formed
        # hoof, with a convex knuckle front and a rolled, inward-turning hem.
        # Its lower inner corner bears on the existing console upright at Z33.
        xf=666.10
        ya,za,yb,zb=section(xf)
        outline=[(0.,.18),(.045,.72),(.12,.85),(.3,.82),(.51,.56),(.72,.40),
                 (.88,.39),(.97,.22),(1.,-.07)]
        depth_profile=((0.,0.),(.012,-.12),(.045,-.35),(.10,-.25),(.35,.05),
                       (.68,.13),(.84,.08),(.91,-.13),(.955,-.20),(.985,-.03),(1.,.09))
        rows=[]
        for u,bulge in depth_profile:
            coords=[]
            for f,edge in outline:
                bottom=32.98+6.0*(1-f)**2
                upper=top(xf,f)[2]-.42
                z=bottom+(upper-bottom)*u
                # Turn into the real plinth and sit under the rim of the cover.
                x=xf+.42+7.5*(1-u)**2+.65*math.sin(math.pi*f)**2+bulge
                outer=wall_at(x,z,True)-.14
                y=ya+(outer-ya)*f+(.40-1.05*math.sin(math.pi*f))*(1-u)
                coords.append((x-edge,side*y,z))
            row=coords+[(x+1.02,y,z) for x,y,z in reversed(coords)]
            rows.append(row)
        sweep(tag+" | rolled aft end cheek and lower return",rows,
              [0]*(len(outline)-1)+[2]+[2]*(len(outline)-1)+[2])

        # Dark socketed tabs carry the accessible cover at the end nearest to
        # the windscreen sill. Both the side skin and console provide a seat.
        for x,w in ((669.,2.9),(778.,2.65),(883.4,2.45)):
            rows=[]
            for f in (0.,.01,.025,.06,.12,.23,.44,.66,.84,.94,.977,.99,1.):
                shoulder=(1-min(1,min(f,1-f)*8))
                profile=((-w,-.31),(-w,-.64),(-w*.80,-.91),(-w*.60,-.97),
                         (-w*.37,-1.28),(-w*.30,-2.55),(w*.30,-2.55),
                         (w*.37,-1.28),(w*.60,-.97),(w*.80,-.91),(w,-.64),(w,-.31))
                rows.append([top(x,f+(f-.5)*.005*shoulder,dx=du,dz=dz-.28) for du,dz in profile])
            sweep(tag+f" | under-tray bearing channel {int(x)}",rows,[2]*len(profile))
    return group

"""K-01 upper instrument mounting, side cheeks and demister access covers, in cm."""
import math

import bmesh
import bpy
from mathutils import Vector


def build():
    group = bpy.data.collections.new("K01 | instrument and pressure-shell junctions")
    bpy.context.scene.collection.children.link(group)
    paint = bpy.data.materials["Instrument bridge | blue graphite powder coat"]
    zinc = bpy.data.materials["Instrument bridge | zinc passivated web"]
    alloy = bpy.data.materials["Instrument bridge | bare machined flange"]
    steel = bpy.data.materials["Instrument bridge | turned stainless"]

    def finish(name, color, rough, metal):
        mat = bpy.data.materials.new("Instrument joint | " + name)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Metallic"].default_value = metal
        bs.inputs["Roughness"].default_value = rough
        # Work in ship centimetres: the pressed primer has a fine orange peel,
        # while the flex jackets carry a finer speckle, without mottling colour.
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        tex=nodes.new("ShaderNodeTexCoord")
        noise=nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=15.0 if metal>.3 else 28.0
        noise.inputs["Detail"].default_value=2.2
        links.new(tex.outputs["Object"],noise.inputs["Vector"])
        relief=nodes.new("ShaderNodeBump")
        relief.inputs["Distance"].default_value=.009 if metal>.3 else .015
        relief.inputs["Strength"].default_value=.23
        links.new(noise.outputs["Fac"],relief.inputs["Height"])
        links.new(relief.outputs["Normal"],bs.inputs["Normal"])
        response=nodes.new("ShaderNodeMapRange")
        response.inputs["To Min"].default_value=rough-.075
        response.inputs["To Max"].default_value=rough+.075
        links.new(noise.outputs["Fac"],response.inputs["Value"])
        links.new(response.outputs[0],bs.inputs["Roughness"])
        return mat

    lining = finish("satin olive chromate internal pressing", (.185,.219,.187), .56,.42)
    rubber = finish("extruded EPDM", (.019,.025,.026), .66,.03)
    tracer = finish("faded ochre cable sleeve", (.38,.225,.066), .52,.09)

    def obj(name, vertices, faces, mat, bevel=0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(vertices, [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        item = bpy.data.objects.new("Instrument joint | " + name, me)
        group.objects.link(item)
        me.materials.append(mat)
        if bevel:
            fillet = item.modifiers.new("Tool radius", "BEVEL")
            fillet.width = bevel
            fillet.segments = 3
            fillet.affect = 'EDGES'
            normal = item.modifiers.new("Planar lands", "WEIGHTED_NORMAL")
            normal.keep_sharp = True
        return item

    def extrusion(name, rows, mat, bevel=0):
        n = len(rows[0])
        faces = [tuple(reversed(range(n))),tuple(range(n*(len(rows)-1), n*len(rows)))]
        for i in range(len(rows)-1):
            for j in range(n):
                k = (j+1)%n
                faces.append((i*n+j, i*n+k, (i+1)*n+k,(i+1)*n+j))
        return obj(name, [p for row in rows for p in row], faces, mat, bevel)

    def pin(name, center, axis, zrad, mat, sides=32):
        a = Vector(axis).normalized()
        u = a.cross(Vector((0,0,1)) if abs(a.z)<.8 else Vector((0,1,0))).normalized()
        v = a.cross(u)
        p = Vector(center)
        rings = [[p+a*d+(u*math.cos(k*math.tau/sides)+v*math.sin(k*math.tau/sides))*r
                  for k in range(sides)] for d,r in zrad]
        part = extrusion(name,rings,mat)
        for face in list(part.data.polygons)[2:]:
            face.use_smooth = sides>8
        return part

    def lead(name, path, radius, mat):
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions = "3D"
        data.resolution_u = 14
        data.bevel_depth = radius
        data.bevel_resolution = 4
        spline = data.splines.new("BEZIER")
        spline.bezier_points.add(len(path)-1)
        for point,co in zip(spline.bezier_points,path):
            point.co = co
            point.handle_left_type = point.handle_right_type = "AUTO"
        item = bpy.data.objects.new("Instrument joint | "+name, data)
        group.objects.link(item)
        data.materials.append(mat)

    # Channel flanges genuinely turn around the two ends. The large oval is an
    # aperture through the pressed web with a rolled rim, open to the loom behind.
    def oval(u0,u1,h,r):
        result=[]
        for center,start in ((u1-r,-90),(u0+r,90)):
            for k in range(21):
                theta=math.radians(start+9*k)
                result.append((center+r*math.cos(theta),h*math.sin(theta)))
        return result

    for side,label in [(1,"port"),(-1,"starboard")]:
        def world(x,y,z):
            return Vector((x,side*y,z))

        # Habitable side contains the instrument front. A shallow draw spans the
        # pressure-side cavity behind it and terminates against the side cabinet.
        def mount(u,h,d):
            return world(873.0-10.6*u+.104*h+d, 78.7+50*u,94.5+22*u+h)

        hull_section=[(-20,3.4),(-19,1.0),(-16,0),(12,0),(15,2.5),(15.5,5),
                      (15,5.4),(14.2,3),(11.9,.66),(-15.6,.66),(-18.4,1.65),(-19.4,3.8)]
        # Backpan sits between the central cheek and each outboard instrument.
        # Its aft edge is pressed into a hem rather than a sharp sheet edge.
        pan_rows=[[mount(u,h,8.4+d+.85*math.sin(math.pi*u)) for h,d in hull_section]
                  for u in (0,.06,.20,.38,.64,.87,1.)]
        extrusion(label+" formed wiring tray", pan_rows, lining,.16)

        # A continuous drawn brace: face with oval lightening aperture, pierced
        # wall, inward swage, and two return flanges with transverse end pads.
        outside=oval(.00,1.00,6.8,.09)
        aperture=oval(.19,.80,3.5,.073)
        inner=oval(.205,.785,3.04,.065)
        rings=[[mount(u,h,d) for u,h in coords] for coords,d in
               ((outside,1),(outside,-.13),(aperture,-.13),(inner,.95),(inner,1.62))]
        count=len(outside)
        faces=[(i*count+j,i*count+(j+1)%count,(i+1)*count+(j+1)%count,(i+1)*count+j)
               for i in range(len(rings)-1) for j in range(count)]
        brace=obj(label+" drawn outrigger with pierced return",sum(rings,[]),faces,paint,.12)
        brace.data.materials.append(alloy)
        for f in brace.data.polygons:
            if 2*count<=f.index<3*count:
                f.material_index=1
        for u in (.07,.93):
            rows=[[mount(t,h,d) for h,d in [(-5.3,-.03),(5.3,-.03),(5.3,8.9),(-5.3,8.9)]]
                  for t in (u-.032,u+.032)]
            extrusion(label+" captive anchor boss",rows,zinc,.4)
            p=mount(u,0,-.18)
            pin(label+" captive washer",p,(-1,0,.11),[(0,1.44),(.24,1.42)],alloy)
            pin(label+" socket cap",p,(-1,0,.11),[(.22,1.06),(.66,.9)],steel,6)
            pin(label+" broached recess",p,(-1,0,.11),[(.659,.47),(.675,.42)],rubber,6)
        # Two independent branches from a side-facing bulkhead union at the
        # instrument to a grommet entering the backpan. Both are retained.
        for line in range(2):
            dz=line*2.65
            cable=[mount(.015,11+dz,3.6),mount(.18,10.3+dz,3.0),mount(.33,6.2+dz,2.9),
                   mount(.45,-.7+dz,3.1),mount(.57,-3.4+dz,3.45),mount(.75,-5.9+dz,4.1),
                   mount(.85,-8+dz,5.5),mount(.86,-8.8+dz,9.25)]
            lead(label+" curved instrument service lead",cable,.78 if not line else .60,rubber)
            axis=(cable[1]-cable[0]).normalized()
            pin(label+" union hex",cable[0],axis,[(-.95,1.78),(.68,1.78)],zinc,6)
            pin(label+" strain relief",cable[0],axis,[(.64,1.22),(1.4,1.19),(3.3,.81)],rubber)
            pin(label+" identification sleeve",cable[0],axis,[(3.2,.845),(4.15,.85)],tracer)
            pin(label+" backpan entry grommet",cable[-1],(-1,0,0),[(0,1.35),(.65,1.32)],rubber)
        for t in (.23,.69):
            # Rolled clips close around the rear harness. The offset tab bolts
            # to the backpan and the inner end returns clear of the moving cable.
            h=8.5 if t<.3 else -4.6
            rows=[[mount(u,h+dh,dp) for dh,dp in ((-2,10.05),(-2,3.0),(-1.25,2),(2.7,2),
                   (3.4,3.0),(3.4,10.05),(2.94,10.05),(2.91,3.3),(2.5,2.55),(-1,2.55),(-1.46,3.3),(-1.5,10.05))] for u in (t-.014,t+.014)]
            extrusion(label+" conduit retainer",rows,alloy,.14)

        # The demister panel overlaps the upper turn of the wiring tray.
        # Its front lip is a separate 11 cm drop. Bolt the slotted saddle
        # through that return, and rivet the two splayed feet to the tray.
        staple=[(868.8,126.9),(869.7,125.7),(874.5,125.7),(875.5,126.8),
                (876.25,134.1),(875.66,134.24),(874.89,127.28),
                (874.30,126.52),(870.0,126.52),(869.31,127.28)]
        outline=[(878.3,116.3),(878.8,118.1),(880.0,120.5),
                 (875.45,131.7),(874.57,132.1),(878.65,120.6),(877.65,118.4),(877.15,116.5)]
        def wing_strap(sy, points, name, material, half):
            rows=[[world(x,sy+offset,z) for x,z in points] for offset in (-half,half)]
            return extrusion(label+" "+name,rows,material,.23)
        wing_strap(103,outline,"splayed demister support",zinc,2.7)
        # Cleat sits immediately behind the real front return. Its two
        # screws face the pilot through the removable return.
        wing_strap(103,staple,"turned pickup for demister lip",paint,3.4)
        for sy in (101.15,104.85):
            x=881.0-(sy-93)*17/33
            p=world(x-.07,sy,130.4)
            pin(label+" upper flange isolating cup",p,(-1,0,0),[(0,.87),(.26,.94)],rubber)
            pin(label+" upper flange captive head",p,(-1,0,0),[(.23,.72),(.40,.68)],zinc,18)
            pin(label+" upper flange socket",p,(-1,0,0),[(.399,.31),(.414,.29)],rubber,6)

        # Plug enters a formed vertical land in the removable pan. The bend
        # follows the available cavity outward so its connector can be undone.
        gusset=[(10.9,9.90),(12.0,7.0),(12.1,2.0),(11.0,.7),(4.7,.7),
                (3.6,2.0),(3.6,9.90),(4.25,9.90),(4.25,2.5),(5.0,1.46),
                (10.6,1.46),(11.4,2.4),(11.3,6.8),(10.35,9.90)]
        extrusion(label+" removable connector land",[[mount(u,h,d) for h,d in gusset] for u in (.35,.50)],lining,.25)
        plug=mount(.425,8.3,1.2)
        aim=Vector((-.95,-side*.26,-.18)).normalized()
        pin(label+" pass-through connector panel nut",plug,aim,[(-.6,2.4),(.8,2.42)],zinc,6)
        pin(label+" keyed shell collar",plug,aim,[(.75,1.92),(.96,2.05),(2.15,2.05),(2.43,1.68)],alloy)
        pin(label+" locking connector backshell",plug,aim,[(2.38,1.70),(2.71,1.83),(4.16,1.83),(4.7,1.29)],paint,12)
        pin(label+" crimped ferrule",plug,aim,[(4.65,1.28),(5.65,1.30),(6.0,1.04)],zinc)
        start=plug+aim*5.90
        end=mount(.79,-1.5,9.35)
        path=[start,start+aim*2.4,mount(.395,3.0,-6.1),mount(.48,-2.20,-6.75),
              mount(.59,-1.95,-4.25),mount(.64,-.30,-1.9),
              mount(.67,.1,2.0),mount(.725,-.65,6.70),end]
        lead(label+" shielded data service loop",path,.86,rubber)
        pin(label+" flexible exit tail",start,aim,[(0,1.14),(.28,1.20),(1.8,1.12),(3.15,.87)],rubber)
        pin(label+" ochre witness crimp",start,aim,[(.34,1.22),(.82,1.22)],tracer)
        pin(label+" data return grommet",end,(-1,0,0),[(0,1.42),(.68,1.4)],rubber)

    # Split the original pressed glare shelf along two flange stations. Cutting
    # the actual shared sheet preserves its outlets, sightline and glass rebate.
    cover=bpy.data.objects["Sill | developed anti-glare surface"]
    intervals=[(-210,-103.29),(-102.71,102.71),(103.29,210)]
    for idx,(low,high) in enumerate(intervals):
        data=cover.data.copy()
        bm=bmesh.new()
        bm.from_mesh(data)
        for yl,normal in ((low,(0,-1,0)),(high,(0,1,0))):
            intersect=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                    plane_co=(0,yl,0),plane_no=normal,dist=.0001,clear_outer=True)
            cut_edges=[e for e in intersect["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if cut_edges:
                new=bmesh.ops.extrude_edge_only(bm,edges=cut_edges)
                lip=[v for v in new["geom"] if isinstance(v,bmesh.types.BMVert)]
                for v in lip:
                    v.co.z-=1.15
        bm.to_mesh(data)
        bm.free()
        item=bpy.data.objects.new("Instrument joint | removable demist shelf "+str(idx+1),data)
        group.objects.link(item)
        item.matrix_world=cover.matrix_world.copy()
        item["service_part"]="removable felt-faced demister access panel"
        bevel=item.modifiers.new("Turned cover perimeter","BEVEL")
        bevel.width=.12
        bevel.segments=3
    cover.hide_render=True
    cover.hide_set(True)
    for side in (-1,1):
        y=103*side
        # Original design surface at this exact press station, front and rear.
        start=Vector((875.85,y,137.67))
        end=Vector((912.45,y,148.70))
        rows=[[p+Vector((0,a,z)) for a,z in [(-2,-1.29),(2,-1.29),(2,-1.62),(-2,-1.62)]]
              for p in (start,end)]
        extrusion("sill joint underlap",rows,rubber,.12)
        for t in (.21,.85):
            p=start.lerp(end,t)
            p.z+=.16*math.sin(t*math.pi)
            p.y+=2.45*side
            # The existing skin drops toward the outboard direction.
            p.z-=.56*(1-t)
            axis=Vector((-.29,side*.16,.95)).normalized()
            pin("demister captive cup",p,axis,[(-.15,.96),(.17,.9)],alloy)
            pin("blackened quarter turn",p,axis,[(.12,.71),(.21,.67)],paint,12)

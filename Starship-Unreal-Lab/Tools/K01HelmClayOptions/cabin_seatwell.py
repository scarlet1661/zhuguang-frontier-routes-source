"""Tailored cushions, restrained webbing, seat runners and heel troughs in hull cm."""
import math

import bpy
import bmesh
from mathutils import Vector


def build(scene):
    group = bpy.data.collections.new("Pilot station | seat fittings and footwell")
    scene.collection.children.link(group)
    materials = bpy.data.materials
    textile = materials["Seat | blue graphite aviation twill"]
    steel = materials["Retainer | hard satin edge"]
    alloy = materials["Frame | anthracite anodised aluminium"]
    rubber = materials["Rebate | EPDM"]
    enamel = materials["Avionics finish | cold charcoal hard anodise"]
    thread = materials["Shroud | charcoal thread"]

    def material(name, color, roughness, metallic=0):
        m = materials.new(name)
        m.diffuse_color = (*color, 1)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs.name = "Surface"
        output = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bs.outputs[0],output.inputs[0])
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Roughness"].default_value = roughness
        bs.inputs["Metallic"].default_value = metallic
        return m

    belt = material("Restraint | moss grey woven polyester", (.093, .104, .077), .73)
    bs = belt.node_tree.nodes["Surface"]
    bs.inputs["Sheen Weight"].default_value = .30
    tree=belt.node_tree
    n,wire=tree.nodes.new,tree.links.new
    tc=n("ShaderNodeUVMap");tc.uv_map="Loom | centimetres"
    def yarn(direction,frequency):
        node=n("ShaderNodeTexWave");node.bands_direction=direction
        node.inputs["Scale"].default_value=frequency
        wire(tc.outputs["UV"],node.inputs["Vector"])
        return node.outputs["Fac"]
    warp=yarn("X",4.8);weft=yarn("Y",6.3);ribs=yarn("X",.67)
    stitch=n("ShaderNodeMath");stitch.operation="MULTIPLY"
    wire(warp,stitch.inputs[0]);wire(weft,stitch.inputs[1])
    tex=n("ShaderNodeMath");tex.operation="MULTIPLY_ADD"
    wire(ribs,tex.inputs[0]);tex.inputs[1].default_value=.62;wire(stitch.outputs[0],tex.inputs[2])
    tint=n("ShaderNodeValToRGB")
    for elem,col in zip(tint.color_ramp.elements,((.046,.050,.037,1),(.131,.143,.107,1))):
        elem.color=col
    wire(tex.outputs[0],tint.inputs[0]);wire(tint.outputs[0],bs.inputs["Base Color"])
    bump=n("ShaderNodeBump");bump.inputs["Distance"].default_value=.022
    bump.inputs["Strength"].default_value=.38
    wire(tex.outputs[0],bump.inputs["Height"]);wire(bump.outputs[0],bs.inputs["Normal"])
    ochre = material("Restraint | tab identification weave", (.32,.163,.042), .79)

    def mesh(name, vertices, faces, mat, smooth=False, bevel=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(vertices, [], faces)
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(data)
        bm.free()
        data.materials.append(mat)
        data.update()
        obj = bpy.data.objects.new(name, data)
        group.objects.link(obj)
        for face in data.polygons:
            face.use_smooth = smooth
        if bevel:
            mod = obj.modifiers.new("Tool radius", "BEVEL")
            mod.width, mod.segments = bevel, 3
            mod.harden_normals = True
            obj.modifiers.new("Planar normals", "WEIGHTED_NORMAL")
        return obj

    def shell(name, sections, mat, smooth=False, bevel=0):
        n = len(sections[0])
        faces = [tuple(reversed(range(n)))]
        for j in range(len(sections)-1):
            for i in range(n):
                a, b = j*n+i, j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        faces.append(tuple(range((len(sections)-1)*n,len(sections)*n)))
        return mesh(name,[p for row in sections for p in row],faces,mat,smooth,bevel)

    def line(name, points, r, mat, close=False):
        path = bpy.data.curves.new(name, "CURVE")
        path.dimensions, path.bevel_depth, path.bevel_resolution = "3D", r, 3
        spine = path.splines.new("POLY")
        spine.points.add(len(points)-1)
        for p,v in zip(spine.points,points):
            p.co = (*v,1)
        spine.use_cyclic_u=close
        obj = bpy.data.objects.new(name,path)
        group.objects.link(obj)
        path.materials.append(mat)
        return obj

    def section(name,x0,x1,shape,mat,r=.12):
        return shell(name,[[(x,y,z) for y,z in shape] for x in (x0,x1)],mat,bevel=r)

    def disk(name,center,axis,rad,height,mat):
        c = Vector(center)
        n = Vector(axis).normalized()
        u = n.cross(Vector((0,1,0)) if abs(n.y)<.9 else Vector((1,0,0))).normalized()
        v = n.cross(u)
        return shell(name,[[c+n*h+radius*(u*math.cos(t*math.tau/32)+v*math.sin(t*math.tau/32))
                            for t in range(32)] for h,radius in ((-.05,rad*.89),(.04,rad),(height*.78,rad),(height,rad*.87))],
                     mat,True)

    def rounded_rect(a,b,k,n=8):
        pts=[]
        for x,y,t0 in ((a-k,b-k,0),(-a+k,b-k,90),(-a+k,-b+k,180),(a-k,-b+k,270)):
            for j in range(n):
                t=math.radians(t0+j*90/(n-1))
                pts.append((x+k*math.cos(t),y+k*math.sin(t)))
        return pts

    # Only the primary cushions and the stock rectangular underpan are replaced.
    # The original structural spine, side hinges and rear headrest panel stay.
    originals=[62,63,65,66,67,68,70,71,72,73,74]
    for k in originals:
        o=bpy.data.objects[f"part_{k:05}"]
        o.hide_render=True
        o.hide_set(True)

    def upholstery(name,a,b,c,mode):
        def surface(u,v):
            edge=1-max(abs(u),abs(v))**6
            trough=math.exp(-(u/.53)**2)
            if mode=="pan":
                return Vector((c[0]+b*v,c[1]+a*u,c[2]+1.16*edge-1.65*trough+
                               1.75*(abs(u)**3)-1.22*max(0,v)**5))
            return Vector((c[0]+1.45*edge+2.3*abs(u)**3-1.1*trough-
                           1.25*v+(.45*math.cos(v*math.pi) if mode=="lumbar" else 0),
                           c[1]+a*u*(.98-.043*v*v),c[2]+v*b))
        outline=rounded_rect(1,1,.22)
        vertices=[]
        faces=[]
        n=len(outline)
        norm=Vector((0,0,1)) if mode=="pan" else Vector((1,0,0))
        for i,(r,drop) in enumerate(((.91,-5.7),(1,-3.25),(1.012,-1.75),(1,-.87),(.96,-.19),(.88,0),
                                    (.78,0),(.64,0),(.48,0),(.32,0),(.14,0))):
            for u,v in outline:
                vertices.append(surface(u*r,v*r)+norm*drop)
            if i:
                for j in range(n):
                    a0=(i-1)*n+j
                    b0=(i-1)*n+(j+1)%n
                    faces.append((a0,b0,b0+n,a0+n))
        mid=len(vertices)
        vertices.append(surface(0,0))
        for j in range(n):
            faces.append((mid-n+j,mid-n+(j+1)%n,mid))
        faces.append(tuple(reversed(range(n))))
        obj=mesh(name,vertices,faces,textile,True)
        line("Seat trim | French welt",[surface(u*.996,v*.996)-norm*.70 for u,v in outline],.17,thread,True)
        return surface

    pan=upholstery("Seat pan | shaped thigh bolster",33.3,32.8,(723,0,69.1),"pan")
    upholstery("Back cushion | shaped lumbar",28.0,15.5,(712,0,84),"lumbar")
    upholstery("Back cushion | shoulder support",30.8,13.6,(711.8,0,115),"back")
    upholstery("Back cushion | thoracic return",26.8,9.0,(711.6,0,138),"back")
    upholstery("Head restraint | shaped pilot face",22.2,13.3,(705.4,0,164),"head")

    # Visible pan has a turned metal lip and attaches to the moving half of the runners.
    contour=rounded_rect(39.2,33.8,5)
    shell("Seat base | formed cushion pan",
          [[(716.6+x*f,y*f,z) for x,y in contour] for z,f in ((51,.86),(54,.98),(58,1),(59.4,.985))],
          enamel,bevel=.46)
    for side in (-1,1):
        # A single sewn bolster turns the corner from shoulder to hip behind
        # the removable pad inserts. Its compression changes down the spine.
        sweep=[(69,26.3,4.0,711.3),(76,27.4,5.5,713.0),(89,27.8,5.0,713.7),
               (100,28.0,4.8,713.5),(113,29.0,6.8,713.3),(124,29.0,6.6,713.7),
               (133,26.2,5.0,713.0),(140,25.1,4.2,712.2),(145,22.8,3.3,710.4),
               (147.0,20,2.2,708.6)]
        def bolster_row(z,y,r,x):
            return [(x+dx*r,side*(y+dy*r),z) for dx,dy in
                    ((-.88,-.80),(-1.15,.03),(-.73,.71),(-.17,.91),(.39,.88),(.81,.53),
                     (1.0,.10),(.85,-.30),(.47,-.65),(-.02,-.83))]
        shell("Back cushion | continuous outboard bolster",[bolster_row(*row) for row in sweep],textile,True)
        line("Back cushion | bolster seam",[(x+.80*r,side*(y+.53*r),z) for z,y,r,x in sweep],.125,thread)
        line("Seat cushion | thigh panel topstitch",
             [pan(side*(.675+.10*(v+.55)**2),v)+Vector((0,0,.025))
              for v in [-.76+i*.095 for i in range(17)]],.062,thread)
        # An upholstered arm pad fits into a thinner cast carrier, sharing the
        # same swept plan. Keep clearance for the original pilot hand control.
        pad_rows=[(690.5,44,4.9,88.8),(692,44.3,6.45,90.9),(696.3,44.9,7.5,91.3),
                  (707.5,45.2,7.8,91.2),(723,45.8,7.55,90.5),(736.7,46.1,7.1,89.5),
                  (746.1,46.0,6.4,88.6),(751.2,45.7,5.27,87.6),(753.0,45.50,4.02,86.1)]
        shell("Armrest | upholstered roll with waterfall nose",
              [[(x,side*(y+dy*r),z+dz) for dy,dz in ((-.80,-4.2),(-1,-3.4),(-1,-1.4),(-.86,-.42),
                (-.57,.18),(-.22,.40),(.18,.47),(.54,.27),(.82,-.30),(1,-1.4),(.98,-3.12),(.77,-4.2))]
               for x,y,r,z in pad_rows],rubber,True)
        shell("Armrest | carrier and welt return",
              [[(x,side*(y+r*dy),z+dz) for dy,dz in ((-.91,-3.55),(-.83,-4.78),(-.42,-5.57),
                      (.56,-5.57),(.84,-4.8),(.91,-3.55),(.73,-3.4),(-.71,-3.4))]
               for x,y,r,z in pad_rows],enamel,bevel=.18)
        for edge in (-.85,.85):
            line("Armrest | stitched return",[(x,side*(y+r*edge),z-.43) for x,y,r,z in pad_rows],.085,thread)
        y0=side*29
        rail_shape=[(-5.7,36),(-5.7,36.8),(-2.0,37.1),(-2,40.3),(-4.4,40.3),(-4.4,41.5),
                    (4.4,41.5),(4.4,40.3),(2,40.3),(2,37.1),(5.7,36.8),(5.7,36)]
        section("Seat rail | extruded floor track",670,766,[(y0+y,z) for y,z in rail_shape],alloy)
        slider=[(-5.8,39.7),(-5.8,45.4),(-4.3,47.0),(-4.3,53.4),(4.3,53.4),(4.3,47),
                (5.8,45.4),(5.8,39.7),(4.65,39.7),(4.65,42.0),(-4.65,42.0),(-4.65,39.7)]
        section("Seat rail | floor carriage",686,747,[(y0+y,z) for y,z in slider],steel,.21)
        for x in (677,759):
            disk("Seat rail | bedding washer",(x,y0,41.55),(0,0,1),1.63,.18,alloy)
            disk("Seat rail | anchor head",(x,y0,41.73),(0,0,1),.97,.32,steel)
        # One-piece formed hinges connect the actual pads and seat pan; the
        # mounting ear lands inside the original side cushion at its upper end.
        hinge=[(689,54.6),(695.2,53.4),(709.8,70.5),(710.3,78.9),(705.7,83.0),
               (700.7,81.5),(699.5,75.7),(698.3,70.1),(686.4,60.0)]
        shell("Armrest | swept hinge bracket",
              [[(x,side*y,z) for x,z in hinge] for y in (36.0,39.6)],alloy,bevel=.48)
        disk("Armrest | pivot collar",(705,side*39.6,77.9),(0,side,0),2.19,.65,steel)
        foot=[(700.4,77.0),(700.5,82.2),(697.2,84.4),(697.2,86.4),
              (715.6,86.2),(715.6,84.38),(709.0,83.35),(707.85,77.6),(706.4,75.6),(702.5,75.4)]
        shell("Armrest | underside mounting fork",
              [[(x,side*y,z) for x,z in foot] for y in (38.8,44.5)],enamel,bevel=.32)

    def rounded_link(name,c,w,h,rad,mat):
        p=Vector(c)
        return line(name,[p+Vector((0,y,z)) for y,z in rounded_rect(w/2,h/2,min(w,h)*.21)],rad,mat,True)

    # The belts have thickness on both edges and enter the guides at the shoulder;
    # the lap tongues are tipped toward the resting buckle instead of hovering.
    for s in (-1,1):
        eye_y=3.68*s
        knots=[(698.7,18,145.6),(705.2,19.1,146.4),(711.0,19,145.4),(714.15,18.3,142),
               (715.45,17.10,136),(715.60,16.4,131),(715.05,15.20,125.3),
               (715.50,14.85,124.1),(716.31,14.6,122.50),(715.53,14.31,120.65),
               (714.98,14.04,119.1),(715.56,13.0,115),(716.6,11.0,105),
               (716.48,9.05,96),(716.04,7.90,86),(716.67,6.51,78),
               (717.96,5.65,74),(720.4,5.13,70.77),(724.35,4.24,69.53),
               (726.15,3.82,69.52),(727.00,3.68,69.78)]
        p=[Vector((x,s*y,z)) for x,y,z in knots]
        path=[]
        for j in range(len(p)-1):
            a,b,c,d=p[max(0,j-1)],p[j],p[j+1],p[min(j+2,len(p)-1)]
            for i in range(6):
                t=i/6
                path.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
        path.append(p[-1])
        rows=[];border=[[],[]];uvs=[];distance=0
        for j,pt in enumerate(path):
            if j:distance+=(pt-path[j-1]).length
            tangent=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
            across=Vector((0,1,0));across=(across-tangent*tangent.dot(across)).normalized()
            normal=tangent.cross(across).normalized()
            buckle_tuck=math.exp(-((pt.z-122.35)/2.3)**2)
            bias=s*(.075*math.sin(distance*.125+s*.53)+.19*buckle_tuck+.08*math.exp(-((pt.z-88)/6)**2))
            lateral=math.cos(bias)*across+math.sin(bias)*normal
            face=tangent.cross(lateral).normalized()
            # Tension on one edge at a metal keeper, soft transverse crown
            # and a different edge curl on each loose shoulder.
            half_width=2.35-.21*buckle_tuck
            cross=[(-1,.06),(-.92,.13),(-.64,.155),(0,.155),(.64,.155),(.92,.13),(1,.06),
                   (1,-.06),(.90,-.14),(0,-.16),(-.90,-.14),(-1,-.06)]
            def warp_point(u,thick):
                fold=(.12+.31*buckle_tuck)*u*u+.11*s*u*u*u*math.sin(distance*.158)
                return pt+lateral*u*half_width+face*(thick+fold)
            rows.append([warp_point(u,h) for u,h in cross])
            uvs.extend([(u*half_width,distance) for u,_ in cross])
            for edge,u in zip(border,(-.954,.954)):
                edge.append(warp_point(u,.16))
        web=shell("Restraint | supple woven shoulder web",rows,belt,True)
        uv=web.data.uv_layers.new(name="Loom | centimetres")
        for loop in web.data.loops:uv.data[loop.index].uv=uvs[loop.vertex_index]
        for edge in border:line("Restraint | bound selvedge cord",edge,.058,thread)
        rounded_link("Restraint | shoulder length adjuster",(715.6,s*14.6,122.4),6.55,4.6,.34,steel)
        line("Restraint | adjuster crossbar",[(715.72,s*14.6-2.86,122.2),(715.72,s*14.6+2.86,122.2)],.29,steel)
        rounded_link("Restraint | throat guide",(713.43,s*18.7,143.75),6.9,3.05,.30,alloy)
        # Web returns completely around the tongue's rear eye. Two bar tacks
        # capture the tail underneath the standing web at the seated buckle.
        tail=[(727.0,69.78),(727.42,69.73),(727.64,69.46),(727.49,69.18),
              (727.06,69.06),(726.34,69.06),(725.05,69.16),(724.19,69.34)]
        folded=shell("Restraint | stitched return around tongue",[
              [(x,eye_y+u,z+h) for u,h in ((-2.12,-.08),(-2.12,.08),(2.12,.08),(2.12,-.08))]
              for x,z in tail],belt,True)
        uv=folded.data.uv_layers.new(name="Loom | centimetres")
        for loop in folded.data.loops:
            co=folded.data.vertices[loop.vertex_index].co;uv.data[loop.index].uv=(co.y-eye_y,co.x-725)
        for x,z in ((724.2,69.64),(725.0,69.53)):
            line("Restraint | tongue bar tack",[(x,eye_y-1.9,z),(x,eye_y+1.9,z)],.045,thread)
        # An open rear eye and a narrow forward leaf. The leaf is received
        # between the upper and lower halves of the central buckle body.
        locs=[(727.26+dx,eye_y+dy,69.43) for dx,dy in rounded_rect(1.2,2.77,.49)]
        line("Tongue | rolled webbing eye",locs,.23,steel,True)
        tip=[(727.96,eye_y-1.87),(729.32,eye_y-1.87),(731.22,eye_y*.53-.90),
             (732.2,eye_y*.53-.85),(732.2,eye_y*.53+.85),(731.12,eye_y*.53+.90),
             (729.30,eye_y+1.87),(727.96,eye_y+1.87)]
        shell("Tongue | steel insertion leaf",[[(x,y,z) for x,y in tip] for z in (69.25,69.62)],steel,bevel=.12)
    housing=rounded_rect(3.45,4.35,1.83)
    shell("Restraint | lower buckle receiver",
          [[(733+x*f,y*f,z) for x,y in housing] for f,z in ((.88,68.51),(1,68.90),(1,69.20))],
          enamel,bevel=.12)
    shell("Restraint | closed upper buckle receiver",
          [[(733+x*f,y*f,z) for x,y in housing] for f,z in ((1,69.70),(1,69.89),(.89,70.47))],
          enamel,bevel=.13)
    for y in (-2.9,2.9):
        disk("Restraint | buckle case spacer",(734.5,y,69.14),(0,0,1),.57,.62,alloy)
    disk("Restraint | release knob bezel",(733.64,0,70.44),(0,0,1),2.63,.32,steel)
    disk("Restraint | rotary release plate",(733.64,0,70.73),(0,0,1),2.04,.38,alloy)
    section("Restraint | amber grasp insert",732.0,734.7,[(y,z) for y,z in
            ((-.92,71.01),(-.89,71.24),(.89,71.24),(.92,71.01))],ochre)

    # Molded heel rests and the metal pedal pivots are retained. The heel pan
    # gives the existing ribbed pads a supported lip and carries the screw cups.
    for s in (-1,1):
        ctr=25*s
        plan=rounded_rect(18,18.5,2.7)
        shell("Heel trough | pressed stainless perimeter",
              [[(797+x*f,ctr+y*f,z) for x,y in plan] for z,f in ((37.0,1),(37.62,1),(37.69,.988))],
              steel,bevel=.10)
        for x in (780.3,813.7):
            for y in (ctr-14.9,ctr+14.9):
                disk("Heel trough | retained screw",(x,y,37.71),(0,0,1),.56,.075,alloy)
        for off in (-1,1):
            curve=[(780,ctr+off*17.9,37.62),(783,ctr+off*18.15,38.46),(797,ctr+off*18.15,38.66),
                   (809,ctr+off*18.02,38.56),(813.7,ctr+off*17.6,37.65)]
            line("Heel trough | rolled locating bead",curve,.21,alloy)
        for yy in (s*14.2,s*35.8):
            disk("Pedal | upper hinge keeper",(813.4,yy,64.65),(0,1 if yy>s*25 else -1,0),1.07,.26,steel)

    # The authored side stick is a grip only. Keep its transforms and native
    # mesh; its lower face is at (739.43,-33.50,108.68). Bolt its cradle into
    # the underside of the starboard armrest, then cover the joint with a boot.
    bracket=[(-48.3,84.0),(-48.3,85.7),(-40.1,85.7),(-38,85.9),
             (-36.4,89.0),(-30.3,89.0),(-30.1,86.5),(-32.9,86.2),
             (-35.2,85.1),(-37.2,83.0),(-39.1,82.6),(-46.8,82.6)]
    cradle=section("Sidestick | return into armrest carrier",732.3,745.2,bracket,enamel,.42)
    mount_outline=rounded_rect(5.7,4.8,1.85)
    socket=shell("Sidestick | gimbal mounting block",
                 [[(738.5+x*f,-33.5+y*f,z) for x,y in mount_outline] for f,z in
                  ((.89,88.66),(1,89.28),(.98,91.20),(.90,91.50))],alloy,bevel=.13)
    for x in (734.3,742.7):
        for y in (-36.8,-30.2):
            disk("Sidestick | flange screw",(x,y,91.36),(0,0,1),.38,.17,steel)
    bellows_rings=[(91.22,4.0),(91.76,4.03),(92.18,3.67),(92.65,3.24),
                   (93.02,3.78),(93.32,3.83),(93.67,3.21),(94.25,2.76),
                   (94.68,3.37),(95.01,3.43),(95.42,2.75),(95.89,2.36),
                   (96.26,2.89),(96.58,2.93),(97.02,2.32),(97.47,1.96),
                   (97.84,2.31),(98.15,2.34),(98.62,1.80),(98.98,1.48),(99.29,1.46)]
    boot=shell("Sidestick | tapered deployment bellows",
               [[(738.5+.045*(z-91.22)+r*math.cos(i*math.tau/48),
                  -33.5+.87*r*math.sin(i*math.tau/48),z) for i in range(48)]
                for z,r in bellows_rings],rubber,True)
    stem=shell("Sidestick | short socketed control shaft",
               [[(xc+r*math.cos(i*math.tau/32),-33.5+.86*r*math.sin(i*math.tau/32),z)
                 for i in range(32)] for z,xc,r in
                ((98.94,738.86,1.24),(99.32,738.86,1.38),(99.66,738.90,1.19),
                 (105.83,739.16,1.06),(106.32,739.18,1.42),(108.89,739.38,1.42),(109.38,739.41,1.18))],
               alloy,True)
    # Verify actual surfaces at the mating centres in the evaluated scene.
    bpy.context.view_layer.update()
    def underside(obj,x,y,low):
        inv=obj.matrix_world.inverted()
        pt=Vector((x,y,low))
        ok,hit,_,_=obj.ray_cast(inv@pt,(inv.to_3x3()@Vector((0,0,1))).normalized())
        if not ok:raise ValueError(obj.name+" has no underside at the joint")
        return (obj.matrix_world@hit).z
    def top(obj,x,y,high):
        inv=obj.matrix_world.inverted()
        ok,hit,_,_=obj.ray_cast(inv@Vector((x,y,high)),(inv.to_3x3()@Vector((0,0,-1))).normalized())
        if not ok:raise ValueError(obj.name+" has no mating surface at the joint")
        return (obj.matrix_world@hit).z
    carrier=next(obj for obj in group.objects if obj.name.startswith("Armrest | carrier")
                 and min(v.co.y for v in obj.data.vertices)<0)
    joints=[
        (top(cradle,739,-44,100)-underside(carrier,739,-44,75)),
        (top(cradle,739,-34,100)-underside(socket,739,-34,80)),
        (top(socket,738.5,-33.5,100)-underside(boot,738.5,-33.5,80)),
        (top(boot,738.86,-33.5,105)-underside(stem,738.86,-33.5,91)),
        (top(stem,739.41,-33.5,125)-underside(bpy.data.objects["stick"],739.41,-33.5,102))]
    if min(joints)<0:raise ValueError(("Side stick joint disconnected (cm)",joints))
    group["sidestick_fixed_contact_cm"]=[round(value,3) for value in joints]
    # The foot deck and runners sit above the original cockpit floor by about
    # 34 cm. Pick the upper skin at each anchor instead of using the studio
    # plate, whose height was chosen to light the previous framing.
    floor_skin=[o for o in scene.objects if o.name.startswith("Hull lining | ")]
    def floor_at(x,y):
        hits=[]
        for obj in floor_skin:
            inv=obj.matrix_world.inverted()
            ok,pos,_,_=obj.ray_cast(inv@Vector((x,y,31)),inv.to_3x3()@Vector((0,0,-1)))
            if ok:
                height=(obj.matrix_world@pos).z
                if -5<height<10:
                    hits.append((height,obj.name))
        if not hits: raise ValueError(("Real hull deck missing at hardpoint",x,y))
        return max(hits)

    def open_web(name,x,y,z0,z1,s,top_half,bottom_half):
        # Hollow fabricated plate, with an actual radiused opening and a
        # continuous return through its inner edge. Positive clearance is
        # left above the floor for the toe of a boot.
        h=z1-z0
        outer=[(-bottom_half,1.0),(-bottom_half+.8,.2),(bottom_half-.8,.2),(bottom_half,1.0),
               (top_half+1.7,h*.59),(top_half,h-1),(top_half-1.1,h),(-top_half+1.1,h),
               (-top_half,h-1),(-top_half-1.7,h*.59)]
        inner=[(-bottom_half*.54,6),(-bottom_half*.48,5.1),(bottom_half*.48,5.1),(bottom_half*.54,6),
               (top_half*.5+1,h*.59),(top_half*.52,h-6),(top_half*.44,h-5.1),(-top_half*.44,h-5.1),
               (-top_half*.52,h-6),(-top_half*.5-1,h*.59)]
        n=len(outer)
        verts=[(x+u,y+s*d,z0+v) for d,loop in ((-2,outer),(-2,inner),(2,inner),(2,outer)) for u,v in loop]
        faces=[]
        for a,b in ((0,1),(1,2),(2,3),(3,0)):
            for i in range(n):
                j=(i+1)%n
                faces.append((a*n+i,a*n+j,b*n+j,b*n+i))
        return mesh(name,verts,faces,enamel,bevel=.31)

    contacts=[]
    for station,locations,rail_y,upper,top_width,bottom_width in (
            ("Seat", (684,750),29,36.0,5.4,9.0),
            ("Heel deck", (779,839),39.8,35.4,5.0,8.4)):
        for s in (-1,1):
            y=s*rail_y
            for x in locations:
                floor,owner=floor_at(x,y)
                shape=rounded_rect(bottom_width+2.7,6.4,1.3)
                foot=shell(station+" riser | through-deck anchor pad",
                           [[(x+xx*f,y+yy*f,z) for xx,yy in shape] for f,z in
                            ((.96,floor-.09),(1,floor+.18),(1,floor+.84),(.94,floor+1.18))],
                           alloy,bevel=.13)
                open_web(station+" riser | relieved upright",x,y,floor+.80,upper-.7,s,top_width,bottom_width)
                shape=rounded_rect(top_width+1.55,5.1,1.0)
                shell(station+" riser | top saddle",
                      [[(x+xx,y+yy,z) for xx,yy in shape] for z in (upper-1.15,upper+.16)],
                      alloy,bevel=.17)
                for dx in (-bottom_width+.35,bottom_width-.35):
                    disk(station+" riser | floor bolt",(x+dx,y+s*3.45,floor+1.06),
                         (0,0,1),.71,.37,steel)
                contacts.append((owner,round(floor,3),round(floor-underside(foot,x,y,-6),3)))
        for x in locations:
            # Transverse channels tie the two relieved side webs together.
            # The upper return nests directly under the original pedal plate.
            z=upper-3.0
            shape=[(-3.0,2.0),(3.0,2.0),(3.0,-3.3),(1.95,-3.3),(1.95,.9),
                   (-1.95,.9),(-1.95,-3.3),(-3.0,-3.3)]
            shell(station+" riser | transverse hat section",
                  [[(x+xx,y,z+zz) for xx,zz in shape] for y in (-rail_y,rail_y)],alloy,bevel=.15)
    for s in (-1,1):
        # The outside of the removable heel tray is a folded hem. Keep its
        # centre open to inspect its crossmembers and retain the old pedal faces.
        y=s*48.4
        shape=[(y-s*2.4,35.49),(y+s*.70,35.49),(y+s*1.15,34.95),(y+s*1.15,30.0),
               (y+s*.64,29.4),(y-s*1.34,29.4),(y-s*1.34,30.05),(y+s*.48,30.05),
               (y+s*.48,34.76),(y-s*2.4,34.78)]
        section("Heel deck | rolled outboard apron",773.2,844.8,shape,enamel,.11)
    if len(contacts)!=8 or any(gap<=0 for _,_,gap in contacts):
        raise ValueError(("Raised floor carrier contact failed",contacts))
    group["riser_floor_contacts_cm"]=[depth for _,_,depth in contacts]
    group["riser_stock_floor_z_cm"]=[z for _,z,_ in contacts]
    group["riser_stock_floor_parts"]=" / ".join(sorted(set(n for n,_,_ in contacts)))
    return group

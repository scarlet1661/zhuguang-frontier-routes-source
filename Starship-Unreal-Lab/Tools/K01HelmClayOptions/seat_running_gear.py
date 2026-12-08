"""Fitted forearm pads and the K-01 pilot seat's fore/aft carriage, in hull cm."""
import math
import bpy
import bmesh
from mathutils import Vector


def build():
    group = bpy.data.collections.new("K01 | pilot seat carriage and arm pads")
    bpy.context.scene.collection.children.link(group)
    mats = bpy.data.materials
    casting = mats["Frame | anthracite anodised aluminium"]
    machined = mats["Retainer | hard satin edge"]
    pin = mats["K01 seat service | satin steel neck posts"]
    polymer = mats["K01 seat service | neck bushes and edge welt"]
    pedestal = casting.copy()
    pedestal.name = "Seat carriage | warm graphite vitreous enamel"
    bs = next(n for n in pedestal.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    for socket,value in (("Base Color",(.135,.153,.151,1)),("Metallic",.53),("Roughness",.39)):
        for link in list(bs.inputs[socket].links):
            pedestal.node_tree.links.remove(link)
        bs.inputs[socket].default_value=value

    leather = mats.new("K01 forearm pad | grained elastomer skin")
    leather.use_nodes = True
    nt = leather.node_tree
    nt.nodes.clear()
    pbr = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(pbr.outputs[0],nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    pbr.inputs["Base Color"].default_value = (.042,.039,.035,1)
    pbr.inputs["Coat Weight"].default_value = .13
    pbr.inputs["Coat Roughness"].default_value = .45
    coordinates = nt.nodes.new("ShaderNodeTexCoord")
    pores = nt.nodes.new("ShaderNodeTexVoronoi")
    pores.feature = "DISTANCE_TO_EDGE"
    pores.inputs["Scale"].default_value = 10
    nt.links.new(coordinates.outputs["Object"],pores.inputs["Vector"])
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 2.3
    nt.links.new(coordinates.outputs["Object"],grain.inputs["Vector"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = .40
    rough.inputs["To Max"].default_value = .64
    nt.links.new(grain.outputs["Fac"],rough.inputs["Value"])
    # Local burnishing where a forearm rests, fading before the turned sides.
    separate=nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coordinates.outputs["Generated"],separate.inputs[0])
    def contact_falloff(value,center,width):
        distance=nt.nodes.new("ShaderNodeMath")
        delta=nt.nodes.new("ShaderNodeMath");delta.operation="SUBTRACT"
        nt.links.new(value,delta.inputs[0]);delta.inputs[1].default_value=center
        distance.operation="ABSOLUTE";nt.links.new(delta.outputs[0],distance.inputs[0])
        fade=nt.nodes.new("ShaderNodeMapRange");fade.interpolation_type="SMOOTHERSTEP"
        nt.links.new(distance.outputs[0],fade.inputs["Value"]);fade.inputs["From Max"].default_value=width
        fade.inputs["To Min"].default_value=1;fade.inputs["To Max"].default_value=0
        return fade.outputs[0]
    length_wear=contact_falloff(separate.outputs["X"],.40,.41)
    across_wear=contact_falloff(separate.outputs["Y"],.5,.47)
    patch=nt.nodes.new("ShaderNodeMath");patch.operation="MULTIPLY"
    nt.links.new(length_wear,patch.inputs[0]);nt.links.new(across_wear,patch.inputs[1])
    finish=nt.nodes.new("ShaderNodeMath");finish.operation="MULTIPLY_ADD"
    nt.links.new(patch.outputs[0],finish.inputs[0]);finish.inputs[1].default_value=-.095
    nt.links.new(rough.outputs[0],finish.inputs[2]);nt.links.new(finish.outputs[0],pbr.inputs["Roughness"])
    relief = nt.nodes.new("ShaderNodeBump")
    relief.inputs["Distance"].default_value = .021
    relief.inputs["Strength"].default_value = .21
    nt.links.new(pores.outputs["Distance"],relief.inputs["Height"])
    nt.links.new(relief.outputs["Normal"],pbr.inputs["Normal"])

    def solid(name, rows, material, radius=0, smooth=False, closed_profile=False):
        n = len(rows[0])
        faces = [] if closed_profile else [tuple(reversed(range(n)))]
        for k in range(len(rows) if closed_profile else len(rows)-1):
            for i in range(n):
                a=k*n+i
                b=k*n+(i+1)%n
                next_ring=(k+1)%len(rows)
                faces.append((a,b,next_ring*n+(i+1)%n,next_ring*n+i))
        if not closed_profile:
            faces.append(tuple(range((len(rows)-1)*n,len(rows)*n)))
        data=bpy.data.meshes.new(name)
        data.from_pydata([v for row in rows for v in row],[],faces)
        bm=bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(data)
        bm.free()
        obj=bpy.data.objects.new("Seat works | "+name,data)
        group.objects.link(obj)
        data.materials.append(material)
        for f in data.polygons:
            f.use_smooth=smooth
        if radius:
            bevel=obj.modifiers.new("Formed edges","BEVEL")
            bevel.width=radius
            bevel.segments=3
            bevel.harden_normals=True
            obj.modifiers.new("Plane normals","WEIGHTED_NORMAL")
        return obj

    def journal(name,center,axis,steps,material,bore=0):
        c=Vector(center)
        axis=Vector(axis).normalized()
        u=axis.cross(Vector((1,0,0)) if abs(axis.x)<.8 else Vector((0,1,0))).normalized()
        v=axis.cross(u)
        ring=[u*math.cos(t*math.tau/48)+v*math.sin(t*math.tau/48) for t in range(48)]
        if bore:
            steps=steps+[(steps[-1][0],bore+.05),(steps[-1][0]-.05,bore),
                         (steps[0][0]+.05,bore),(steps[0][0],bore+.05)]
        return solid(name,[[c+axis*d+r*q for q in ring] for d,r in steps],material,smooth=True,closed_profile=bool(bore))

    def shoulder_bolt(y,direction):
        # The head's hexagonal drive has a floor recessed into the head.
        rows=[]
        for depth,r,hexagonal in [(-.10,1.32,False),(.19,1.38,False),(.32,1.25,False),
                                  (.32,.57,True),(.23,.5,True),(-.025,.5,True)]:
            loop=[]
            for j in range(48):
                a=j*math.tau/48
                radius=r/math.cos(a%(math.pi/3)-math.pi/6) if hexagonal else r
                loop.append((705+radius*math.cos(a),y+direction*depth,77.9+radius*math.sin(a)))
            rows.append(loop)
        obj=solid("recessed socket in armrest pivot",rows,pin)
        obj.data.materials.append(casting)
        for poly in obj.data.polygons:
            if poly.index>=1+4*48:poly.material_index=1
            if 0<poly.index<1+2*48:poly.use_smooth=True

    def tubes(name,paths,radius,material):
        data=bpy.data.curves.new(name,"CURVE")
        data.dimensions="3D"
        data.bevel_depth=radius
        data.bevel_resolution=3
        data.use_fill_caps=True
        for coords in paths:
            sp=data.splines.new("POLY")
            sp.points.add(len(coords)-1)
            for v,pos in zip(sp.points,coords):
                v.co=(*pos,1)
        obj=bpy.data.objects.new("Seat works | "+name,data)
        group.objects.link(obj)
        data.materials.append(material)
        return obj

    def plate(name,outline,y0,y1,material,bevel=.13):
        return solid(name,[[(x,y,z) for x,z in outline] for y in (y0,y1)],material,bevel)

    def bearing_plate(outline,cx,y0,y1):
        # Sample every outline corner as well as the circular bore. Facing
        # annuli share the through-hole loop so the pin and cheek occupy
        # distinct volumes, including in a transverse workshop section.
        z0=43.58
        angles=sorted(set(round(math.atan2(z-z0,x-cx)%math.tau,10) for x,z in outline)
                      |set(round(i*math.tau/48,10) for i in range(48)))
        def point(a):
            dx,dz=math.cos(a),math.sin(a)
            candidates=[]
            for (ax,az),(bx,bz) in zip(outline,outline[1:]+outline[:1]):
                ex,ez=bx-ax,bz-az;det=dx*ez-dz*ex
                if abs(det)<1e-10:continue
                length=((ax-cx)*ez-(az-z0)*ex)/det
                t=((ax-cx)*dz-(az-z0)*dx)/det
                if length>0 and -.000001<=t<=1.000001:candidates.append(length)
            r=min(candidates)
            return (cx+r*dx,z0+r*dz)
        boundary=[point(a) for a in angles]
        hole=[(cx+.87*math.cos(a),z0+.87*math.sin(a)) for a in angles]
        return solid("carriage bearing cheek",[[(x,y,z) for x,z in path]
                     for y,path in [(y0,boundary),(y1,boundary),(y1,hole),(y0,hole)]],
                     casting,.09,closed_profile=True)

    for obj in list(bpy.context.scene.objects):
        if obj.name.startswith(("Armrest | upholstered roll","Armrest | stitched return","Seat rail | floor carriage")):
            obj.hide_render=True
            obj.hide_set(True)

    # The flat lower shell and the stick flange remain the original installation datum.
    # Cross sections above it flatten under the elbow before rolling away at the wrist.
    pad=[(690.35,44,3.95,87.5),(691.7,44.25,6.12,89.7),(695,44.7,7.24,91.05),
         (702,45.0,7.65,91.45),(714,45.47,7.42,90.95),(725,45.75,7.28,90.35),
         (737,46.12,7.08,89.62),(745.7,46.0,6.70,88.9),(750.0,45.8,5.83,88.08),
         (752.8,45.51,4.26,86.45),(753.15,45.5,3.81,85.8)]

    def pad_point(row,angle,side):
        x,y,r,top=row
        t=(x-690.35)/62.80
        co,si=math.cos(angle),math.sin(angle)
        u=math.copysign(abs(co)**.75,co)
        v=math.copysign(abs(si)**.59,si)
        basin=.91*math.exp(-((t-.49)/.29)**2)*(1-u*u)**2*max(0,v)
        edge_roll=.25*(1-u*u)*max(0,v)
        bottom=top-(4.8 if .05<t<.96 else 4.20)
        return Vector((x,side*(y+r*u),(top+bottom)/2+(top-bottom)*v/2-basin+edge_roll))

    # A smooth longitudinal interpolation gives a genuinely rounded end instead of stacked bevels.
    from mathutils.geometry import interpolate_bezier
    control=[Vector(row[1:]) for row in pad]
    traces=[]
    for i in range(len(pad)-1):
        x0,x1=pad[i][0],pad[i+1][0]
        lo=max(0,i-1); hi=min(len(pad)-1,i+2)
        d0=(control[i+1]-control[lo])/(x1-pad[lo][0])
        d1=(control[hi]-control[i])/(pad[hi][0]-x0)
        positions=interpolate_bezier(control[i],control[i]+d0*(x1-x0)/3,
                                     control[i+1]-d1*(x1-x0)/3,control[i+1],9)
        traces.extend([(x0+(x1-x0)*j/8,*q) for j,q in enumerate(positions) if i==0 or j>0])

    for side in (-1,1):
        y0=side*29
        # A continuous press-formed bridge ties the uprights into one fixed plinth.
        # Its outer skin rolls in around the inspection opening. The two inner
        # landings touch the existing webs; the bolted feet remain accessible.
        outer=[(678.6,27.5),(678.5,10.5),(682.7,4.2),(692.2,4.5),(702.5,8.5),
               (731,8.5),(743,4.5),(751.2,4.5),(755.5,9.4),(755.4,27.4),
               (751.7,34.2),(745.1,35.45),(689.3,35.45),(682.1,34.1)]
        opening=[(688.8,24.4),(690.3,18.0),(693.2,14.5),(696.4,14.1),(704.7,15.1),
                 (728.6,15.1),(735.8,14.1),(739.9,14.4),(743.5,17.2),(745.1,22.7),
                 (742.4,26.1),(737.8,27.4),(698.7,27.4),(692.4,26.9)]
        # Quadratic fillets at every stamping corner match across all concentric loops.
        def rounded(points):
            ring=[]
            for i,(x,z) in enumerate(points):
                p=Vector((x,z));a=Vector(points[i-1]);b=Vector(points[(i+1)%len(points)])
                a=p+(a-p)*.16;b=p+(b-p)*.16
                for j in range(7):
                    t=j/6; q=a*(1-t)**2+p*(2*(1-t)*t)+b*t*t
                    ring.append(q)
            return ring
        a,b=rounded(outer),rounded(opening)
        seat_web=[]
        for ratio,d in ((0,1.84),(0,2.60),(.045,3.05),(.14,3.27),(.70,3.27),
                        (.80,3.18),(.87,2.98),(.95,2.39),(1,2.05),(1,1.69)):
            seat_web.append([(p.x+(q.x-p.x)*ratio,y0+side*d,p.y+(q.y-p.y)*ratio) for p,q in zip(a,b)])
        n=len(a);faces=[]
        for i in range(len(seat_web)):
            for j in range(n):
                h=(j+1)%n;k=(i+1)%len(seat_web)
                faces.append((i*n+j,i*n+h,k*n+h,k*n+j))
        data=bpy.data.meshes.new("Pierced pedestal side pressing")
        data.from_pydata([p for row in seat_web for p in row],[],faces)
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(data);bm.free()
        cheek=bpy.data.objects.new("Seat works | rolled pedestal inspection opening",data)
        group.objects.link(cheek);data.materials.append(pedestal)
        for f in data.polygons:f.use_smooth=True
        for xx in (685,749):
            for zz in (11.7,29.1):
                journal("pedestal fixing",(xx,y0+side*3.25,zz),(0,side,0),
                        [(-.13,.85),(.025,.86),(.16,.69)],pin)
        solid("moulded forearm pad",[[pad_point(r,2*math.pi*j/72,side) for j in range(72)]
              for r in traces],leather,smooth=True)
        for angle in (math.radians(18),math.radians(162)):
            edge=[pad_point(row,angle,side) for row in traces]
            tubes("arm pad rolled seam",[edge],.078,polymer)
        # The armrest mounting fork is the outside cheek. Trap the pivot shaft
        # through the actual bracket, and stop the raised arm at a rubber buffer.
        journal("arm pivot bushing",(705,side*44.48,77.9),(0,side,0),
                [(-.14,2.42),(0,2.44),(.18,2.43),(.38,2.18)],casting)
        shoulder_bolt(side*44.80,side)
        # Two axle blocks take the load from the pan. The cutaway between them
        # exposes the actual wheel on the old fixed track, not a bolt on the side.
        for cx in (695,738):
            wheel=[(-3.28,1.69),(-3.09,1.98),(-2.80,2.08),(2.80,2.08),(3.09,1.98),(3.28,1.69)]
            journal("captive runner", (cx,y0,43.58),(0,1,0),wheel,machined,bore=.88)
            for sign in (-1,1):
                outline=[(cx-6.0,46.8),(cx-4.3,42.3),(cx-2.0,40.8),(cx+1.9,40.8),
                         (cx+4.4,42.6),(cx+6.2,47.7),(cx+5.35,49.0),(cx-5.25,49.0)]
                bearing_plate(outline,cx,y0+sign*4.52,y0+sign*5.47)
                # Fold under the flange but leave running clearance to the web.
                clip=[(4.58,44.5),(5.46,44.4),(5.46,40.02),(5.23,39.22),(4.85,38.98),
                      (2.93,38.98),(2.93,39.85),(4.59,39.85)]
                solid("under-flange carriage hook", [[(cx+dx,y0+sign*dy,z) for dy,z in clip]
                       for dx in (-2.22,2.22)],machined,.12)
                journal("retained axle end",(cx,y0+sign*5.46,43.58),(0,sign,0),
                        [(-.15,1.44),(.1,1.43),(.23,1.27)],pin)
            journal("roller axle",(cx,y0,43.58),(0,1,0),[(-5.4,.85),(5.4,.85)],pin)
        plate("carriage underpan beam",[(686.5,49),(689,47.8),(743.5,47.8),(747.2,49.65),
               (747.2,52.95),(743.8,54.1),(690.7,54.1),(686.5,52.3)],y0-4.8,y0+4.8,casting,.28)
        plate("front release bellcrank",[(733.2,48.0),(735.3,46.4),(740,46.6),(747.0,44.5),
               (748.0,46.2),(740.1,49.7),(736,50.25)],y0+side*4.75,y0+side*5.65,machined)
        journal("bellcrank cross pin",(736.1,y0+side*5.56,48.55),(0,side,0),
                [(0,.81),(.20,.84),(.35,.71)],pin)
        # Pierced position strip fixed to the *stationary* rail. The moving
        # release lever carries the spring pin through one actual index hole.
        ry=y0+side*7.16
        pitch=2.75;pin_x=734.1;strip=[];strip_faces=[]
        corner=math.atan2(1.16,pitch*.5)
        angles=sorted([j*math.tau/32 for j in range(32)]+[corner,math.pi-corner,math.pi+corner,math.tau-corner])
        count=len(angles)
        for k in range(-19,9):
            cx=pin_x+k*pitch;start=len(strip)
            sections=((38.3,0),(38.86,0),(38.86,.69),(38.79,.62),(38.37,.62),(38.3,.67))
            for z,radius in sections:
                for ang in angles:
                    ca,sa=math.cos(ang),math.sin(ang)
                    r=radius or min(pitch*.5/max(1.e-8,abs(ca)),1.16/max(1.e-8,abs(sa)))
                    strip.append((cx+ca*r,ry+sa*r,z))
            for ring in range(len(sections)):
                for j in range(count):
                    a=start+ring*count+j;b=start+ring*count+(j+1)%count
                    c=start+((ring+1)%len(sections))*count+(j+1)%count;d=start+((ring+1)%len(sections))*count+j
                    if ring==0:
                        midx=(strip[a][0]+strip[b][0])/2
                        if abs(midx-(cx+pitch/2))<.00001 and k<8:continue
                        if abs(midx-(cx-pitch/2))<.00001 and k>-19:continue
                    strip_faces.append((a,b,c,d))
        data=bpy.data.meshes.new("Index strip with pierced apertures");data.from_pydata(strip,[],strip_faces)
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(data);bm.free()
        index=bpy.data.objects.new("Seat works | fixed carriage index rack",data)
        group.objects.link(index);data.materials.append(machined)
        for xx in (683.6,752):
            mount=[(1.65,37.1),(4.76,37.1),(6.25,37.9),(8.24,37.9),(8.24,38.38),
                   (5.8,38.38),(4.55,37.65),(1.65,37.65)]
            solid("fixed rail rack stand", [[(xx+dx,y0+side*dy,z) for dy,z in mount]
                  for dx in (-.61,.61)],casting,.07)
        journal("index plunger entering fixed rail",(pin_x,ry,38.5),(0,0,1),
                [(-1.10,.33),(-.78,.46),(2.75,.46),(2.93,.73),(3.28,.73),(3.38,.49),(8.83,.49)],
                pin)
        journal("moving plunger guide",(pin_x,ry,40.4),(0,0,1),
                [(0,.76),(.18,.91),(2.11,.91),(2.32,.76)],casting)
        guide_plate=[(4.57,48.00),(4.57,46.92),(5.55,45.88),(6.36,42.12),
                     (7.54,42.12),(7.54,43.02),(6.59,46.99),(5.62,48.0)]
        solid("spring guide mounting flange", [[(pin_x+dx,y0+side*dy,z) for dy,z in guide_plate]
              for dx in (-.70,.70)],casting,.10)
        plate("rocker heel to index plunger",[(733.48,46.75),(734.3,46.45),(737.2,47.75),
              (737.25,48.99),(736,49.43),(733.45,48.06)],ry-side*.41,ry+side*.41,machined,.12)
        journal("rocker carried on release shaft",(736.1,y0+side*4.79,48.55),(0,side,0),
                [(0,.57),(2.97,.57)],pin)
    # One hand can lift the crossbar. Both ends actually enter their bellcrank eyes.
    points=[(747,-34.35,45.45),(750,-34.35,45.65),(753,-31.2,46.3),(755.6,-22.1,47.34),
            (756.2,-17,47.6),(756.2,17,47.6),(755.6,22.1,47.34),
            (753,31.2,46.3),(750,34.35,45.65),(747,34.35,45.45)]
    tubes("swept release bow",[points],.55,machined)
    journal("moulded release grip",(756.2,0,47.6),(0,1,0),
        [(-13.55,.62),(-13.2,.91),(-12.7,1.02),(12.7,1.02),(13.2,.91),(13.55,.62)],polymer)

    # The stick moves with the seat. Its harness follows the arm carrier, allows
    # slack at the hinge and terminates at the pan rather than crossing to the deck.
    cable_nodes=[(738.5,-41.2,82.78),(738.5,-41.2,79.8),(737.1,-42.3,78.3),
                 (732.8,-44.7,79.70),(726,-44.9,81.3),(717,-44.0,82.25),
                 (711,-43.2,81.65),(704,-43.85,77.3),(699.4,-44.25,70.2),
                 (695.4,-41.8,65.7),(692.9,-36.1,62.25),(692.8,-32.2,59.3),(692.8,-31.2,56.7)]
    path=bpy.data.curves.new("Arm cable","CURVE");path.dimensions="3D";path.resolution_u=10
    path.bevel_depth=.53;path.bevel_resolution=4;path.use_fill_caps=True
    spline=path.splines.new("BEZIER");spline.bezier_points.add(len(cable_nodes)-1)
    for point,pos in zip(spline.bezier_points,cable_nodes):
        point.co=pos;point.handle_left_type="AUTO";point.handle_right_type="AUTO"
    loom=bpy.data.objects.new("Seat works | sidestick harness to seat pan",path)
    group.objects.link(loom);path.materials.append(polymer)
    for i in range(5):
        journal("stick connector flex relief",(738.5,-41.2,82.55-i*.43),(0,0,-1),
                [(-.05,.95-i*.07),(.21,.96-i*.07),(.29,.84-i*.065)],polymer)
    journal("connector compression nut",(738.5,-41.2,82.6),(0,0,-1),
            [(-.18,1.32),(.09,1.35),(.35,1.25)],machined)
    for x,y,z,underside in [(726,-44.9,81.3,85.1),(717,-44.0,82.25,85.45)]:
        # Bent P clips: the wrap goes underneath the cable, then both flanges
        # land in the same arm-carrier underside. The centre is left hollow.
        section=[(y-.70,underside+.15),(y-.70,z+.15)]
        section += [(y+.70*math.sin(t),z-.70*math.cos(t))
                    for t in [-math.pi/2+i*math.pi/16 for i in range(17)]]
        section += [(y+.72,underside+.15),(y+.99,underside+.15),(y+.99,z+.18)]
        section += [(y+.99*math.sin(t),z-.99*math.cos(t))
                    for t in [math.pi/2-i*math.pi/16 for i in range(17)]]
        section += [(y-.99,underside+.15)]
        solid("arm cable return clip", [[(x+dx,yy,zz) for yy,zz in section] for dx in (-.41,.41)],machined,.06)
    return group

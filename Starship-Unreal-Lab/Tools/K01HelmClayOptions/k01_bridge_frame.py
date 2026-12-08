"""Folded K-01 front instrument carrier, in ship centimetres."""
import math

import bmesh
import bpy
from mathutils import Vector

from detail_measure import pieces


NAME = "K01 forward instrument bridge"
V = Vector


def clear_old_centre():
    central = ("flight-cassette", "mfd-0-attitude", "Floating cassette", "Trunnion |",
               "Cassette encoder ", "Annunciator |", "Annunciator strip |", "Panel extractor |",
               "Shroud |", "Shroud lockstitch", "Encoder bank |",
               "Optics | recessed active matrix | attitude", "Optics | LCD exitance attitude")
    support = ("cored display stanchion", "loom inside display support", "strain relief sleeve",
               "bushed through connection", "terminated conduit", "cable identification ferrule",
               "formed double cable saddles")
    for obj in bpy.context.scene.objects:
        old = obj.name.startswith(central)
        if obj.name.startswith("K01 service bridge |"):
            old = any(term in obj.name for term in support)
        if obj.name.startswith(("Captive screw |","Legend |","Inlaid scale division")):
            # The original front cassette and both wing consoles use the
            # same detail library. Only withdraw the front cassette fittings.
            centre=obj.matrix_world @ (sum((V(p) for p in obj.bound_box),V()) / 8)
            old=840 < centre.x < 905 and abs(centre.y)<92
        if old:
            obj.hide_render = True
            obj.hide_set(True)

    rack = bpy.data.objects["Reference rack, pedal shaft and side stations"]
    selected = []
    for part in pieces(rack):
        lo, hi = part.xyz.min(axis=0), part.xyz.max(axis=0)
        cx, cy, cz = (lo+hi)/2
        # The old cassette and footwell shared two continuous panels. Retain
        # their lower 27 cm complete with the original anti-scuff pads, and
        # press a real cap into the new cut. Nothing above the pedals can
        # occupy the new carrier or hide a terminated cable.
        footwell_skin=(part.mat.startswith(("Deck finish |","Avionics finish |"))
                       and 862<lo[0]<879 and hi[0]<928 and -90<lo[1]<-78
                       and 78<hi[1]<90 and 39<lo[2]<46 and 82<hi[2]<103)
        if footwell_skin:
            indexed={int(a):i for i,a in enumerate(part.verts)}
            faces=[tuple(indexed[v] for v in rack.data.polygons[i].vertices) for i in part.faces]
            data=bpy.data.meshes.new("Original lower pedal housing")
            data.from_pydata(part.xyz.tolist(),[],faces)
            bm=bmesh.new();bm.from_mesh(data)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.01)
            cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                 plane_co=V((0,0,68.9)),plane_no=V((0,0,1)),clear_outer=True,dist=.001)
            rim=[e for e in cut["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
            if rim:bmesh.ops.holes_fill(bm,edges=rim)
            bm.to_mesh(data);bm.free();data.update()
            ob=bpy.data.objects.new("Original footwell | retained lower pedal back",data)
            bpy.context.scene.collection.objects.link(ob)
            data.materials.append(bpy.data.materials[part.mat])
            selected.extend(part.faces)
            continue
        # Hubs, upper locking rings and two small anchors of the removed display.
        # Side consoles and the downstage pedal tube remain part of this mesh.
        if (849<cx<888 and 91<abs(cy)<118 and 110<cz<147 and hi[2]-lo[2]>10
                or 846<cx<857 and 97<abs(cy)<112 and 59<cz<90 and lo[2]>42 and hi[2]<103
                or 863<cx<906 and 62<abs(cy)<79 and 73<cz<104 and hi[2]-lo[2]<7
                or part.mat=="rubber" and 885<lo[0]<888 and 98<lo[2]<101 and 133<hi[2]<137
                   and 64<abs(cy)<72 and 900<hi[0]<905):
            selected.extend(part.faces)
    if selected:
        rack.data=rack.data.copy()
        bm=bmesh.new()
        bm.from_mesh(rack.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in selected], context="FACES")
        bm.to_mesh(rack.data)
        bm.free()
        rack.data.update()


def build():
    assert bpy.data.collections.get(NAME) is None, "Load the unmodified seat review master"
    clear_old_centre()
    group=bpy.data.collections.new(NAME)
    bpy.context.scene.collection.children.link(group)

    def surface(name, color, metal, rough, grain=0):
        mat=bpy.data.materials.new("Instrument bridge | "+name)
        mat.diffuse_color=(*color,1)
        mat.use_nodes=True
        tree=mat.node_tree
        bs=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value=(*color,1)
        bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
        if grain:
            tex=tree.nodes.new("ShaderNodeTexCoord")
            noise=tree.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=18
            noise.inputs["Detail"].default_value=2
            tree.links.new(tex.outputs["Object"],noise.inputs["Vector"])
            bump=tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value=.17
            bump.inputs["Distance"].default_value=grain
            tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
            tree.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        return mat

    paint=surface("blue graphite powder coat",(.099,.132,.137),.38,.39,.022)
    flank=surface("zinc passivated web",(.27,.266,.223),.74,.36,.009)
    steel=surface("turned stainless",(.43,.46,.45),.84,.25)
    alloy=surface("bare machined flange",(.26,.30,.30),.76,.32)
    recess=surface("socket recess",(.014,.019,.019),.28,.44)
    visor=surface("light trap moulding",(.05,.058,.058),.16,.67,.025)
    flock=surface("charcoal flock underside",(.019,.022,.021),.0,.91,.047)
    rubber=surface("moulded neoprene",(.024,.030,.030),.04,.63,.018)
    braid=surface("braided utility loom",(.092,.104,.096),.14,.54,.050)
    amber=surface("warm identity sleeve",(.40,.267,.097),.15,.50)

    def mesh(name,verts,faces,mat,bevel=0):
        data=bpy.data.meshes.new(name)
        data.from_pydata(verts,[],faces)
        data.update()
        bm=bmesh.new();bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(data);bm.free()
        obj=bpy.data.objects.new("Bridge | "+name,data)
        group.objects.link(obj);data.materials.append(mat)
        if bevel:
            mod=obj.modifiers.new("radius on cut and rolled edges","BEVEL")
            mod.width=bevel;mod.segments=3
            mod=obj.modifiers.new("face weighted","WEIGHTED_NORMAL")
            mod.keep_sharp=True
        return obj

    def loft(name, rings, mat, bevel=0):
        count=len(rings[0])
        faces=[tuple(reversed(range(count)))]
        for k in range(len(rings)-1):
            for i in range(count):
                a=k*count+i;b=k*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
        faces.append(tuple(range((len(rings)-1)*count,len(rings)*count)))
        return mesh(name,[q for ring in rings for q in ring],faces,mat,bevel)

    def beam(name,a,b,w,h,mat,bevel=.12):
        a,b=V(a),V(b);axis=(b-a).normalized()
        seed=V((0,1,0)) if abs(axis.y)<.94 else V((1,0,0))
        side=(seed-axis*seed.dot(axis)).normalized()*w/2
        up=axis.cross(side).normalized()*h/2
        return loft(name,[[p+su*side+sv*up for su,sv in [(-1,-1),(1,-1),(1,1),(-1,1)]] for p in (a,b)],mat,bevel)

    def collar(name,a,b,r,mat,count=24,rr=0):
        a,b=V(a),V(b);axis=(b-a).normalized();x=axis.orthogonal().normalized();y=axis.cross(x)
        rings=[[p+(x*math.cos(i*math.tau/count)+y*math.sin(i*math.tau/count))*radius
                for i in range(count)] for p,radius in [(a,r),(b,(rr or r))]]
        obj=loft(name,rings,mat)
        if count>12:
            for face in list(obj.data.polygons)[1:-1]: face.use_smooth=True
        return obj

    def screw(name,p,normal,rad=.59):
        p,n=V(p),V(normal).normalized()
        collar(name+" washer",p-n*.08,p+n*.08,rad*1.34,alloy,32)
        collar(name+" head",p+n*.07,p+n*.27,rad,steel,32,rad*.86)
        collar(name+" hex socket",p+n*.27,p+n*.276,rad*.51,recess,6)

    def cable(name,coords,r,mat):
        data=bpy.data.curves.new(name,"CURVE");data.dimensions="3D"
        data.resolution_u=8;data.bevel_depth=r;data.bevel_resolution=4;data.use_fill_caps=True
        sp=data.splines.new("BEZIER");sp.bezier_points.add(len(coords)-1)
        for p,co in zip(sp.bezier_points,coords):
            p.co=co;p.handle_left_type="AUTO";p.handle_right_type="AUTO"
        ob=bpy.data.objects.new("Bridge | "+name,data);group.objects.link(ob);ob.data.materials.append(mat)
        return ob

    # A jog at the berthing instrument shifts the member fore/aft without
    # cutting its web at the break between the two instruments.
    def axle(y):
        return 877.1+11*min(0,max(-1,(y+38)/45))

    rail_shape=[(-4.1,78.8),(-4.1,83.2),(2.1,83.2),(2.1,74.8),(-2.5,74.8),
                (-2.5,75.48),(1.35,75.48),(1.35,82.46),(-3.42,82.46),(-3.42,78.8)]
    rail_ys=(-86,-77,-44,-38,-21,64,83)
    loft("single joggled folded transverse member", [[(axle(y)+x,y,z) for x,z in rail_shape] for y in rail_ys],paint,.16)
    for y in (-61,-71):
        foot=[(-2.18,-.45),(-1.58,-.45),(-1.58,-2.17),(1.58,-2.17),
              (1.58,-.45),(2.18,-.45),(2.18,-2.69),(-2.18,-2.69)]
        loft("operator island folded support", [[(x,y+dy,z+dz) for dy,dz in foot]
             for x,z in [(842.5,77.67),(848,77.67),(axle(y)+1.55,78.32)]],paint,.12)
        corners=[(-3,-2.2),(3,-2.2),(3,2.2),(-3,2.2)]
        loft("machined island mating land",[[(844+dx,y+dy,z) for dx,dy in corners]
                                             for z in (77.2,78)],alloy,.13)

    # Flanged bulkhead triangles have an open centre and hard mounting tails.
    # Lower forward bulkhead part_02287 is 25 cm thick; x887.5 is its
    # cockpit face, and x912.5 its far face. Above its top, the separate
    # upper pressure lining lies at x912.86.
    for s in (-1,1):
        y=s*73
        x=axle(y)
        for oy in (-3.3,3.3):
            yy=y+oy
            run=887.3-x
            outer=[(x-1,79.6),(x+1.2,83.6),(886.2,95.3),(887.45,95.3),(887.45,77.0),(x+1.2,77.0)]
            inner=[(x+run*.46,81.4),(x+run*.49,82.7),(x+run*.79,88.8),(x+run*.84,89.4),
                   (x+run*.84,80.2),(x+run*.50,80.2)]
            rings=[[(px,yy+dy,pz) for px,pz in loop] for loop,dy in [(outer,-.36),(outer,.36),(inner,-.36),(inner,.36)]]
            n=len(outer);fs=[]
            for i in range(n):
                j=(i+1)%n
                fs.extend([(i,j,j+n,i+n),(2*n+i,3*n+i,3*n+j,2*n+j),
                           (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
            mesh("pierced load cheek",sum(rings,[]),fs,flank,.16)
        beam("bulkhead mating foot",(887.0,y,74.8),(887.0,y,98.4),12.3,1.26,paint,.32)
        for z in (77.1,96.1):
            for dy in (-4.15,4.15):
                screw("bulkhead fastener",(886.33,y+dy,z),(-1,0,0),.73)
        beam("heel return from channel",(x+1,y,78.5),(886.95,y,79),6.4,2.8,paint,.31)
        # The horizontal beam turns up at the ends. Its pierced side cheek is
        # visible between the central pack and the existing side desks. The
        # pressure-shell pad carries the diagonal instead of a blind dead end.
        outer=[(81.2,76.7),(86.4,76.7),(94.8,91.2),(105.8,111.3),(105.8,119.1),
               (99.0,119.1),(91.4,105.5),(82.2,94.2)]
        inner=[(85.6,84.7),(86.1,84.7),(91.7,95.7),(100.6,111.3),(100.6,112.6),
               (99.4,112.6),(93.6,103.4),(85.7,92.3)]
        def skin(y,z,d):
            return (axle(s*81.2)+.9 + (z-76.7)*.19 + (y-81.2)*.11+d,s*y,z)
        rings=[[skin(yy,z,dd) for yy,z in loop] for loop,dd in ((outer,-1.5),(outer,1.4),(inner,-1.5),(inner,1.4))]
        n=len(outer);faces=[]
        for i in range(n):
            j=(i+1)%n
            faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                          (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
        mesh("open rising outrigger",sum(rings,[]),faces,paint,.35)
        lower=skin(84.2,80.2,.7)
        beam("outrigger keyed heel",(axle(s*79)+.2,s*79,79.3),lower,4.8,4.5,paint,.28)
        upper=skin(101.8,115.2,1.25)
        beam("flanged overwing standoff",upper,(912.7,s*101.8,120.3),4.6,5.2,paint,.36)
        beam("overwing bulkhead pad",(912.95,s*101.8,115.3),(912.95,s*101.8,125.2),7.9,1.65,flank,.45)
        for zz in (117.3,123.2):
            screw("upper pressure frame bolt",(912.1,s*101.8,zz),(-1,0,0),.62)
        lip=[(84.55,78.15),(85.8,78.4),(93.56,92.7),(103.7,111.85),(103.65,115.4)]
        cable("integral rolled outrigger edge",[skin(yy,zz,-1.53) for yy,zz in lip],.35,flank)
        for yy,zz in ((84.25,80.3),(102.1,115.7)):
            screw("outrigger shouldered anchor",skin(yy,zz,-1.62),(-1,0,.18),.84)

    for title,origin,yaw,tilt,w,top,depth,foot_u,foot_v in (
            ("flight",(865,22,111),0,12,57.7,29.7,8.,50.8,22.8),
            ("berth",(860,-60,104),15,19,22.1,24.7,7.3,17.2,19.2)):
        az,el=map(math.radians,(yaw,tilt));sg,cg=math.sin(az),math.cos(az)
        N=V((-math.cos(el)*cg,math.cos(el)*sg,math.sin(el)))
        U=V((-sg,-cg,0));up=V((math.sin(el)*cg,-math.sin(el)*sg,math.cos(el)))
        def at(u,v,n):return V(origin)+U*u+up*v+N*n
        # Two continuous folded rails behind each instrument. Cross section is an
        # open hat, with a return lip to carry the removable four-foot chassis.
        hat=[(-2.9,0),(-1.8,0),(-1.12,-2.2),(1.12,-2.2),(1.8,0),(2.9,0),
             (2.9,-.43),(2.03,-.43),(1.40,-2.66),(-1.40,-2.66),(-2.03,-.43),(-2.9,-.43)]
        for u in (-foot_u,foot_u):
            base=at(u,-foot_v,-depth-2)
            start=V((axle(base.y)+1.5,base.y,81.86))
            beam(title+" instrument heel",start,base,5.4,4.0,paint,.23)
            loft(title+" folded retaining runner",[[at(u+du,v,-depth-1+dn) for du,dn in hat]
                 for v in (-foot_v-1.8,foot_v+1.8)],paint,.14)
            for v in (-foot_v,foot_v):
                corners=[(-2.42,-1.84),(2.42,-1.84),(2.42,1.84),(-2.42,1.84)]
                loft(title+" resilient bearing",[[at(u+dx,v+dy,n) for dx,dy in corners]
                                                for n in (-depth+.015,-depth-.62)],rubber,.15)
                loft(title+" termination shoe",[[at(u+dx,v+dy,n) for dx,dy in corners]
                                               for n in (-depth-.59,-depth-1.35)],alloy,.14)
                collar(title+" blind fixing stud",at(u,v,-depth-3.43),at(u,v,-depth+.55),.50,flank,20)
                collar(title+" captive flange nut",at(u,v,-depth-3.76),at(u,v,-depth-3.0),.94,steel,6)
            # Two short gravity rests run from the back rail below the bonding
            # seam. Their turned noses catch the case when the fixing studs are
            # released during service. The inner face has a moulded pad.
            profile=[(-foot_v+1.1,-depth-1.43),(-top+1.30,-depth-1.43),(-top-.70,-depth+.5),
                     (-top-.70,.18),(-top-.29,1.03),(-top+.63,1.05),(-top+.63,.35),
                     (-top+.05,.16),(-top+.05,-depth+.66),(-top+1.55,-depth-.55),(-foot_v+1.1,-depth-.55)]
            loft(title+" folded lower instrument rest",[[at(u+du,v,n) for v,n in profile]
                   for du in (-2.12,2.12)],paint,.23)
            loft(title+" bed isolator facing",[[at(u+du,v,n) for v,n in
                  [(-top+.045,.27),(-top+.58,.27),(-top+.58,.38),(-top+.045,.38)]]
                  for du in (-1.82,1.82)],rubber,.06)
        # Rolled-fore-edge eyebrow: its rear turned flange laps the top
        # sidewall; projecting lips and ends follow each instrument's own rake.
        for side in (-1,1):
            bb=[(top-4.0,-2.95),(top-.18,-3.9),(top+.28,-3.8),(top+.59,1.1),
                (top-.15,4.95),(top-1.72,5.35),(top-2.18,3.8)]
            loft(title+" eyebrow corner return",[[at(side*(w+dx),v,n) for v,n in bb]
                 for dx in (-.08,.59)],visor,.19)
            for v in (top-2.8,):
                screw(title+" flank retainer",at(side*(w+.6),v,-2.65),side*U,.43)
        brow=[]
        for u,over in [(-w-.44,4.58),(-w+1.8,5.6),(-w+6,6.7),(w-6,6.7),(w-1.8,5.6),(w+.44,4.58)]:
            profile=[(top-.03,-4.50),(top+.80,-4.3),(top+1.10,.3),(top+.64,over-.23),
                     (top+.22,over+.10),(top-.40,over-.04),(top-.26,over-.85),(top+.12,.18),(top-.18,-3.6)]
            brow.append([at(u,v,n) for v,n in profile])
        obj=loft(title+" rolled upper eyebrow",brow,visor,.17)
        obj.data.materials.append(flock)
        for poly in obj.data.polygons:
            if poly.index>0 and (poly.index-1)%9 in (5,6,7):poly.material_index=1
        # Short dressed service leads: plug on actual back housing, slack and
        # compression gland to a small terminal block bolted to the hull.
        line_y=52 if title=="flight" else -52
        u=(origin[1]-line_y)/cg
        for j,r in enumerate((.65,.42)):
            p=at(u+j*2.5,-foot_v+3.8,-depth+1.30)
            tail=V((886.6,line_y+11+j*2.6,89.5))
            collar(title+" circular outlet shoulder",p+N*.33,p-N*1.15,r*1.84,flank,24)
            collar(title+" connector nut",p-N*.95,p-N*2.10,r*1.59,steel,6)
            collar(title+" soft strain relief",p-N*1.9,p-N*4.15,r*1.35,rubber,24,r*1.10)
            end=p-N*4
            pts=[end,end-N*2.6,V((881.8,line_y+.8+j*2.55,86.0)),V((882.6,line_y+3.2+j*2.55,77.0)),
                 V((884.1,line_y+8.5+j*2.6,76.1)),V((883.9,line_y+11+j*2.6,87.1)),tail]
            cable(title+" dressed service lead",pts,r,braid if j==0 else rubber)
            collar(title+" lead ID",end-N*1.22,end-N*2.15,r*1.10,amber,24)
            collar(title+" hull gland",tail+V((.48,0,0)),tail-V((1.50,0,0)),r*1.77,alloy,6)
        beam(title+" sealed twin receptacle",(887.42,line_y+7,89.5),(887.42,line_y+17.1,89.5),2.0,5.0,paint,.36)
    # Original narrow authority footwell luminaire still lives below the bridge.
    for y in (-14.5,14.5):
        beam("lamp carrier strip",(857.1,y,73.15),(axle(y)+1.60,y,76.15),2.1,1.15,paint,.16)
    bpy.context.view_layer.update()
    return group

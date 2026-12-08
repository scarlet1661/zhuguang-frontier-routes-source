"""Serviceable knee-side avionics inlets and glass demister registers, in hull cm."""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def build():
    group=bpy.data.collections.new("K01 line | ventilation hardware")
    bpy.context.scene.collection.children.link(group)
    mats=bpy.data.materials
    coating=mats["Instrument bridge | blue graphite powder coat"]
    oxide=mats["Instrument joint | extruded EPDM"]
    anod=mats["Binnacle | extruded blue-black carrier"]
    sheet=mats["Instrument bridge | bare machined flange"]
    filter_mat=mats.new("Air service | grey cellulose depth media")
    filter_mat.diffuse_color=(.16,.133,.098,1)
    filter_mat.use_nodes=True
    tree=filter_mat.node_tree
    cloth=next(node for node in tree.nodes if node.type=="BSDF_PRINCIPLED")
    cloth.inputs["Base Color"].default_value=filter_mat.diffuse_color
    cloth.inputs["Roughness"].default_value=.91
    cloth.inputs["Sheen Weight"].default_value=.21
    fibres=tree.nodes.new("ShaderNodeTexNoise")
    fibres.inputs["Scale"].default_value=24.
    fibres.inputs["Detail"].default_value=2.1
    tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"],fibres.inputs["Vector"])
    bump=tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.035
    bump.inputs["Strength"].default_value=.22
    tree.links.new(fibres.outputs["Fac"],bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],cloth.inputs["Normal"])
    steel=mats["Instrument bridge | turned stainless"]
    def mesh(name,verts,faces,mat,radius=0):
        me=bpy.data.meshes.new(name)
        me.from_pydata(verts,[],faces)
        me.update()
        me.materials.append(mat)
        ob=bpy.data.objects.new("Air service | "+name,me)
        group.objects.link(ob)
        if radius:
            f=ob.modifiers.new("Bent sheet tool radius","BEVEL")
            f.width=radius; f.segments=3
            ob.modifiers.new("Face-weighted lands","WEIGHTED_NORMAL")
        return ob
    def rings(name,profiles,material,closed=False,bevel=0):
        n=len(profiles[0])
        q=[(r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i)
           for r in range(len(profiles)-1) for i in range(n)]
        if closed:
            q.extend([tuple(reversed(range(n))),tuple(range((len(profiles)-1)*n,len(profiles)*n))])
        return mesh(name,sum(profiles,[]),q,material,bevel)
    def rounded(w,h,r):
        points=[]
        for x,z,a in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            for k in range(9):
                th=math.radians(a+k*90/8)
                points.append((x+r*math.cos(th),z+r*math.sin(th)))
        return points
    def depth_loop(P,w,h,r,d):
        return [P(u,v,d) for u,v in rounded(w,h,r)]
    def punched(name,P,outline,holes,d,material):
        verts=[]; edges=[]
        for loop in [outline,*holes]:
            offset=len(verts)
            verts.extend(map(Vector,loop))
            edges.extend((offset+i,offset+(i+1)%len(loop)) for i in range(len(loop)))
        def inside(x,y,polygon):
            positive=False
            for (xa,ya),(xb,yb) in zip(polygon,polygon[1:]+polygon[:1]):
                if (ya>y)!=(yb>y) and x<(xb-xa)*(y-ya)/(yb-ya)+xa:positive=not positive
            return positive
        xy,_,tri,*_=delaunay_2d_cdt(verts,edges,[],0,.000001)
        faces=[]
        for f in tri:
            x,y=sum((xy[i] for i in f),Vector((0,0)))/len(f)
            if inside(x,y,outline) and not any(inside(x,y,q) for q in holes):faces.append(f)
        return mesh(name,[P(v.x,v.y,d) for v in xy],faces,material)

    # Each removable anti-glare shelf has two captive fasteners. Derive
    # their seats from the evaluated moulding, including its compound slope.
    deps=bpy.context.evaluated_depsgraph_get()
    cups=[ob for ob in bpy.context.scene.objects if "demister captive cup" in ob.name]
    for cup in cups:
        c=cup.matrix_world@(sum((v.co for v in cup.data.vertices),Vector())/len(cup.data.vertices))
        shelf=bpy.data.objects["Instrument joint | removable demist shelf "+("3" if c.y>0 else "1")]
        ev=shelf.evaluated_get(deps)
        inv=ev.matrix_world.inverted()
        hit,loc,normal,_=ev.ray_cast(inv@(c+Vector((0,0,8))),inv.to_3x3()@Vector((0,0,-1)))
        if not hit:raise ValueError("Captive fastener failed to land on the removable demister shelf")
        foot=ev.matrix_world@loc
        axis=(inv.to_3x3().transposed()@normal).normalized()
        if axis.z<0:axis=-axis
        h=axis.cross(Vector((0,1,0))).normalized()
        t=axis.cross(h)
        head=bpy.data.objects[cup.name.replace("demister captive cup","blackened quarter turn")]
        for old in (cup,head):
            old.hide_render=True;old.hide_set(True)
        def turn(rad,height):
            return [foot+axis*height+rad*(h*math.cos(a*math.tau/48)+t*math.sin(a*math.tau/48)) for a in range(48)]
        rings("shelf countersunk eyelet",[turn(r,d) for r,d in
              ((.92,-.11),(.92,.04),(.88,.09),(.66,.09),(.58,-.03))],anod)
        tool_axis=-.42 if c.x<890 else .57
        def top(x,y,z):
            return foot+axis*z+h*(x*math.cos(tool_axis)-y*math.sin(tool_axis))+t*(x*math.sin(tool_axis)+y*math.cos(tool_axis))
        disc=[(.623*math.cos(a*math.tau/48),.623*math.sin(a*math.tau/48)) for a in range(48)]
        slot=[(-.39,-.075),(.39,-.075),(.39,.075),(-.39,.075)]
        punched("quarter-turn driver face",top,disc,[slot],.067,coating)
        rings("quarter-turn drive keyway",[[top(x,y,z) for x,y in slot] for z in (.067,-.102)],oxide)
        mesh("quarter-turn drive floor",[top(x,y,-.102) for x,y in slot],[(0,1,2,3)],oxide)

    for ob in bpy.context.scene.objects:
        if ob.name.startswith(("Avionics cheek | pressed service cover","Cooling port |","Demist plenum | angled louvre")):
            ob.hide_set(True);ob.hide_render=True
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    rack.data=rack.data.copy()
    # Seat the two small carrier studs underneath the removable glass sill.
    from detail_measure import pieces
    for part in pieces(rack):
        mid=(part.xyz.min(0)+part.xyz.max(0))*.5
        if (part.mat=="metal" and len(part.faces)==30 and abs(mid[0]-877.58)<.35
                and abs(abs(mid[1])-117.77)<.35 and abs(mid[2]-140.29)<.35):
            local_drop=rack.matrix_world.to_3x3().inverted()@Vector((0,0,-5.5))
            for idx in part.verts:
                rack.data.vertices[int(idx)].co+=local_drop
    for sign in (-1,1):
        side="port" if sign==1 else "starboard"
        centre=Vector((768,sign*70.648,78))
        along=Vector((1,sign*.46630765,0)).normalized()
        above=Vector((0,0,1))
        out=Vector((.46630765,-sign,0)).normalized()
        def P(u,v,d):
            return centre+along*u+above*v+out*d
        matrix=rack.matrix_world
        inv=matrix.inverted()
        bm=bmesh.new();bm.from_mesh(rack.data)
        # Cut only the local wall layers behind the recessed lip. All other
        # islands of the original rack, including the pedal mechanism, stay whole.
        def coord(vertex):
            p=matrix@vertex.co-centre
            return (p.dot(along),p.z,p.dot(out))
        def overlap(f):
            coords=[coord(v) for v in f.verts]
            return all(max(p[i] for p in coords)>a-.025 and min(p[i] for p in coords)<b+.025
                       for i,(a,b) in enumerate(((-17.4,17.4),(-8.,8.),(-6.7,1.65))))
        area=[f for f in bm.faces if overlap(f)]
        for axis,d in [(along,17.4),(along,-17.4),(above,8.),(above,-8.),(out,-6.7),(out,1.65)]:
            faces=[f for f in area if f.is_valid]
            edges={e for f in faces for e in f.edges}
            verts={v for f in faces for v in f.verts}
            bmesh.ops.bisect_plane(bm,geom=faces+list(edges)+list(verts),plane_co=inv@(centre+axis*d),
                 plane_no=(matrix.to_3x3().transposed()@axis).normalized(),dist=.000003)
            area=[f for f in bm.faces if overlap(f)]
        excise=[]
        for f in area:
            q=matrix@f.calc_center_median()-centre
            if abs(q.dot(along))<17.4 and abs(q.z)<8 and -6.7<q.dot(out)<1.65:excise.append(f)
        if not excise:raise ValueError("The cooling cassette missed its parent shell")
        bmesh.ops.delete(bm,geom=excise,context="FACES")
        bm.to_mesh(rack.data);bm.free();rack.data.update()
        outer=[(-25,-12),(-24,-13),(21,-13),(24,-10),(24,11),(21,13),(-24,13),(-25,12)]
        punched(side+" gasket face",P,[(x*1.03,y*1.03) for x,y in outer],[rounded(33.8,15.0,1.15)],.22,oxide)
        punched(side+" folded service bezel",P,outer,[rounded(35.5,16.2,1.25)],.65,coating)
        rings(side+" external returned metal edge",[[P(u,v,h) for u,v in outer] for h in (.17,.65)],anod,False,.09)
        rings(side+" drawn filter recess",[depth_loop(P,*spec) for spec in
             ((35.5,16.2,1.25,.65),(35.12,15.89,1.18,.59),(34.65,15.42,1.05,.26),
              (33.65,14.54,.96,-.94),(33.35,14.24,.85,-1.15),(33.25,14.15,.78,-5.95))],anod)
        # Six vanes hide the core to a standing knee and open to an oblique
        # seated eye. Their swept pressure faces turn into two real side rails.
        profile=[(1.04,-2.40),(.93,-2.49),(.64,-2.25),(.30,-1.62),(-.08,-.69),
                 (-.30,-.12),(-.27,.04),(-.12,.08),(.14,-.46),(.48,-1.36),(.78,-2.07)]
        for k in range(6):
            z=-6.14+k*2.26
            rows=[[P(u,z+v,h) for v,h in profile] for u in (-16.78,16.78)]
            vane=rings(side+" radiused inlet vane",rows,coating,True,.047)
            vane.data.materials.append(anod)
            for f in vane.data.polygons:
                if f.index in (5,6,7):f.material_index=1
        for x in (-16.56,16.56):
            rows=[[P(x+u,z,d) for u,d in ((-.38,-2.73),(.38,-2.73),(.38,-.20),(-.38,-.20))]
                  for z in (-7.04,7.04)]
            rings(side+" stamped vane anchor strip",rows,anod,True,.08)
        # Screen and pleated core are explicit surfaces behind the vanes.
        # One perforated sheet per side. Shared cell boundaries weld perfectly.
        verts=[];faces=[]
        for iz in range(-9,10):
            for ix in range(-13,14):
                x=ix*1.34+(iz%2)*.67;z=iz*.76
                if abs(x)>15.75 or abs(z)>6.23:continue
                base=len(verts)
                for rx,rz,d in ((.67,.76,-3.60),(.48,.51,-3.62),(.48,.51,-3.80)):
                    verts.extend(P(x+u,z+v,d) for u,v in ((-rx,0),(0,rz),(rx,0),(0,-rz)))
                faces.extend((base+j*4+i,base+j*4+(i+1)%4,base+(j+1)*4+(i+1)%4,base+(j+1)*4+i)
                             for j in (0,1) for i in range(4))
        mesh(side+" expanded air screen",verts,faces,steel)
        verts=[];faces=[]
        for i in range(71):
            d=-4.18-(i%2)*1.43
            verts.extend((P(-16.65+33.3*i/70,-7.04,d),P(-16.65+33.3*i/70,7.04,d)))
            if i:faces.append((2*i-2,2*i-1,2*i+1,2*i))
        mesh(side+" pleated replaceable inlet element",verts,faces,filter_mat)
    # The demister clips follow the original shelf datum and outlet openings.
    # Retain the four pressed edge seals, lower well and glass-facing exit.
    import numpy as np
    stations=(0,66,93,126,160,182,200)
    def sill(y,t):
        a=abs(y);xf=np.interp(a,stations,(888,888,881,864,854,848,856))
        xb=np.interp(a,stations,(913,913,913,913,912,910,909))
        zf=np.interp(a,stations,(146.4,146,140.4,131.4,126.6,119.5,119))
        zb=np.interp(a,stations,(148.8,148.8,148.8,148.8,148.7,144,132))
        return Vector((xf+t*(xb-xf),y,zf+t*(zb-zf)+.16*math.sin(t*math.pi)))
    for a,b in ((-147,-119),(-63,-22),(22,63),(119,147)):
        run=b-a
        def reg(u,v,d):
            return sill(a+u,.60+.18*v)+above*d
        for v in (.035,.965):
            pr=[(-.039,-.10),(.039,-.10),(.039,-1.73),(-.039,-1.73)]
            rings("demister vane rail",[[reg(u,v+t,d) for t,d in pr] for u in (.15,run-.15)],anod,True,.045)
        count=round(run/3.2)
        for j in range(count):
            u=(j+.50)*run/count
            pr=[(-.16,-.32),(.02,-.23),(.27,-.38),(.40,-.69),(.55,-1.12),
                (.87,-1.69),(.81,-1.83),(.68,-1.77),(.26,-1.13),(.12,-.68)]
            rows=[[reg(u+x+(.13 if a<0 else -.13)*v,v,d) for x,d in pr] for v in (.02,.98)]
            rings("demister cambered leaf",rows,anod,True,.042)
        for u in (.25,run-.25):
            rows=[[reg(u+x,v,d) for v,d in ((.02,-1.67),(.04,-.17),(.17,-.24),(.30,-.60),
                    (.78,-.75),(.90,-.63),(.97,-.28),(.97,-1.67))] for x in (-.18,.18)]
            rings("demister clip spring",rows,sheet,True,.045)
    bpy.context.view_layer.update()

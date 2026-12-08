"""Instrument bridge, console return flanges and recessed instrument shelves, in hull cm."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from detail_measure import deck, pieces


PREFIX = "K01 service bridge | "


def build():
    group = bpy.data.collections.new(PREFIX + "flight deck")
    bpy.context.scene.collection.children.link(group)
    mats = bpy.data.materials
    cast = mats["Support finish | warm bead-blast conversion coat"]
    paint = mats["Deck finish | grey-green baked enamel, service polish"]
    graphite = mats["Avionics finish | cold charcoal hard anodise"]
    rubber = mats["E2 | nitrile seals"]
    silver = mats["E2 | bead blasted alloy"]
    ivory = mats["E2 | warm ivory infill"]
    orange = mats["E2 | amber phenolic"]

    def finish(name, col, metal, rough):
        m = mats.new(PREFIX + name)
        m.diffuse_color = (*col, 1)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (*col, 1)
        p.inputs["Metallic"].default_value = metal
        p.inputs["Roughness"].default_value = rough
        return m

    braid = finish("tinned textile sleeve", (.23, .29, .265), .43, .48)
    wire = finish("ochre harness binder", (.33, .154, .049), .17, .57)
    dial = finish("photographic black instrument face", (.012, .020, .023), .09, .66)
    tick = finish("pale green photoluminescent inlay", (.62, .72, .57), .05, .46)
    blue = finish("standby horizon upper drum", (.078, .217, .277), .04, .52)
    earth = finish("standby horizon lower drum", (.27, .15, .084), .04, .58)
    glass = finish("anti-reflective smoke crystal", (.86, .93, .91), .02, .095)
    gp = next(n for n in glass.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    gp.inputs["Transmission Weight"].default_value = 1
    gp.inputs["IOR"].default_value = 1.45
    mix = glass.node_tree.nodes.new("ShaderNodeMixShader")
    clear = glass.node_tree.nodes.new("ShaderNodeBsdfTransparent")
    mix.inputs[0].default_value = .18
    glass.node_tree.links.new(clear.outputs[0], mix.inputs[1])
    glass.node_tree.links.new(gp.outputs[0], mix.inputs[2])
    output = next(n for n in glass.node_tree.nodes if n.type=="OUTPUT_MATERIAL")
    glass.node_tree.links.new(mix.outputs[0], output.inputs[0])

    def mesh(name, verts, faces, material, bevel=0, smooth=False):
        data = bpy.data.meshes.new(PREFIX + name)
        data.from_pydata(verts, [], faces)
        data.materials.append(material)
        data.update()
        obj = bpy.data.objects.new(data.name, data)
        group.objects.link(obj)
        if smooth:
            for poly in data.polygons:
                poly.use_smooth = True
        if bevel:
            b = obj.modifiers.new("Machining radius", "BEVEL")
            b.width = bevel
            b.segments = 3
            b.harden_normals = True
            obj.modifiers.new("Planar normals", "WEIGHTED_NORMAL")
        return obj

    def profile(name, rings, material, bevel=0, smooth=False, caps=True):
        n = len(rings[0])
        faces = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i)
                 for j in range(len(rings)-1) for i in range(n)]
        if caps:
            faces += [tuple(reversed(range(n))), tuple(range(n*(len(rings)-1), n*len(rings)))]
        return mesh(name, [p for row in rings for p in row], faces, material, bevel, smooth)

    def tube(name, path, r, mat):
        curve = bpy.data.curves.new(PREFIX+name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = r
        curve.bevel_resolution = 3
        curve.resolution_u = 6
        spl = curve.splines.new("BEZIER")
        spl.bezier_points.add(len(path)-1)
        for b, p in zip(spl.bezier_points, path):
            b.co = p
            b.handle_left_type = b.handle_right_type = "AUTO"
        curve.materials.append(mat)
        o = bpy.data.objects.new(curve.name, curve)
        group.objects.link(o)
        return o

    def rounded(w, h, r, n=7):
        pts = []
        for sx, sy, start in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
            for a in np.linspace(start,start+90,n):
                a = math.radians(a)
                pts.append((sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)))
        return pts

    def lathe(name, at, rings, mat, count=64, caps=True):
        angles = np.arange(count)*math.tau/count
        return profile(name, [[at(r*math.cos(a),r*math.sin(a),z) for a in angles]
                              for r,z in rings],mat,0,True,caps)

    def text(name, word, origin, ax, size, mat):
        data = bpy.data.curves.new(PREFIX+name,"FONT")
        data.body = word
        data.size = size
        data.align_x = "CENTER"
        data.align_y = "CENTER"
        data.resolution_u = 4
        data.materials.append(mat)
        o = bpy.data.objects.new(data.name,data)
        group.objects.link(o)
        o.matrix_world = Matrix(np.array(ax).T).to_4x4()
        o.matrix_world.translation = origin
        o.visible_shadow = False

    def subtract(target, cutter):
        mod = target.modifiers.new("Machine access pocket","BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "MANIFOLD"
        mod.object = cutter
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
        target.modifiers.clear()
        old = target.data
        target.data = new
        bpy.data.meshes.remove(old)
        bpy.data.objects.remove(cutter,do_unlink=True)

    # The older palm cover was a single planar cap inside a row of almost
    # invisible stitches. Keep its bolted shoe and bottom binding, then tailor
    # a top and boxing into the same footprint. Both shades are continuous
    # across the sewn shoulder except for polish under the heel of the hand.
    textile = finish("slate waxed plain weave", (.100,.125,.124), .02, .76)
    textile_p = next(n for n in textile.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    textile_p.inputs["Sheen Weight"].default_value=.27
    textile_p.inputs["Sheen Roughness"].default_value=.68
    lining = finish("dark rubberized woven boxing",(.049,.065,.067),.02,.68)
    yarn = finish("undyed waxed saddle thread",(.32,.31,.251),.01,.81)
    def roughmap(m):
        p=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        nodes=m.node_tree.nodes
        links=m.node_tree.links
        geom=nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        stretched=nodes.new("ShaderNodeVectorMath")
        stretched.operation="MULTIPLY"
        stretched.inputs[1].default_value=(.46,1.15,.74)
        links.new(geom,stretched.inputs[0])
        a=nodes.new("ShaderNodeTexWave")
        a.bands_direction="X"
        b=nodes.new("ShaderNodeTexWave")
        b.bands_direction="Y"
        for n,scale in ((a,5.4),(b,6.8)):
            links.new(stretched.outputs[0],n.inputs["Vector"])
            n.inputs["Scale"].default_value=scale
            n.inputs["Distortion"].default_value=.47
            n.inputs["Detail Scale"].default_value=.57
        woven=nodes.new("ShaderNodeMath")
        woven.operation="MULTIPLY"
        links.new(a.outputs["Fac"],woven.inputs[0])
        links.new(b.outputs["Fac"],woven.inputs[1])
        bump=nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value=.022
        bump.inputs["Strength"].default_value=.30
        links.new(woven.outputs[0],bump.inputs["Height"])
        links.new(bump.outputs[0],p.inputs["Normal"])
    roughmap(textile)
    roughmap(lining)
    for old in list(bpy.context.scene.objects):
        if old.name.startswith(("Palm rest | pressed welt","Palm rest | lock stitch")):
            bpy.data.objects.remove(old,do_unlink=True)
        elif old.name.startswith("Palm pad | rigid support"):
            bm=bmesh.new()
            bm.from_mesh(old.data)
            skin_index=old.data.materials.find("E2 | woven palm rest")
            assert skin_index>=0
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==skin_index],context="FACES")
            bm.to_mesh(old.data)
            bm.free()
            old.data.update()

    def perimeter(w,h,r,spacing=.55):
        polygon=np.array(rounded(w,h,r,17))
        polygon=np.vstack((polygon,polygon[0]))
        cum=np.r_[0,np.cumsum(np.linalg.norm(np.diff(polygon,axis=0),axis=1))]
        length=cum[-1]
        def sample(v):
            v%=length
            j=min(len(cum)-2,max(0,np.searchsorted(cum,v,side="right")-1))
            return polygon[j]+(polygon[j+1]-polygon[j])*(v-cum[j])/(cum[j+1]-cum[j])
        return np.array([sample(v) for v in np.linspace(0,length,int(length/spacing),endpoint=False)]),sample,length

    def tailored_pad(deck_point, side):
        centre=9.6 if side==-1 else 4.8
        def ztop(x,y):
            # Distance to the rounded seam. Filling rounds at the edge and
            # compresses under the right/left palm, tapering toward the wrist.
            dx,dy=abs(x)-20.15,abs(y)-5.22
            d=3.35-(math.hypot(max(dx,0),max(dy,0))+min(max(dx,dy),0))
            crown=1.65*(1-math.exp(-max(0,d)/1.64))
            hand=math.exp(-((x-centre)/8.1)**2-((y-.65)/4.95)**2)
            pinch=0.
            for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1)):
                along=(x-sx*20.1)*sx+(y-sy*5.75)*sy
                across=(x-sx*20.1)*sx-(y-sy*5.75)*sy
                pinch+=.20*math.exp(-((along+.7)/2.15)**2-(across/.78)**2)
            return 118.03+crown-.94*hand*(1-math.exp(-max(0,d)/.92))-pinch
        def surface(x,y,d=0):
            return deck_point(x,-26+y,ztop(x,y)+d)
        outline,_,_=perimeter(47.0,17.14,3.35)
        loops=[]
        for scale, z in ((1.004,117.26),(1.011,117.50),(1.006,117.74)):
            loops.append([deck_point(x*scale,y*scale-26,z) for x,y in outline])
        loops.append([surface(x,y) for x,y in outline])
        profile("wrapped wrist pad boxing",loops,lining,0,True,False)
        vs=[]; fs=[]
        n=len(outline)
        for scale in np.linspace(1,.035,29):
            for x,y in outline*scale:
                vs.append(surface(x,y))
            if len(vs)>n:
                j=len(vs)-2*n
                for i in range(n):
                    fs.append((j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i))
        centre_id=len(vs)
        vs.append(surface(0,0))
        fs.extend((centre_id-n+i,centre_id-n+(i+1)%n,centre_id) for i in range(n))
        mesh("bias cut padded cover with off-centre hand depression",vs,fs,textile,0,True)
        path,_,_=perimeter(44.5,14.65,2.93,.85)
        # The piping is a narrow folded lip at the seam. A twin-needle
        # topstitch goes below the surface at the ends of each stitch.
        p1=[surface(x,y,.012) for x,y in path]
        obj=tube("top to boxing piping",p1,.091,lining)
        obj.data.splines[0].use_cyclic_u=True
        vertices=[]; faces=[]
        for w,h,r in ((43.5,13.65,2.64),(45.62,15.77,3.15)):
            _,sampler,length=perimeter(w,h,r)
            pitch=length/max(1,round(length/.73))
            for s in np.arange(0,length-.0001,pitch):
                first=len(vertices)
                for t,rel in ((.06,-.04),(.18,.052),(.46,.095),(.72,.065),(.89,-.04)):
                    x,y=sampler(s+t*pitch)
                    front=sampler(s+t*pitch+.012);back=sampler(s+t*pitch-.012)
                    direction=front-back
                    sidevec=np.array((-direction[1],direction[0]))/np.linalg.norm(direction)
                    for aa in np.arange(7)*math.tau/7:
                        xx,yy=np.array((x,y))+sidevec*.073*math.cos(aa)
                        vertices.append(surface(xx,yy,rel+.047*math.sin(aa)))
                for k in range(4):
                    j=first+k*7
                    for i in range(7):
                        faces.append((j+i,j+(i+1)%7,j+7+(i+1)%7,j+7+i))
        mesh("twin needle returning through cover",vertices,faces,yarn,0,True)

    def polish_at_hands(mat,marks,value):
        from cabin_finishing import contact_mask
        nt=mat.node_tree
        p=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        slot=p.inputs["Roughness"]
        pos=nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        mask=contact_mask(nt.nodes,nt.links,pos,marks)
        mix=nt.nodes.new("ShaderNodeMixRGB")
        if slot.links:
            nt.links.new(slot.links[0].from_socket,mix.inputs[1])
        else:
            mix.inputs[1].default_value=(slot.default_value,)*3+(1,)
        mix.inputs[2].default_value=(value,)*3+(1,)
        nt.links.new(mask,mix.inputs[0])
        nt.links.new(mix.outputs[0],slot)
    wrist_marks=[]
    painted_marks=[]

    # Remove just the two closed solid castings. Use the actual cast profile
    # for the outer boundary so the foot and indexed trunnion stay in position.
    rack = bpy.data.objects["Reference rack, pedal shaft and side stations"]
    castings = [p for p in pieces(rack) if p.mat == cast.name]
    assert len(castings)==2, "The two unmodified display supports are required"
    for part in castings:
        sign = int(np.sign(part.xyz[:,1].mean()))
        index = {int(vid):i for i,vid in enumerate(part.verts)}
        faces = [tuple(index[v] for v in rack.data.polygons[f].vertices) for f in part.faces]
        bearing = mesh("cored display stanchion",part.xyz.tolist(),faces,cast)
        # Source rack uses separately indexed vertices at its shading seams.
        bm = bmesh.new()
        bm.from_mesh(bearing.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.003)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        # The de-indexed source includes tiny return folds around the feet.
        # This can make Blender's reference face point into the closed solid.
        # A negative winding makes DIFFERENCE leave the cutter's front cap.
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.normal_update()
        bm.to_mesh(bearing.data)
        bm.free()
        cy = sign*104.38
        bore = rounded(13.50,57.0,3.65,10)
        cutter = profile("pocket tool", [[(x,cy+u,98.3+v) for u,v in bore]
                                          for x in (837,865.25)],cast)
        subtract(bearing,cutter)
        assert min(v.co.x for v in bearing.data.vertices)>=part.xyz[:,0].min()-.01, bearing.name
        b = bearing.modifiers.new("Eased pocket lips","BEVEL")
        b.width = .40
        b.segments = 4
        b.harden_normals = True
        bearing.modifiers.new("Casting normals","WEIGHTED_NORMAL")

        def w(x, y, z):
            return (x, cy+sign*y, z)
        # Two terminated looms enter under the top lip. Each collar has a
        # hex coupling, short strain relief, and a witness band on the sleeve.
        for k, (y, radius, sleeve) in enumerate(((-2.5,1.32,braid),(2.65,.94,rubber))):
            path=[w(859.8,y,69.6),w(859.8,y,78),w(861.55,y-.35,89),
                  w(861.65,y-.35,103),w(860.25,y,114),w(860.25,y,121.5)]
            tube("loom inside display support",path,radius,sleeve)
            for z, x in ((71.3,859.8),(119.2,860.25)):
                orient=lambda u,v,d,x=x,z=z: w(x+u,y+v,z+d)
                lathe("strain relief sleeve",orient,[(radius*1.10,-2.5),(radius*1.31,-1.8),
                       (radius*1.31,.15),(radius*1.01,.95)],rubber,32)
                lathe("bushed through connection",orient,[(radius*1.62,.76),(radius*1.79,1.05),
                       (radius*1.79,2.8),(radius*1.57,3.05)],silver,6)
                lathe("terminated conduit",orient,[(radius*1.39,2.8),(radius*1.39,7.7)],graphite,28)
            for z in (82.6,111.1):
                x = 860.45 if z<90 else 860.98
                at = lambda u,v,d,x=x,z=z: w(x+u,y+v-.20,z+d)
                lathe("cable identification ferrule",at,[(radius*1.05,-.44),(radius*1.06,.44)],wire,32)
        # Milled narrow strap compresses both runs against the inner wall,
        # with both ends turned back and seated in the pocket floor.
        rails = [(-5.8,865.4),(-5.1,864.6),(-4.8,861.5),(-3.3,860),(-2.2,859.7),
                 (-.85,861.1),(.2,861.6),(1.10,860.6),(2.45,860.15),
                 (3.4,860.7),(4.4,862.4),(4.95,865.1),(5.8,865.5)]
        for z in (89.6,103.4):
            profile("formed double cable saddles",
                    [[w(x+dx,y,z+dz) for dx,dz in ((0,-.82),(.31,-.82),(.31,.82),(0,.82))]
                     for y,x in rails],silver,.075)
    bm = bmesh.new()
    bm.from_mesh(rack.data)
    bm.faces.ensure_lookup_table()
    to_remove = [bm.faces[i] for p in castings for i in p.faces]
    bmesh.ops.delete(bm,geom=to_remove,context="FACES")
    bm.to_mesh(rack.data)
    bm.free()
    rack.data.update()

    for side in (-1,1):
        o,axes = deck(side)
        def deck_point(x,y,z):
            return o+np.array((x,y,z))@axes
        tailored_pad(deck_point,side)
        wrist_marks.append((deck_point(9.6 if side<0 else 4.8,-25.35,119),(8.2,6.0,2)))
        painted_marks.extend(((deck_point(22 if side<0 else -19,-13,119),(4.4,6.2,3.3)),
                              (deck_point(14 if side<0 else 7,14,119),(4.2,7.0,3.0))))
        # One continuous folded coaming from the rear wrist roll to the
        # outboard end of the side display. The narrowed ends run home into
        # the existing skin. The raised hem sits outside the control sweep.
        stations = [(-33,23.1,115.0,1.1),(-28,25.1,116.1,2.35),
                    (-19,26.6,116.1,3.0),(0,26.9,116.1,4.1),
                    (29,26.9,116.1,4.3),(38,28.2,115.7,4.0),
                    (47,33.6,115.15,4.05),(58,42.1,113.9,4.6),
                    (66,47.4,113.5,5.15),(72,48.3,114.1,4.9),
                    (76,46.3,117.3,2.1)]
        section=[(-1.55,-1.3),(1.70,-1.3),(1.70,.38),(1.45,.89),
                 (.78,1),(-.1,.98),(-1.45,.35),(-1.55,.10)]
        rail=profile("drawn outboard stiffener",
                     [[deck_point(side*(x+dx),y,z+(dz*h if dz>0 else dz))
                       for dx,dz in section] for y,x,z,h in stations],paint,.21)
        # Top glint remains painted; a single rolled return gives an actual
        # radius and a toe for the lip, rather than a drawn line.
        for poly in rail.data.polygons:
            poly.use_smooth = poly.index%len(section) in (3,4)
        # Recessed, sloped analogue backups between existing rocker shelf
        # and cooling intake. Their rear flange is flush with the wing, the
        # instruments descend into the enclosure through actual bores.
        slope=.395
        tilt=math.atan(slope)
        normal=np.array((0,-math.sin(tilt),math.cos(tilt)))
        tangent=np.array((0,math.cos(tilt),math.sin(tilt)))
        ax=np.array((axes[0],tangent@axes,normal@axes))
        base=deck_point(0,56.4,117.95)
        def at(x,y,z):
            return base+np.array((x,y,z))@ax
        outside=rounded(36.6,12.4,1.52)
        mid=rounded(36.4,12.2,1.47)
        top=rounded(35.65,11.57,1.33)
        bottom=[deck_point(x,56.4+y,113.10) for x,y in outside]
        case=profile("backup panel integral formed seat",[bottom,[at(x,y,-.60) for x,y in mid],
                     [at(x,y,-.15) for x,y in top]],paint,.14)
        # Apertures, deck face and gasket are part of the same manufactured
        # enclosure. Distinct cuts leave room for actual recessed dials.
        dials = [(-9.75,4.26),(1.0,4.26)] if side==-1 else [(-1.0,4.26),(9.75,4.26)]
        for cx, r in dials:
            ring=lambda u,v,z: at(cx+u,v,z)
            tool = lathe("gauge pocket tool",ring,[(r+.1,-7),(r+.1,2)],graphite)
            subtract(case,tool)
            lathe("blackened retaining ring",ring,[(r+.17,-.55),(r+.37,-.13),
                  (r+.40,.19),(r+.26,.44),(r-.23,.52),(r-.44,.25),
                  (r-.5,-.47)],graphite,72,False)
            lathe("exposed machined crystal lip",ring,[(r-.20,.50),(r-.12,.53),
                  (r-.07,.55),(r-.02,.49)],silver,72,False)
            lathe("printed dial base",ring,[(r-.43,-.82),(r-.43,-.65)],dial,64)
            lathe("domed gauge crystal",ring,[(r-.23,.15),(r-.4,.45),
                  (r*.66,.60),(.06,.72)],glass,72)
            is_horizon = side==1 and cx<0
            if is_horizon:
                for sign,col in ((1,blue),(-1,earth)):
                    angles=np.linspace(0,math.pi,48)
                    vs=[ring(0,0,-.56)]+[ring((r-.60)*math.cos(a),sign*(r-.60)*math.sin(a),-.56) for a in angles]
                    mesh("backup horizon pigment",vs,[(0,i,i+1) for i in range(1,len(vs)-1)],col)
                for step in (-2,-1,0,1,2):
                    length=2.95 if step==0 else .90 if abs(step)==1 else 1.45
                    tube("horizon ladder",[ring(-length,step*.80,-.42),ring(length,step*.80,-.42)],.052,ivory)
                tube("fixed bank reference",[ring(-1.8,0,-.21),ring(-.55,0,-.21),ring(0,-.25,-.21),
                     ring(.55,0,-.21),ring(1.8,0,-.21)],.105,orange)
            else:
                indices=[]; faces=[]
                def mark(a,r0,r1,width):
                    i=len(indices);u,v=math.cos(a),math.sin(a)
                    indices.extend([ring(u*d-v*w,v*d+u*w,-.52)
                                    for d,w in ((r0,-width),(r1,-width),(r1,width),(r0,width))])
                    faces.append((i,i+1,i+2,i+3))
                # Ground-power-on is the same static inspection pose as the
                # digital electrical page (28.2 V and cabin pressure 101 kPa).
                # Use one scale for engraving, labels and pointer deflection.
                if side>0:
                    word,full_scale,reading="kPa",120,101
                elif cx<0:
                    word,full_scale,reading="VOLTS",36,28.2
                else:
                    word,full_scale,reading="AMPS",100,54
                def dial_angle(fraction):
                    return math.radians(220-260*fraction)
                for j in range(37):
                    a=dial_angle(j/36)
                    mark(a,r-(1.35 if j%6==0 else .97),r-.64,.058 if j%6==0 else .031)
                mesh("indexed dial graduations",indices,faces,tick)
                angle = dial_angle(reading/full_scale)
                dx,dy=math.cos(angle),math.sin(angle)
                needle=[ring(dx*d-dy*w,dy*d+dx*w,-.28) for d,w in
                        ((-1.0,-.16),(1.75,-.19),(3.30,-.07),(3.36,0),(3.25,.09),(-1,.16))]
                mesh("blade indicator",needle,[tuple(range(6))],tick)
                lathe("needle pivot",ring,[(.38,-.36),(.34,-.17),(.20,-.12)],graphite,24)
                text("gauge legend",word,ring(0,-1.54,-.49),ax,.76,ivory)
                for frac in (0,.5,1.):
                    a=dial_angle(frac)
                    val=str(round(frac*full_scale))
                    text("dial number",val,ring(2.37*math.cos(a),2.37*math.sin(a),-.48),ax,.75,tick)
        # The narrow scalloped wheel is mounted in a real recess beside the
        # gauge pair. It is accessible in the normal hand movement from the shelf.
        x = 12.1 if side==-1 else -12.1
        rim=lambda a,b,c:at(x+a,b,c)
        for r,z in ((2.65,-.12),):
            lathe("dimmer fixed bezel",rim,[(r,z),(r,z+.20),(r-.26,z+.40)],graphite)
        nr=72;phi=np.arange(nr)*math.tau/nr
        profile("edge scalloped instrument dimmer",[[rim((rad+.105*math.cos(18*t))*math.cos(t),
                (rad+.105*math.cos(18*t))*math.sin(t),z) for t in phi]
                for rad,z in ((1.72,.22),(1.94,.5),(1.94,1.50),(1.76,1.7))],graphite,0,True)
        tube("dimmer index",[rim(0,1.00,1.71),rim(0,1.6,1.71)],.10,ivory)
        text("dimmer legend","PANEL",rim(0,-3.55,-.11),ax,.92,ivory)
        for px in (-16.5,16.5):
            for yy in (-4.45,4.45):
                here=lambda u,v,z:at(px+u,yy+v,z)
                lathe("quarter turn keeper",here,[(.39,-.21),(.43,-.13),(.39,-.08)],silver,24)
                tube("keeper drive",[here(-.22,0,-.066),here(.22,0,-.066)],.052,graphite)
    polish_at_hands(textile,wrist_marks,.46)
    polish_at_hands(paint,painted_marks,.31)
    bpy.context.view_layer.update()
    return group

"""Kestrel console workshop pass, measured in centimetres on the two installed decks."""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from detail_measure import deck


def finish(name, color, metal=0, rough=.5, grain=0, grain_scale=4):
    m=bpy.data.materials.new("Field | "+name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    p=next(v for v in n if v.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    if grain:
        tex=n.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value=grain_scale
        tex.inputs["Detail"].default_value=2.5
        link(n.new("ShaderNodeNewGeometry").outputs["Position"],tex.inputs["Vector"])
        bump=n.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value=grain
        bump.inputs["Strength"].default_value=.34
        link(tex.outputs["Fac"],bump.inputs["Height"])
        link(bump.outputs["Normal"],p.inputs["Normal"])
        remap=n.new("ShaderNodeMapRange")
        remap.inputs["To Min"].default_value=rough-.12
        remap.inputs["To Max"].default_value=rough+.11
        link(tex.outputs["Fac"],remap.inputs["Value"])
        link(remap.outputs[0],p.inputs["Roughness"])
    return m


def rounded(cx,cy,width,height,r,steps=8):
    return [(cx+sx*(width/2-r)+r*math.cos(t),cy+sy*(height/2-r)+r*math.sin(t))
            for sx,sy,start in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270))
            for t in np.radians(np.linspace(start,start+90,steps))]


def build(folder):
    scene=bpy.context.scene
    col=bpy.data.collections.new("K01 | serviceable flight strip and navigation input")
    scene.collection.children.link(col)
    right=deck(1)
    def point(x,y,z):
        return Vector(right[0]+np.array([x,y,z])@right[1])
    pitch=math.radians(7)
    cs,sn=math.cos(pitch),math.sin(pitch)
    def keypoint(x,y,z):
        return point(x,19+y*cs-z*sn,118.66+y*sn+z*cs)
    def mesh(name,verts,faces,mats,assignment=None,smooth=()):
        me=bpy.data.meshes.new(name)
        me.from_pydata(verts,[],faces)
        for m in mats: me.materials.append(m)
        me.update()
        if assignment is not None: me.polygons.foreach_set("material_index",assignment)
        for i in smooth: me.polygons[i].use_smooth=True
        ob=bpy.data.objects.new("Survey | "+name,me)
        col.objects.link(ob)
        return ob
    def rows(name,rings,mats,ids,cap=False,smooth=False):
        n=len(rings[0])
        faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
               for j in range(len(rings)-1) for i in range(n)]
        indices=[i for i in ids for _ in range(n)]
        side_count=len(faces)
        if cap:
            faces.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
            indices.append(ids[-1])
        return mesh(name,[v for ring in rings for v in ring],faces,mats,indices,
                    range(side_count) if smooth else ())
    def prim(mat):
        return next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    oxide=finish("dark phosphated steel",(.032,.044,.045),.78,.43,.010)
    steel=finish("directionally brushed clip steel",(.26,.30,.29),.94,.30,.003)
    prim(steel).inputs["Anisotropic"].default_value=.53
    rubber=finish("graphite key skirt",(.020,.028,.030),.02,.68,.025)
    keys=finish("double-shot pale grey keys",(.29,.335,.315),.02,.44,.016,6.1)
    keyfn=finish("blue slate modifier keys",(.093,.17,.19),.02,.47,.016,6.1)
    lacquer=finish("dark amber-grey keyboard carrier",(.101,.128,.127),.31,.48,.015)
    lightink=finish("ivory double-shot legend",(.67,.72,.63),.01,.55,.004)
    graphite=finish("dark graphite print",(.029,.044,.042),0,.49)
    tray=finish("deep-drawn grey route pocket",(.075,.098,.094),.25,.49,.013)
    paper=finish("matt rag paper",(.62,.63,.51),0,.88,.007)
    image=bpy.data.images.load(str((folder/"route-strip.png").resolve()),check_existing=True)
    if not image.packed_file: image.pack()
    nt=paper.node_tree
    tex=nt.nodes.new("ShaderNodeTexImage")
    tex.image=image
    nt.links.new(tex.outputs["Color"],prim(paper).inputs["Base Color"])
    # Cut a through-opening in the *existing* top sheet. The original lower
    # casting is at 117.6. The folded floor below sits clear of that casting.
    top=bpy.data.objects["Console | uninterrupted top skin outside service recess.001"]
    bm=bmesh.new(); bm.from_mesh(top.data)
    inv=top.matrix_world.inverted()
    for axis,value in ((0,-16.6),(0,16.6),(1,-13.15),(1,-5.72)):
        p=point(value,0,119.3) if axis==0 else point(0,value,119.3)
        normal=(top.matrix_world.to_3x3().transposed()@Vector(right[1][axis])).normalized()
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                               plane_co=inv@p,plane_no=normal,dist=.00003)
    doomed=[]
    for face in bm.faces:
        x,y,_=(np.array(top.matrix_world@face.calc_center_median())-right[0])@right[1].T
        if -16.6<x<16.6 and -13.15<y<-5.72: doomed.append(face)
    if not doomed: raise ValueError("dispatch pocket misses the worktop")
    bmesh.ops.delete(bm,geom=doomed,context="FACES")
    bm.to_mesh(top.data); bm.free(); top.data.update()
    cy=(-13.15-5.72)/2
    specs=[(33.35,7.58,.04,119.27),(33.13,7.37,.075,119.31),(32.92,7.16,.12,119.23),
           (32.81,7.07,.13,119.04),(32.68,6.91,.14,118.55),(32.18,6.46,.16,118.40)]
    rows("folded strip pocket and burnished mouth",
         [[point(x,y,z) for x,y in rounded(0,cy,h,v,r)] for h,v,r,z in specs],
         [tray,steel,oxide],[0,1,0,0,2],True)
    # The operator's replaceable paper has independent edges, thickness and
    # restrained curl between the two real leaf springs. Project its own UVs.
    nx,ny=34,12
    def form(u,v):
        return (118.695+.055*math.sin(math.pi*u)*math.cos(v*math.pi)
                +.08*math.sin(2*math.pi*u+.2)*math.sin(v*math.pi)
                +.15*(math.exp(-((u-.93)/.07)**2))*v**3)
    vs=[point((u/nx-.5)*30.95,cy+(v/ny-.5)*6.18,form(u/nx,v/ny)) for v in range(ny+1) for u in range(nx+1)]
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    leaf=mesh("replaceable flight dispatch slip",vs,fs,[paper],smooth=range(len(fs)))
    uv=leaf.data.uv_layers.new(name="Printed stock")
    for poly in leaf.data.polygons:
        for k in poly.loop_indices:
            j,i=divmod(leaf.data.loops[k].vertex_index,nx+1)
            uv.data[k].uv=(i/nx,j/ny)
    so=leaf.modifiers.new("Die cut paper edge","SOLIDIFY"); so.thickness=.022
    # Each clip is screwed beside the sheet, rises over its edge then springs
    # back to the top. Its tip turns up to receive the next dispatch slip.
    for side in (-1,1):
        path=[(16.05,118.44),(15.81,118.44),(15.61,118.55),(15.49,118.77),
              (15.32,118.87),(15.04,118.79),(14.76,118.74),(14.48,118.75),(14.26,118.92)]
        loop=[(-1.80,0),(-1.60,-.071),(1.60,-.071),(1.80,0),(1.60,.035),(-1.60,.035)]
        spring_metal=finish("satin spring ribbon "+str(side),(.158,.178,.170),.90,.43,.003)
        rows("tempered strip spring",[[point(side*x,cy+y,z+dh) for y,dh in loop]
             for x,z in path],[spring_metal],[0]*(len(path)-1),True)
        for dy in (-1.03,1.03):
            ring_xy=lambda r,z:[point(side*15.91+r*math.cos(i*math.tau/24),
                                      cy+dy+r*math.sin(i*math.tau/24),z) for i in range(24)]
            rows("spun rivet fixing spring to floor",[ring_xy(.15,118.47),ring_xy(.16,118.50),
                 ring_xy(.10,118.53),ring_xy(.036,118.51)], [oxide],[0,0,0],True,True)
    # Replace the twelve cloned square caps. The molded key top has a smooth
    # cylindrical dish; its legend follows the surface at the print location.
    oldkeys=[ob for ob in scene.objects if ob.name.startswith("Entry key | dust")]
    if len(oldkeys)!=12: raise ValueError(("baseline navigation keys",len(oldkeys)))
    for ob in oldkeys: bpy.data.objects.remove(ob,do_unlink=True)
    for ob in list(scene.objects):
        if (ob.name.startswith("Number five |") or ob.type=="FONT" and ob.name.startswith("Legend |")
              and ob.location.y<0 and ob.data.body in set("1234567890+−")):
            bpy.data.objects.remove(ob,do_unlink=True)
    carrier=bpy.data.objects["Navigation keys | punched keyboard carrier"]
    carrier.data.materials[0]=lacquer
    kbasis=np.array([right[1][0],cs*right[1][1]+sn*right[1][2],-sn*right[1][1]+cs*right[1][2]])
    def legend(word,x,y,z,mat,size):
        f=bpy.data.curves.new("Double shot legend","FONT")
        f.body=word; f.size=size; f.align_x="CENTER"; f.align_y="CENTER"; f.resolution_u=6
        f.materials.append(mat)
        obj=bpy.data.objects.new("Survey | key "+word,f); col.objects.link(obj)
        obj.matrix_world=Matrix(kbasis.T).to_4x4(); obj.matrix_world.translation=keypoint(x,y,z)
    nums=[("1","2","3","+"),("4","5","6","−"),("7","8","9","0")]
    for row,y in enumerate((11,7.6,4.2)):
        for column,x in enumerate((1.,4.6,8.2,11.8)):
            capmat=keyfn if column==3 else keys
            rings=[]
            for width,height,r,z in ((2.63,2.46,.24,-.22),(2.62,2.46,.25,.065),
                                      (2.43,2.26,.23,.085),(2.29,2.13,.22,.55),
                                      (2.22,2.07,.23,.68),(2.09,1.95,.22,.78)):
                rings.append([keypoint(u,v,z) for u,v in rounded(x,y,width,height,r)])
            for rx in (1.,.82,.62,.40,.18,.018):
                rings.append([keypoint(u,v,.754+.109*((u-x)/1.03)**2+.024*((v-y)/.95)**2)
                              for u,v in rounded(x,y,2.05*rx,1.90*rx,.21*rx)])
            rows("sculptured navigation key",rings,[rubber,capmat],[0,0,0,1,1]+[1]*6,True,True)
            legend(nums[row][column],x,y,.780,lightink if column==3 else graphite,1.16)
            if row==1 and column==1:
                for offset in (-.22,0,.22):
                    rows("moulded home mark",[[keypoint(u,v,h) for u,v in rounded(x+offset,y-.65,.09,.20,.035)]
                          for h in (.773,.823)],[capmat],[0],True,True)
    # Machine the narrow land directly into the existing folded edge. It
    # catches grazing light on handled lengths only. Far corners keep enamel.
    for side,surface in enumerate([bpy.data.objects["Console | folded perimeter return"],
                                   bpy.data.objects["Console | folded perimeter return.001"]]):
        bm=bmesh.new(); bm.from_mesh(surface.data)
        for z in (119.065,119.155):
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                   plane_co=(0,0,z),plane_no=(0,0,1),dist=.0001)
        surface.data.materials.append(steel)
        basis=deck(-1 if side==0 else 1)
        for face in bm.faces:
            u,v,z=(np.array(face.calc_center_median())-basis[0])@basis[1].T
            if 119.065<z<119.155 and (v<-.1 or abs(u)>23 and v<32):
                face.material_index=len(surface.data.materials)-1
        bm.to_mesh(surface.data); bm.free(); surface.data.update()
    # Restore visible material separation between the topcoat, machined lands
    # and handling surfaces at the *same* lighting. Base coat stays on the skin.
    for side in (-1,1):
        suffix="" if side<0 else ".001"
        worktop=bpy.data.objects["Console | uninterrupted top skin outside service recess"+suffix]
        coat=finish("pore-finished service console "+str(side),(.116,.145,.145),.22,.50,.018,3.3)
        from cabin_finishing import contact_mask
        origin,ax=deck(side)
        marks=[(origin+np.array((u,v,119.3))@ax,radii) for u,v,radii in
               ((-11,-8,(7,4.7,2.5)),(17,-10,(6,5.1,2.8)),(18,8,(3.5,8,2)))]
        n=coat.node_tree.nodes; ln=coat.node_tree.links
        p=prim(coat)
        r=p.inputs["Roughness"]
        old=r.links[0].from_socket
        mask=contact_mask(n,ln,n.new("ShaderNodeNewGeometry").outputs["Position"],marks)
        mx=n.new("ShaderNodeMixRGB"); ln.new(old,mx.inputs[1]); mx.inputs[2].default_value=(.29,.29,.29,1)
        ln.new(mask,mx.inputs[0]); ln.new(mx.outputs[0],r)
        worktop.data.materials[0]=coat
        # The three independent channels encode exposed metal, tool marks and
        # polished paint. They are pinned to the developed sheet in hull cm.
        uv=worktop.data.uv_layers.new(name="Worktop wear in cm")
        for loop in worktop.data.loops:
            position=worktop.matrix_world@worktop.data.vertices[loop.vertex_index].co
            u,v,_=(np.array(position)-origin)@ax.T
            uv.data[loop.index].uv=((u+25)/50,(v+15)/54)
        tex=n.new("ShaderNodeTexImage")
        fname="port-witness.png" if side<0 else "starboard-witness.png"
        tex.image=bpy.data.images.load(str((folder/fname).resolve()),check_existing=True)
        tex.image.colorspace_settings.name="Non-Color"; tex.image.pack()
        coord=n.new("ShaderNodeUVMap");coord.uv_map=uv.name
        ln.new(coord.outputs[0],tex.inputs["Vector"])
        separate=n.new("ShaderNodeSeparateColor");ln.new(tex.outputs["Color"],separate.inputs[0])
        color=n.new("ShaderNodeMixRGB")
        color.inputs[1].default_value=(.076,.099,.100,1)
        color.inputs[2].default_value=(.38,.392,.349,1)
        ln.new(separate.outputs[0],color.inputs[0]);ln.new(color.outputs[0],p.inputs["Base Color"])
        met=n.new("ShaderNodeMapRange")
        met.inputs["To Min"].default_value=.23;met.inputs["To Max"].default_value=.92
        ln.new(separate.outputs[0],met.inputs[0]);ln.new(met.outputs[0],p.inputs["Metallic"])
        for socket,roughness in ((2,.26),(1,.32),(0,.35)):
            blend=n.new("ShaderNodeMixRGB");ln.new(r.links[0].from_socket,blend.inputs[1])
            blend.inputs[2].default_value=(roughness,)*3+(1,)
            ln.new(separate.outputs[socket],blend.inputs[0]);ln.new(blend.outputs[0],r)
    # Replace the original narrow bright rods at the edges of the four demist
    # slots with continuous folded lips. The inner radius descends into the
    # genuine cut in the glare shield. All of the original fins remain inside.
    for ob in list(scene.objects):
        if ob.name.startswith("Demist | rolled opening edge"):
            bpy.data.objects.remove(ob,do_unlink=True)
    felt=finish("flocked glare shield",(.024,.031,.030),.035,.80,.035,2.6)
    prim(felt).inputs["Sheen Weight"].default_value=.23
    cowl=bpy.data.objects["Sill | developed anti-glare surface"]
    cowl.data.materials[0]=felt
    def surface(y,t):
        ys=(0,66,93,126,160,182,200)
        xx=np.interp(abs(y),ys,(888,888,881,864,854,848,856))
        zz=np.interp(abs(y),ys,(146.4,146,140.4,131.4,126.6,119.5,119))
        xb=np.interp(abs(y),ys,(913,913,913,913,912,910,909))
        zb=np.interp(abs(y),ys,(148.8,148.8,148.8,148.8,148.7,144,132))
        return Vector((xx+(xb-xx)*t,y,zz+(zb-zz)*t+.16*math.sin(t*math.pi)))
    for lo,hi in ((-147,-119),(-63,-22),(22,63),(119,147)):
        center=(lo+hi)/2
        length=hi-lo
        depth=surface(center,1).x-surface(center,0).x
        rings=[]
        for margin,height in ((.70,-.035),(.49,.102),(.21,.17),(.045,.095),(-.10,-.025),(-.25,-.40)):
            rr=rounded(center,0,length+2*margin,depth*.18+2*margin,.56)
            rings.append([surface(y,.69+x/depth)+Vector((0,0,height)) for y,x in rr])
        rows("pressed demist return and recessed throat",rings,[lacquer,oxide],[0,0,0,0,1],False,True)
    # These two pads face the eye. Use the measured textile colour/normal
    # separation and map the weave in the direction the panel was cut. The
    # central palm area is compressed; the sewn edge retains its original loft.
    textile_dir=Path(__file__).resolve().parents[3]/"Starship-Interior/assets/pbr"
    for pad in (o for o in scene.objects if "bias cut padded cover with off-centre" in o.name):
        side=1 if np.mean([v.co.y for v in pad.data.vertices])<0 else -1
        ori,axes=deck(side)
        uv=pad.data.uv_layers.new(name="Palm bolster warp")
        for v in pad.data.vertices:
            x,y,z=(np.array(v.co)-ori)@axes.T
            y+=26
            # The last centimetres around the welt have zero displacement.
            edge=np.clip((6.68-abs(y))/1.65,0,1)*np.clip((20.7-abs(x))/2.4,0,1)
            u=x-(4.8 if side>0 else 9.6)
            wave=.085*math.sin(x*.62+y*.39)*math.exp(-((abs(y)-4.5)/2)**2)
            crease=.17*math.exp(-((u+8-.86*y)/1.5)**2-(y/5.1)**2)
            v.co.z+=edge*(wave-crease)
        for loop in pad.data.loops:
            x,y,_=(np.array(pad.data.vertices[loop.vertex_index].co)-ori)@axes.T
            uv.data[loop.index].uv=((x*.982+y*.189)/15.,(-x*.189+y*.982)/15.)
        mat=finish("woven graphite palm bolster "+str(side),(.023,.034,.033),.012,.74)
        tree=mat.node_tree; n=tree.nodes; ln=tree.links.new; p=prim(mat)
        p.inputs["Sheen Weight"].default_value=.135
        coord=n.new("ShaderNodeUVMap");coord.uv_map=uv.name
        def fabric_map(file,data):
            node=n.new("ShaderNodeTexImage")
            im=bpy.data.images.load(str(textile_dir/file),check_existing=True)
            if data:im.colorspace_settings.name="Non-Color"
            if not im.packed_file: im.pack()
            node.image=im;ln(coord.outputs[0],node.inputs["Vector"])
            return node.outputs["Color"]
        raw=fabric_map("fabric_pattern_05_col_01_1k.jpg",False)
        wool=n.new("ShaderNodeValToRGB")
        wool.color_ramp.elements[0].position=.035
        wool.color_ramp.elements[0].color=(.010,.018,.018,1)
        wool.color_ramp.elements[1].position=.71
        wool.color_ramp.elements[1].color=(.061,.085,.078,1)
        ln(raw,wool.inputs[0]);ln(wool.outputs[0],p.inputs["Base Color"])
        normals=n.new("ShaderNodeNormalMap"); normals.uv_map=uv.name; normals.inputs["Strength"].default_value=.66
        ln(fabric_map("fabric_pattern_05_nor_gl_1k.jpg",True),normals.inputs["Color"])
        ln(normals.outputs[0],p.inputs["Normal"])
        remap=n.new("ShaderNodeMapRange");remap.inputs["To Min"].default_value=.48;remap.inputs["To Max"].default_value=.87
        ln(fabric_map("fabric_pattern_05_rough_1k.jpg",True),remap.inputs[0])
        palm=contact_mask(n,tree.links,n.new("ShaderNodeNewGeometry").outputs["Position"],
                          [(ori+np.array((4.8 if side>0 else 9.6,-25.8,118.8))@axes,(8,4.3,2.8))])
        mix=n.new("ShaderNodeMixRGB");ln(palm,mix.inputs[0]);ln(remap.outputs[0],mix.inputs[1])
        mix.inputs[2].default_value=(.43,.43,.43,1);ln(mix.outputs[0],p.inputs["Roughness"])
        pad.data.materials[0]=mat
    # A recessed liner runs along both sides of each crank slot. Only the
    # upper turned edge of the wall is polished by service access.
    ori,ax=deck(-1)
    def lpoint(x,y,z):return Vector(ori+np.array((x,y,z))@ax)
    guides=[]
    for x in (15.4,24.6):
        for sign in (-1,1):
            section=((1.99,114.75),(1.77,114.82),(1.73,116.46),(1.66,117.66),
                     (1.69,117.76),(1.83,117.85),(2.025,117.82),(2.025,114.75))
            bands=[(-1.58,-.29),(-1.12,0),(26.96,0),(27.44,-.29)]
            ob=rows("quadrant folded inner track",[[lpoint(x+sign*u,y,z+dz) for u,z in section] for y,dz in bands],
                    [oxide,steel],[0,0,0],True)
            for face in ob.data.polygons:
                if face.index<24 and face.index%8 in (4,5):face.material_index=1
            guides.append(ob)
    from detail_pivot import tree
    lever=bpy.data.objects["throttle"]
    matrix=lever.matrix_world.copy()
    fixed=[tree(o) for o in guides]
    for degrees in range(-12,13):
        lever.matrix_world=matrix@Matrix.Rotation(math.radians(degrees),4,"X")
        bpy.context.view_layer.update()
        for child in lever.children:
            moving=tree(child)
            if any(moving.overlap(rail) for rail in fixed):
                raise ValueError(("quadrant liner contacts crank",degrees,child.name))
    lever.matrix_world=matrix;bpy.context.view_layer.update()

"""K01 parked four-point pilot restraint. All coordinates are hull centimetres."""
import math
from pathlib import Path
import bpy
from mathutils import Vector


def build():
    sc=bpy.context.scene
    group=bpy.data.collections.new("K01 | four-point harness and docked release")
    sc.collection.children.link(group)
    mats=bpy.data.materials
    cloth=mats["K01 seat service | olive harness webbing"]
    thread=mats["K01 seat service | harness black selvedge"]
    steel=mats["Retainer | hard satin edge"]
    black=mats["Frame | anthracite anodised aluminium"]
    rubber=mats["Rebate | EPDM"]

    def baked(name,color,metal,rough):
        m=mats.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
        bs=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
        return m

    parker=baked("Harness | graphite phosphate on formed steel",(.115,.126,.122),.70,.39)
    alloy=baked("Harness | satin stamped contact edge",(.34,.35,.32),.85,.29)
    ochre=baked("Harness | amber release grip",(.39,.182,.036),.16,.48)
    bartack=baked("Harness | dense lap thread",(.118,.108,.064),0,.80)
    def surface(name,v,f,material,smooth=False):
        me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(material);me.update()
        ob=bpy.data.objects.new(name,me);group.objects.link(ob)
        for poly in me.polygons:poly.use_smooth=smooth
        return ob

    def shell(name,rows,m,roundness=0,smooth=False):
        n=len(rows[0]);faces=[tuple(reversed(range(n)))]
        for i in range(len(rows)-1):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n;faces.append((a,b,b+n,a+n))
        faces.append(tuple(range(n*(len(rows)-1),n*len(rows))))
        ob=surface(name,[p for row in rows for p in row],faces,m,smooth)
        if roundness:
            b=ob.modifiers.new("Stamped edge radius","BEVEL");b.width=roundness;b.segments=3
            b.harden_normals=True;ob.modifiers.new("Face normals","WEIGHTED_NORMAL")
        return ob

    def rounded(a,b,r):
        return [(u+r*math.cos(t),v+r*math.sin(t))
                for u,v,q in ((a-r,b-r,0),(-a+r,b-r,90),(-a+r,-b+r,180),(a-r,-b+r,270))
                for t in [math.radians(q+j*90/9) for j in range(10)]]

    def fitting(name,levels,xf,mats_):
        rows=[[(xf(x,y,z)) for x,y in rounded(a,b,r)] for a,b,r,z,_ in levels]
        n=len(rows[0]);faces=[]
        for i in range(len(rows)):
            k=(i+1)%len(rows)
            for j in range(n):
                jj=(j+1)%n;faces.append((i*n+j,i*n+jj,k*n+jj,k*n+j))
        ob=surface(name,[v for row in rows for v in row],faces,mats_[0])
        for m in mats_[1:]:ob.data.materials.append(m)
        for face in ob.data.polygons:
            row=face.index//n;face.material_index=levels[row][4]
            face.use_smooth=row not in (2,5)
        return ob

    def rod(name,start,end,r,m,steps=36):
        a,b=Vector(start),Vector(end);d=(b-a).normalized()
        u=d.cross(Vector((1,0,0)) if abs(d.x)<.85 else Vector((0,1,0))).normalized();v=d.cross(u)
        length=(b-a).length;bevel=min(r*.23,length*.24)
        return shell(name,[[a+d*z+rr*(u*math.cos(t*math.tau/steps)+v*math.sin(t*math.tau/steps))
                            for t in range(steps)] for z,rr in ((0,r*.90),(bevel,r),(length-bevel,r),(length,r*.90))],m,smooth=True)

    def curves(name,paths,r,m):
        data=bpy.data.curves.new(name,"CURVE");data.dimensions="3D";data.bevel_depth=r;data.bevel_resolution=2
        for seq in paths:
            s=data.splines.new("POLY");s.points.add(len(seq)-1)
            for pt,co in zip(s.points,seq):pt.co=(*co,1)
        ob=bpy.data.objects.new(name,data);group.objects.link(ob);data.materials.append(m)
        return ob

    def eased(points,n=5):
        p=[Vector(v) for v in points];out=[]
        for j,(b,c) in enumerate(zip(p,p[1:])):
            a=p[max(0,j-1)];d=p[min(j+2,len(p)-1)]
            for i in range(n):
                t=i/n
                out.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
        return out+[p[-1]]

    def web(name,points,across,side,half,end_profile=None,drape=False):
        p=eased(points);secs=[];coord=[];sides=[[],[]];length=0
        cross=[(-1,.025),(-.965,.09),(-.66,.107),(0,.11),(.66,.107),(.965,.09),(1,.025),
               (1,-.025),(.94,-.09),(0,-.10),(-.94,-.09),(-1,-.025)]
        for i,mid in enumerate(p):
            if i:length+=(mid-p[i-1]).length
            d=(p[min(i+1,len(p)-1)]-p[max(0,i-1)]).normalized()
            w=(across-d*across.dot(d)).normalized();normal=w.cross(d).normalized()*side
            crown=.035
            def point(u,z):
                base=mid+w*(half*u)
                if drape and ((i<=8) or (i>=31 and abs(base.y)<32.20 and i<=72)):
                    # The belt edges straddle two different heights on a shaped thigh roll.
                    # Sample the full belt width; a centre line alone penetrates the new foam.
                    seat_height=pan_z(base.x,base.y,required=False)
                    if seat_height is not None:
                        base.z=max(base.z,seat_height+.14)
                return base+normal*(z+crown*(1-u*u))
            secs.append([point(u,z) for u,z in cross])
            coord.extend([(u*half,length) for u,_ in cross])
            for l,s in zip(sides,(-1,1)):l.append(point(.927*s,.098))
        if end_profile is not None:secs[-1]=end_profile
        ob=shell(name,secs,cloth,smooth=True)
        uv=ob.data.uv_layers.new(name="Loom | centimetres")
        for loop in ob.data.loops:uv.data[loop.index].uv=coord[loop.vertex_index]
        curves(name+" | woven selvedges",sides,.032,thread)
        return ob

    base=bpy.data.objects["Seat base | formed cushion pan"]
    cushion=bpy.data.objects.get("Upholstery | waterfall seat and formed thigh rolls") or bpy.data.objects["Seat pan | shaped thigh bolster"]
    def pan_z(x,y,required=True):
        m=cushion.matrix_world;inv=m.inverted()
        hit,p,_,_=cushion.ray_cast(inv@Vector((x,y,84)),(inv.to_3x3()@Vector((0,0,-1))).normalized())
        if not hit:
            if required:raise ValueError(("Missing seat bearing surface",x,y))
            return None
        return (m@p).z

    # Original shoulder shoulder-to-lap paths, upper guides, and sewn tails remain.
    for ob in tuple(sc.objects):
        if ob.name.startswith(("Restraint | shoulder length adjuster","Restraint | adjuster crossbar",
                               "Restraint | amber grasp insert","Restraint | rotary release plate")):
            ob.hide_render=True;ob.hide_set(True)

    def pick_x(objname,y,z,origin,direction):
        obj=bpy.data.objects[objname];mx=obj.matrix_world;iv=mx.inverted()
        ok,p,_,_=obj.ray_cast(iv@Vector((origin,y,z)),iv.to_3x3()@Vector((direction,0,0)))
        if not ok:raise ValueError(("Missing harness shoulder substrate",objname,y,z))
        return (mx@p).x
    for side in (-1,1):
        tag="port" if side<0 else "starboard"
        old=bpy.data.objects["Restraint | supple woven shoulder web"+("" if side<0 else ".001")]
        # Rejoin the original cloth at its exact section below the shoulder guide.
        # The old first eighteen sections ended inside the solid headrest crossmember.
        import bmesh
        stride,cut=12,18
        section=[old.matrix_world@old.data.vertices[cut*stride+j].co for j in range(stride)]
        bm=bmesh.new();bm.from_mesh(old.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=bm.verts[:cut*stride],context="VERTS");bm.to_mesh(old.data);bm.free()
        for e in tuple(sc.objects):
            if not e.name.startswith("Restraint | bound selvedge cord"):continue
            orig=e.data.splines[0];coords=[k.co.copy() for k in orig.points]
            if coords[0].y*side<0:continue
            retained=coords[cut:];e.data.splines.remove(orig)
            line=e.data.splines.new("POLY");line.points.add(len(retained)-1)
            for vert,co in zip(line.points,retained):vert.co=co
        # A real rear anchor on the structural side rail, alongside the removable rear panel.
        az=143.85;ay=18.65
        foot_y=(27.0,28.7);foot_z=143.00
        fx=[pick_x("part_00069",side*v,foot_z,670,1) for v in foot_y]
        outline=[(16.1,142.87),(16.2,144.43),(18.2,145.56),(21.7,145.81),(25.5,145.37),
                 (28.89,143.73),(29.37,143.62),(29.24,142.47),(28.35,142.26),(25.1,142.39),
                 (21.2,143.9),(18.36,144.03),(17.36,142.77)]
        def anchor_x(y):
            if y<=21.9:return 680.32
            t=min(1,max(0,(y-21.9)/(foot_y[0]-21.9)))
            base_x=fx[0]+(y-foot_y[0])*(fx[1]-fx[0])/(foot_y[1]-foot_y[0])
            return 680.32*(1-t)+base_x*t
        shell("Harness | "+tag+" folded rear rail anchor",[
            [(anchor_x(y)+t,side*y,z) for y,z in outline] for t in (-.64,.13)],parker,.13)
        for y,x in zip(foot_y,fx):
            rod("Harness | rear anchor screw washer",(x-.71,side*y,foot_z),(x-.52,side*y,foot_z),.67,alloy)
            rod("Harness | rear anchor hex",(x-.96,side*y,foot_z),(x-.68,side*y,foot_z),.49,black,6)
        for s in (-1,1):
            sy=side*(ay+s*2.72)
            shape=[(679.35,143.23),(680.20,143.12),(680.47,143.55),(680.52,145.25),
                   (679.96,145.34),(679.36,144.57),(679.18,144.09)]
            shell("Harness | rear pivot cheek",[[(x,sy+dy,z) for x,z in shape] for dy in (-.22,.22)],parker,.11)
        rod("Harness | "+tag+" rear anchor spindle",(679.85,side*(ay-3.07),az),(679.85,side*(ay+3.07),az),.286,alloy)
        trail=[(680.50,18.65,148.30),(680.40,18.65,146.21),(680.25,18.65,143.85),
               (680.15,18.65,143.55),(679.88,18.65,143.43),(679.62,18.65,143.50),
               (679.45,18.65,143.79),(679.48,18.65,144.07),(679.52,18.65,146.36),
               (680.10,18.65,149.14),(681.92,18.62,150.95),(684.73,18.62,152.61),
               (688.13,18.57,154.47),(691.25,18.52,155.75),(694.65,18.50,156.45),
               (698.30,18.55,156.49),(700.9,18.60,156.46),(702.85,18.65,156.07),
               (704.75,18.70,155.50),(706.11,18.75,154.43),(707.18,18.81,152.38),
               (707.94,18.87,149.72),(708.87,18.94,147.72),(710.96,19.0,146.34),
               (712.35,18.82,145.23),(713.42,18.55,143.83),(714.15,18.30,142.0)]
        web("Harness | "+tag+" over-shoulder web to rail",[(x,side*y,z) for x,y,z in trail],
            Vector((0,1,0)),1,2.30,section)
        # The guide is held on a bridge screwed to the existing rigid upper crossmember.
        for s in (-1,1):
            gy=side*18.7+s*3.18;gx=pick_x("part_00064",gy,149.35,725,-1)
            ear=[(gx-.09,148.58),(gx-.09,150.08),(gx+.46,150.0),(gx+1.28,148.4),
                 (710.16,147.03),(712.53,145.85),(713.78,144.17),(713.79,143.38),
                 (713.39,143.23),(712.04,145.19),(709.91,146.41),(gx+.61,147.92)]
            shell("Harness | folded upper guide bridge lug",
                  [[(x,gy+dy,z) for x,z in ear] for dy in (-.32,.32)],parker,.11)
            rod("Harness | front guide mounting stud",(gx+.09,gy,149.35),(gx+.64,gy,149.35),.48,steel)
        rear_seam=[]
        for z in (146.6,147.16):
            for i in range(15):
                y=side*18.65-1.70+.224*i
                rear_seam.append([(680.52,y,z-.085),(680.52,y+.13,z+.085)])
        curves("Harness | rear folded tail lockstitch",rear_seam,.048,bartack)
        # Die-formed shoulder slider: narrow opening at the top and a rolled friction bar.
        def sh(y,z,x):return (715.84+x,side*14.6+y+side*.15*z,122.4+z)
        frame=[(3.39,2.52,.86,-.34,0),(3.45,2.58,.90,-.25,0),(3.45,2.58,.90,.11,1),
               (3.31,2.45,.76,.24,0),(2.67,1.85,.50,.24,1),(2.51,1.70,.43,.09,0),
               (2.51,1.70,.43,-.25,0),(2.62,1.8,.50,-.34,0)]
        fitting("Harness | "+tag+" formed shoulder slide",frame,sh,[parker,alloy])
        sy=side*14.6
        rod("Harness | shouldered friction roller",(716.94,sy-2.84,122.24),(716.94,sy+2.84,122.24),.288,alloy)
        for a in (-1,1):
            # The raised staked ear takes the spindle back to the stamped side wall.
            y=sy+a*2.96
            cheek=[(715.73,121.62),(716.54,121.60),(717.25,121.88),(717.41,122.25),
                   (717.25,122.64),(716.82,122.84),(715.8,122.95)]
            shell("Harness | coined roller ear",[[(x,y+a*t,z) for x,z in cheek] for t in (-.23,.23)],parker,.09)
            rod("Harness | peened pin head",(716.94,y,122.24),(716.94,y+.29*a,122.24),.31,steel)
        # Turn the free end over the friction roller and into the tensioned shoulder web.
        # The first row joins the old sewn return, while the last lies against the old load web.
        y=side*14.6
        wraps=[(716.41,y-side*.12,121.55),(716.76,y-side*.08,121.77),(716.96,y,121.85),
               (717.20,y,121.92),(717.32,y,122.09),(717.34,y,122.26),(717.25,y,122.46),
               (717.09,y,122.59),(716.91,y,122.63),(716.72,y,122.55),(716.57,y,122.38),
               (716.48,y,122.16)]
        web("Harness | "+tag+" captured shoulder return",wraps,Vector((0,1,0)),1,1.99)
        # Waist tang fits the existing slot between upper and lower release castings.
        tang=[(732.38,2.55),(733.79,2.55),(734.14,3.18),(734.14,4.72),
              (735.44,5.76),(735.48,6.48),(730.48,6.48),(730.48,5.76),(732.25,4.74)]
        shell("Harness | "+tag+" lap locking tongue",[[(x,side*y,z) for x,y in tang] for z in (69.28,69.59)],alloy,.083)
        def lap(x,y,z):return (733.0+x,side*(7.39+y),69.47+z)
        levels=[(2.84,1.29,.61,-.19,0),(2.91,1.36,.65,-.115,1),(2.91,1.36,.65,.12,1),
                (2.82,1.27,.57,.195,0),(2.26,.92,.31,.195,1),(2.23,.86,.26,.12,0),
                (2.23,.86,.26,-.11,0),(2.28,.9,.31,-.19,0)]
        fitting("Harness | "+tag+" forged lap eye",levels,lap,[parker,alloy])
        # The fixed skirt of the adjusting tag is a genuinely punched eye. Bend one
        # continuous ribbon around it, over the shaped cushion and down the outer clevis.
        knots=[(732.47,14.4,pan_z(732.47,side*14.4)+.12),
               (732.88,10.95,pan_z(732.88,side*10.95)+.13),(733,8.63,69.10),
               (733,8.29,69.17),(733,8.14,69.46),(733,8.26,69.70),(733,8.52,69.83)]
        for x,y in ((732.9,10.8),(732.43,14.3),(731.5,17),(729.3,21),(726.5,25),
                    (723.56,28.6),(721.8,31.0),(720.8,32.2)):
            delta=.42 if y<14.8 else .16
            knots.append((x,y,pan_z(x,side*y)+delta))
        knots.extend([(720.35,33.1,70.02),(720.10,33.75,69.1),(720,34.03,67.75),
                      (720,34.48,65.75),(720,34.92,63.40),(720,34.96,63.04),
                      (720,35.15,62.82),(720,35.39,62.77),(720,35.63,62.92),(720,35.71,63.19),
                      (720,35.65,63.50),(720,35.17,65.86),(720.06,34.75,68.0)])
        web("Harness | "+tag+" continuous lap web",[(x,side*y,z) for x,y,z in knots],
            Vector((1,0,0)),side,2.14,drape=True)
        # Mount the eye on the moving underpan. The bushing seats against its measured skin.
        inv=base.matrix_world.inverted()
        ok,pt,_,_=base.ray_cast(inv@Vector((720,side*43,57.5)),(inv.to_3x3()@Vector((0,-side,0))).normalized())
        if not ok:raise ValueError("Missing moving lap anchor face")
        wall=abs((base.matrix_world@pt).y)
        outline=[(-2.12,56.40),(-1.92,55.8),(1.04,55.46),(2.17,56.29),
                 (2.86,59.8),(3.09,61.63),(-3.09,61.63),(-2.75,59.7)]
        def yy(z):return wall+(z-57.5)*.255
        shell("Harness | "+tag+" bent seat anchor plate",
              [[(720+x,side*(yy(z)+t),z) for x,z in outline] for t in (-.08,.42)],parker,.13)
        for a in (-1,1):
            xx=720+a*2.75
            prof=[(34.5,60.75),(35.06,60.80),(35.92,62.74),(35.99,63.4),(35.74,63.77),
                  (35.30,63.92),(34.93,63.79),(34.70,63.45)]
            shell("Harness | anchor rolled cheek",[[(xx+a*t,side*ya,z) for ya,z in prof] for t in (-.27,.27)],parker,.09)
        rod("Harness | outer waist pin",(716.92,side*35.31,63.2),(723.08,side*35.31,63.2),.287,alloy)
        rod("Harness | lap anchor flanged washer",(720,side*(wall+.30),57.5),(720,side*(wall+.58),57.5),1.30,alloy)
        rod("Harness | lap anchor shouldered bolt",(720,side*(wall+.56),57.5),(720,side*(wall+1.02),57.5),.91,black,6)
        # Dense bartacks mate the returned end and load web with real needle spacing.
        stitch=[]
        for x,y in ((732.76,11.45),(732.50,13.45)):
            z=pan_z(x,side*y)+.58
            for i in range(15):
                u=-1.68+i*.225
                stitch.append([(x+u,side*(y-.15),z),(x+u+.12,side*(y+.14),z+.015)])
        curves("Harness | "+tag+" stitched lap fold",stitch,.043,bartack)
    # Keep the receptacle casting and original shoulder insertion surfaces. The release
    # rotor now has a keyed boss, sunk witness dots and a low two-ended glove grip.
    rod("Harness | release spindle shoulder",(733.64,0,70.70),(733.64,0,71.08),2.07,parker,72)
    grip=[(-2.63,-.40),(-2.25,-.76),(-1.24,-.84),(-.66,-1.10),(.50,-.98),(1.33,-.58),
          (2.36,-.57),(2.70,-.30),(2.67,.36),(2.35,.69),(1.17,.72),(.56,.97),
          (-.56,1.04),(-1.27,.68),(-2.24,.67),(-2.63,.40)]
    gc=Vector((733.64,0,0));ang=math.radians(12)
    def lever(x,y,z):return gc+Vector((x*math.cos(ang)-y*math.sin(ang),x*math.sin(ang)+y*math.cos(ang),z))
    shell("Harness | rotary release wings",[[lever(x*f,y*f,z) for x,y in grip]
          for f,z in ((.81,70.96),(.98,71.11),(1,71.29),(.93,71.56))],parker,.09)
    for s in (-1,1):
        shape=[(.95,-.37),(2.16,-.31),(2.38,-.15),(2.30,.24),(1.22,.35),(.93,.24)]
        shell("Harness | textured thumb grip inset",[[lever(s*x,s*y,z) for x,y in shape]
              for z in (71.49,71.65)],ochre,.065)
    rod("Harness | captive centre screw",lever(0,0,71.50),lever(0,0,71.65),.37,black,32)
    curves("Harness | centre screw slot",[[lever(-.20,0,71.65),lever(.20,0,71.65)]],.038,steel)
    return group


if __name__=="__main__":
    build()
    here=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/seat-workshop/restraints"
    here.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(here/"restraints.blend"),compress=True)

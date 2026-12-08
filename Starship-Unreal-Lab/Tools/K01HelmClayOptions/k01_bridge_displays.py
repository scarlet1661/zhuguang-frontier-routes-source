"""K-01 centre flight instrument and berth monitor. Units are hull centimetres."""
from pathlib import Path
import math


OUT = (Path(__file__).resolve().parents[2] / "Automation/Evidence/K01HelmClayOptions"
       / "bridge-helm/display-faces")

# glass centre, width, height, case width/height, yaw toward +Y, backward rake,
# depth to blind fixing face, four fixing centres
SCREENS = {
    "flight": ((865,22,111),110,54,115.4,59.4,0,12,8.0,50.8,22.8),
    "berth": ((860,-60,104),40,45,44.2,49.4,15,19,7.3,17.2,19.2),
}


def draw_faces(*,flight_only=False):
    """Author the LCD artwork using the project Python/Pillow interpreter."""
    from PIL import Image, ImageDraw, ImageFont
    OUT.mkdir(parents=True,exist_ok=True)
    fonts={}
    chrome="#141e21";bg="#0b1316";dark="#17282d";rule="#3c4e53"
    white="#e1e9db";muted="#9eafb0";cool="#89bdc2";aqua="#b4dbcf";amber="#e1b675"
    def text(x,y,value,size,fill=white,anchor="lm",mono=False):
        path="C:/Windows/Fonts/consola.ttf" if mono else "C:/Windows/Fonts/msyh.ttc"
        key=(path,size)
        if key not in fonts:fonts[key]=ImageFont.truetype(path,size)
        d.text((x,y),str(value),font=fonts[key],fill=fill,anchor=anchor,stroke_width=0)
    def line(points,col=rule,width=3):
        d.line(points,fill=col,width=width,joint="curve")
    def dot(x,y,r,fill):
        d.ellipse((x-r,y-r,x+r,y+r),fill=fill)
    def surface(img,gradient,polygon):
        mask=Image.new("L",img.size)
        ImageDraw.Draw(mask).polygon(polygon,fill=255)
        img.paste(gradient,(0,0),mask)

    # The drawer is offset to port. Register the flight director to the
    # ship centreline rather than the physical centre of the glass.
    flight_x=1232  # 1760 * (0.5 + 22 cm offset / 110 cm active width)
    im=Image.new("RGB",(1760,864),bg);d=ImageDraw.Draw(im)
    d.rectangle((0,0,1760,104),fill=chrome)
    text(52,51,"主飞行",53);text(322,56,"启明港",34,muted)
    dot(1423,54,8,aqua);text(1450,56,"岸电",33,aqua);text(1705,55,"K-01",38,white,"rm",True)
    line((48,103,1712,103))
    grad=Image.new("RGB",im.size);gd=ImageDraw.Draw(grad)
    for y in range(215,703):
        if y<471:
            k=(y-226)/245;rgb=(int(25+18*k),int(49+30*k),int(59+29*k))
        else:
            k=1-(y-471)/232;rgb=(int(34+27*k),int(32+23*k),int(29+16*k))
        gd.line((0,y,1760,y),fill=rgb)
    poly=[(flight_x+x,y) for x,y in [(-438,247),(-406,215),(401,215),(439,247),(439,655),(401,698),(-406,698),(-438,655)]]
    surface(im,grad,poly)
    # Both scales belong to the flight director rather than being framing decoration.
    for step in range(-7,8):
        x=flight_x+step*51
        line((x,208,x,192 if step%3 else 181),cool,3)
        if step%3==0 and step:
            text(x,157,f"{90+step*5:03d}",29,muted,"mm",True)
    d.polygon([(flight_x-59,129),(flight_x+59,129),(flight_x+59,172),(flight_x,186),(flight_x-59,172)],fill="#1c3336",outline=cool,width=2)
    text(flight_x,151,"090",41,aqua,"mm",True)
    line((flight_x-438,471,flight_x+439,471),"#a8c3b5",4)
    for k in range(-3,4):
        if k==0:continue
        y=471+k*52;w=82 if abs(k)%2==0 else 47
        line((flight_x-w,y,flight_x-14,y),muted,3);line((flight_x+14,y,flight_x+w,y),muted,3)
        if abs(k)%2==0:
            text(flight_x-w-14,y,abs(k*5),24,muted,"rm",True);text(flight_x+w+14,y,abs(k*5),24,muted,"lm",True)
    for direction in (-1,1):
        for deg in (10,20,30):
            theta=math.radians(deg*direction)
            cx,cy=flight_x,492
            line((cx+math.sin(theta)*201,cy-math.cos(theta)*201,
                  cx+math.sin(theta)*214,cy-math.cos(theta)*214),cool,3)
    d.polygon([(flight_x,267),(flight_x-8,282),(flight_x+8,282)],fill=amber)
    for top,bottom in ((286,304),(449,460),(482,496)):
        line((flight_x,top,flight_x,bottom),amber,3)
    for side in (-1,1):
        line([(flight_x+side*x,y) for x,y in ((174,474),(78,474),(60,490),(36,490))],amber,7)
    d.ellipse((flight_x-5,466,flight_x+5,476),outline=amber,width=3)
    for x,label,secondary,value in ((54,"相对速度","推力","0 %"),(418,"垂直速度","起落架","锁定")):
        text(x,243,label,36,cool);text(x+249,366,"0.0",90,white,"rm",True)
        text(x+251,436,"m/s",37,muted,"rm",True)
        rail=x+293;line((rail,294,rail,499),rule,3)
        for i in range(-4,5):
            y=394+i*23;line((rail-(18 if i%2==0 else 9),y,rail,y),muted,3)
        d.polygon([(rail,394),(rail-12,387),(rail-12,401)],fill=amber)
        line((x,529,x+293,529));text(x,585,secondary,31,muted);text(x+293,585,value,40,aqua,"rm")
    line((48,747,1712,747));text(58,802,"泊位",34,muted);text(172,799,"01",48,white,"lm",True)
    text(436,803,"航向",31,muted);text(536,801,"090°",40,aqua,"lm",True)
    text(1310,801,"下一站",31,muted);text(1705,800,"石脊矿港",40,white,"rm")
    im.save(OUT/"flight.png",optimize=True)
    if flight_only:return

    # Berth and cargo share this portrait instrument. The ship outline uses
    # K-01's twin shoulders and forward glazing, with its port entry aft of the nose.
    im=Image.new("RGB",(880,990),bg);d=ImageDraw.Draw(im)
    d.rectangle((0,0,880,100),fill=chrome);text(40,47,"泊位监视",47)
    text(843,48,"01",56,aqua,"rm",True)
    line((40,100,840,100));text(42,154,"启明港",35,cool);text(836,151,"已停靠",36,aqua,"rm")
    left,top,right,bot=70,218,805,690
    # Instrument drawing in berth coordinates. Stations and frames provide a
    # real datum for the hull and the four indicated load points.
    for x in range(122,805,65):
        line((x,top,x,bot),"#19262a",2)
    for y in range(251,687,60):
        line((left,y,right,y),"#19262a",2)
    for x,s in ((110,1),(767,-1)):
        line([(x+s*38,244),(x,244),(x,639),(x+s*38,639)],muted,4)
        for y in (319,440,564):line((x,y,x+s*17,y),muted,4)
    nose=[(437,249),(481,272),(500,308),(515,377),(536,519),(536,596),
          (504,624),(370,624),(338,596),(338,519),(360,377),(374,309),(396,272)]
    d.polygon(nose,fill="#23363c",outline=cool,width=4)
    d.polygon([(406,288),(469,288),(482,325),(394,325)],fill="#46646b")
    for sx in (-1,1):
        def lx(x):return 437+sx*x
        d.polygon([(lx(58),380),(lx(90),413),(lx(113),519),(lx(109),589),
                   (lx(80),605),(lx(67),545)],fill="#304850",outline=cool,width=3)
        for y in (404,552):
            d.ellipse((lx(78)-9,y-9,lx(78)+9,y+9),fill=aqua)
        for y in (509,523,537):line((lx(26),y,lx(55),y),muted,3)
    for y in (210,234,642,665):line((437,y,437,y+10),cool,3)
    text(465,216,"艏",25,muted)
    line((40,735,840,735));text(43,794,"货舱",33,cool)
    text(43,876,"08",78,white,"lm",True);text(172,884,"/ 24 U",45,muted,"lm",True)
    for i in range(12):
        x=415+i*32;d.rectangle((x,846,x+22,897),fill=amber if i<4 else "#25363a")
    im.save(OUT/"berth.png",optimize=True)


def hide_old_centre():
    import bpy
    names={"mfd-0-attitude","Optics | recessed active matrix | attitude","Optics | LCD exitance attitude"}
    removed=[]
    for o in bpy.context.scene.objects:
        if o.name in names or o.name.startswith("mfd-0-attitude |"):
            o.hide_render=True;o.hide_set(True);removed.append(o.name)
    return removed


def build():
    import bpy
    from mathutils import Vector
    from field_optics import coated,local_emitter

    scene=bpy.context.scene
    group=bpy.data.collections.new("K01 bridge | flight and berth instruments")
    scene.collection.children.link(group)
    older=hide_old_centre()
    def mat(name,c,rough,metal=0):
        m=bpy.data.materials.new("K01 instrument | "+name);m.use_nodes=True;m.diffuse_color=(*c,1)
        p=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value=(*c,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
        return m
    body=mat("satin cast case",(.063,.074,.074),.43,.61)
    rim=mat("machined folded bezel",(.108,.124,.124),.36,.70)
    lining=mat("fine grained recessed lining",(.024,.030,.030),.64,.10)
    elastomer=mat("compressed EPDM edge",(.012,.016,.016),.69)
    dark=mat("shadow below glass",(.006,.010,.011),.39)
    steel=mat("satin pin",(.24,.26,.257),.30,.78)
    reports={}
    for role,(ctr,w,h,outerw,outerh,yaw,rake,depth,mu,mv) in SCREENS.items():
        a=math.radians(yaw);b=math.radians(rake);c=Vector(ctr)
        R=Vector((-math.sin(a),-math.cos(a),0))
        U=Vector((math.cos(a)*math.sin(b),-math.sin(a)*math.sin(b),math.cos(b)))
        N=R.cross(U).normalized()
        tag="K01 "+role+" | "
        def point(x,y,n):return c+R*x+U*y+N*n
        def mesh(n,verts,faces,mats,smooth=False):
            m=bpy.data.meshes.new(tag+n);m.from_pydata(verts,[],faces)
            for material in mats:m.materials.append(material)
            m.update()
            obj=bpy.data.objects.new(tag+n,m);group.objects.link(obj)
            for f in m.polygons:f.use_smooth=smooth
            return obj
        def corner(W,H,rad,z,steps=9):
            points=[]
            for x,y,ang in ((W/2-rad,H/2-rad,0),(-W/2+rad,H/2-rad,90),
                            (-W/2+rad,-H/2+rad,180),(W/2-rad,-H/2+rad,270)):
                for i in range(steps):
                    t=math.radians(ang+90*i/(steps-1))
                    points.append((x+rad*math.cos(t),y+rad*math.sin(t),z))
            return points
        def loft(name,profiles,matlist,which,back=False,close=False):
            loops=len(profiles);count=len(profiles[0]);faces=[];mi=[]
            for j in range(loops-1+int(close)):
                lower=j*count;upper=((j+1)%loops)*count
                for i in range(count):
                    k=(i+1)%count;faces.append((lower+i,lower+k,upper+k,upper+i));mi.append(which[min(j,len(which)-1)])
            if back:faces.append(tuple(range(count-1,-1,-1)));mi.append(0)
            o=mesh(name,[point(*p) for loop in profiles for p in loop],faces,matlist)
            for f,i in zip(o.data.polygons,mi):f.material_index=i
            return o
        def face(name,W,H,z,material):
            pos=[(-W/2,-H/2,z),(W/2,-H/2,z),(W/2,H/2,z),(-W/2,H/2,z)]
            o=mesh(name,[point(*p) for p in pos],[(0,1,2,3)],[material])
            uv=o.data.uv_layers.new(name="Instrument pixel aperture")
            for i,loop in enumerate(o.data.loops):uv.data[i].uv=((0,0),(1,0),(1,1),(0,1))[loop.vertex_index]
            return o

        # The pocket is a casting with a pan, a removable frame and an actual
        # step below the protective pane. Both cassettes have blind rear feet.
        rr=2.80 if role=="flight" else 2.15
        loft("rear case and side wall",[corner(outerw-1.35,outerh-1.35,rr-.51,-depth+.70),
             corner(outerw-.18,outerh-.18,rr-.09,-depth+1.32),corner(outerw,outerh,rr,-4.8),
             corner(outerw,outerh,rr,-1.07),corner(outerw-.32,outerh-.32,rr-.12,-.84)],
             [body],[0]*4,back=True)
        loft("compressed case split",[corner(outerw-.16,outerh-.16,rr-.04,-1.04),
              corner(outerw-.16,outerh-.16,rr-.04,-.64)],[elastomer],[0])
        loft("bevel, seal seat and inner return",[
             corner(outerw-.24,outerh-.24,rr-.10,-.79),corner(outerw,outerh,rr,-.48),
             corner(outerw-.12,outerh-.12,rr-.05,-.10),corner(outerw-.84,outerh-.84,rr-.37,.22),
             corner(w+1.42,h+1.42,1.14,.27),corner(w+.94,h+.94,.95,-.13),
             corner(w+.38,h+.38,.77,-.16),corner(w+.17,h+.17,.67,-.01),
             corner(w-.21,h-.21,.56,-.08),corner(w-.36,h-.36,.50,-.315)],
             [body,rim,lining,elastomer,dark],[0,1,1,2,1,2,3,3,4])
        # Back is the registration surface. Each counterbored seat is open,
        # has visible material thickness, and stops in a closed shallow well.
        feet=[]
        for x in (-mu,mu):
            for y in (-mv,mv):
                def foot(W,H,r,z):
                    return [(x+u,y+v,n) for u,v,n in corner(W,H,r,z)]
                def hole(r,z):
                    t=[math.atan2(v,u) for u,v,n in corner(5.,4.,.58,z)]
                    return [(x+r*math.cos(k),y+r*math.sin(k),z) for k in t]
                loft("rear cartridge fixing foot",[
                    foot(5.08,4.08,.61,-depth+.72),foot(5.0,4.0,.58,-depth+.07),
                    foot(4.92,3.92,.55,-depth),hole(.69,-depth),hole(.57,-depth+.12),hole(.57,-depth+.61),
                    hole(.04,-depth+.61)],[body,rim,dark],[0,0,0,1,2,2])
                feet.append([round(v,4) for v in point(x,y,-depth)])
        for side in (-1,1):
            for up in (-1,1):
                x=side*(outerw/2-1.51);y=up*(outerh/2-1.42)
                def disk(rad,n,offset=0):
                    return [(x+rad*math.cos(k*math.tau/24+offset),y+rad*math.sin(k*math.tau/24+offset),n) for k in range(24)]
                loft("captive bezel screw",[
                    disk(.42,.16),disk(.41,.25),disk(.32,.31),disk(.18,.32),
                    [(x+(.155 if k%4==0 else .108)*math.cos(k*math.tau/24),
                      y+(.155 if k%4==0 else .108)*math.sin(k*math.tau/24),.31) for k in range(24)],
                    disk(.078,.245),disk(.006,.244)],[rim,steel,dark],[0,1,1,1,2,2])
        # The powered matrix sits behind a separate, angle-dependent coated
        # front. Off-state still shows the cover and the return beneath it.
        m=mat(role+" active matrix",(.0016,.0020,.0023),.68)
        m.node_tree.nodes.active=None
        p=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED");p.inputs["Specular IOR Level"].default_value=.08
        tx=m.node_tree.nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(OUT/(role+".png")),check_existing=True)
        tx.image.pack();m.node_tree.links.new(tx.outputs["Color"],p.inputs["Emission Color"])
        em=p.inputs["Emission Strength"];fd=em.driver_add("default_value").driver
        variable=fd.variables.new();variable.name="power";variable.targets[0].id_type="SCENE";variable.targets[0].id=scene;variable.targets[0].data_path='["ground_power"]'
        fd.expression=("1.16" if role=="flight" else "1.08")+"*power"
        face("LCD on recessed bonded layer",w,h,-.295,m)
        glass=face("anti-reflective protective window",w+.12,h+.12,-.012,
                   coated(tag+"AR coated glass",(.988,.994,.996),.0075,.093))
        local_emitter(glass,"K01 "+role+" aperture",c-.26*N,R,U,N,w-.4,h-.4,
                      13800 if role=="flight" else 4200,(.62,.81,.87) if role=="flight" else (.69,.81,.76),61)
        emitter=bpy.data.objects["Optics | K01 "+role+" aperture"]
        emitter.light_linking.receiver_collection=bpy.data.objects["Optics | LCD exitance attitude"].light_linking.receiver_collection
        reports[role]={"glassCM":list(c),"activeAreaCm2":w*h,"backFixingsCM":feet}
    group["oldCentreOptics"]=str(older)
    group["reportedMounts"]=str(reports)
    return group


if __name__=="__main__":
    draw_faces()

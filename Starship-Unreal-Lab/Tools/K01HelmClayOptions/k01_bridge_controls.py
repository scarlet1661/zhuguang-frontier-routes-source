"""K-01 cargo helm. Folded cantilever, sealed thumb selector and guarded accept key.

Coordinates use ship centimetres. The underside has two actual flat mounting
feet shared with the cross-carrier, independent of the removable top cover.
"""
import math
from mathutils import Vector
import bpy


def build():
    grp = bpy.data.collections.new("K01 original | berth selector and structural tongue")
    bpy.context.scene.collection.children.link(grp)
    def material(name, color, roughness, metal=0, grain=False):
        m=bpy.data.materials.new("K01 selector | "+name)
        m.diffuse_color=(*color,1);m.use_nodes=True
        tree=m.node_tree; p=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=roughness
        if grain:
            geo=tree.nodes.new("ShaderNodeNewGeometry")
            noise=tree.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=28
            tree.links.new(geo.outputs["Position"],noise.inputs["Vector"])
            bump=tree.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.16
            bump.inputs["Distance"].default_value=.008
            tree.links.new(noise.outputs["Fac"],bump.inputs["Height"]);tree.links.new(bump.outputs["Normal"],p.inputs["Normal"])
        return m
    coat=material("satin petrol grey powdercoat",(.076,.105,.106),.42,.55,True)
    inset=material("phosphate conversion finish",(.035,.043,.043),.41,.72)
    steel=material("polished shaft ends",(.31,.32,.29),.27,.86)
    rubber=material("thumb grip nitrile",(.024,.029,.028),.57,0,True)
    gasket=material("recess seal",(.012,.016,.016),.76)
    cap=material("integral palm rest",(.063,.073,.069),.49,0,True)
    mark=material("warm engraved fill",(.68,.70,.56),.51)
    amber=material("detent index",(.77,.41,.10),.53)
    def mesh(name,vs,fs,m,bev=0):
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();me.materials.append(m)
        ob=bpy.data.objects.new("K01 selector | "+name,me);grp.objects.link(ob)
        if bev:
            b=ob.modifiers.new("manufactured corner radius","BEVEL");b.width=bev;b.segments=4
            b.limit_method='ANGLE'
            n=ob.modifiers.new("face-weighted highlights","WEIGHTED_NORMAL");n.keep_sharp=True
        return ob
    def loft(name,sections,mat,bev=0,ends=True):
        count=len(sections[0]);faces=[]
        for j in range(len(sections)-1):
            for k in range(count):
                i=j*count+k;l=j*count+(k+1)%count
                faces.append((i,l,l+count,i+count))
        if ends:
            faces.extend([tuple(reversed(range(count))),tuple(range((len(sections)-1)*count,len(sections)*count))])
        return mesh(name,[p for section in sections for p in section],faces,mat,bev)
    def rect(cx,cy,w,h,r,z):
        points=[]
        for x,y,ang in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),
                          (-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            for i in range(7):
                t=math.radians(ang+90*i/6)
                points.append((cx+x+r*math.cos(t),cy+y+r*math.sin(t),z))
        return points
    # The raised control face banks inward slightly. Its two ribs converge to
    # a reinforced fastening land on the hull-side transverse carrier.
    def spine(x):
        ts=[(759.,-39.8,101.8,5.4,2.2),(763.,-40.2,102.35,7.55,3.6),(772.,-41.5,103.4,8.1,5.0),
            (786.,-43.4,105.05,8.35,6.0),(793.,-44.9,104.6,8.15,6.1),(802.,-48.6,102.0,7.6,6.2),
            (818.,-56.,92.0,7.0,6.0),(835.,-63.,82.4,6.9,4.0),(844.,-66.,79.5,6.8,1.5)]
        for i in range(len(ts)-1):
            a,b=ts[i:i+2]
            if x<=b[0]+.001:
                f=(x-a[0])/(b[0]-a[0])
                return tuple(a[k]+f*(b[k]-a[k]) for k in range(1,5))
        return ts[-1][1:]
    stations=(759.,763.,772.,786.,793.,802.,818.,835.,844.)
    seq=[]
    for x in stations:
        y,z,w,d=spine(x)
        seq.append([(x,y-w+.9,z),(x,y+w-.9,z),(x,y+w,z-.7),(x,y+w-.7,z-d+.7),
                    (x,y+w-2.0,z-d),(x,y-w+2.0,z-d),(x,y-w+.7,z-d+.7),(x,y-w,z-.7)])
    hand_carrier=loft("folded tapered carrier",seq,coat,.23)
    for side in (-1,1):
        webs=[]
        for x in (790.,798.,811.,827.,838.):
            y,z,w,d=spine(x);width=(.46 if x in (790.,838.) else .85)
            outer=y+side*(w-.26)
            webs.append([(x,outer,z-1.20),(x,outer+side*.21,z-1.35),
                         (x,outer+side*.21,z-1.35-width),(x,outer,z-1.55-width)])
        loft("formed stiffener",webs,coat,.10)
    # Machined flat-bottom pads meet the matching lands on the support.
    for y in (-61.,-71.):
        loft("bolt-down heel",[rect(844,y,5.45,3.72,.36,78),rect(844,y,5.45,3.72,.36,79.12)],inset,.13)
    def deck_point(x,y,z):
        return Vector((x,y-41.5-.137*(x-772),103.4+.117*(x-772)+z))
    def shape(name,layers,mat,bev=0):
        return loft(name,[[deck_point(*pt) for pt in loop] for loop in layers],mat,bev)
    def cover(name,xc,y,w,h,r,bt,up,mat):
        return shape(name,[rect(xc,y,w,h,r,bt),rect(xc,y,w,h,r,up)],mat,.065)
    # Split the cover into a planar plate with real through-apertures for the
    # rotary drum and the separate momentary key. The seal lies below its rim.
    panel=cover("removable instrument cover",779.,0,22.0,14.2,1.25,.10,.60,coat)
    for x,y,w,h in ((778,2.25,7.8,4.75),(783.8,-3.45,4.3,3.6)):
        cutter=cover("press tool",x,y,w,h,.57,-3.25,2.3,inset)
        for part in (panel,hand_carrier):
            mod=part.modifiers.new("through aperture","BOOLEAN");mod.operation='DIFFERENCE';mod.object=cutter
            part.modifiers.move(len(part.modifiers)-1,0)
            bpy.context.view_layer.objects.active=part
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
        cover("sealed recess floor",x,y,w-.04,h-.04,.45,-3.22,-3.08,gasket)
    # Raised side guards and an integral palm rest merge by fitted interfaces.
    for y in (-6.45,6.45):
        layers=[rect(782.0,y,11.2,.75,.31,.52),rect(782.0,y,10.8,.69,.3,.93),rect(782.0,y,9.2,.53,.24,1.10)]
        shape("edge guard",layers,coat,.09)
    shape("elastomer palm heel",[rect(766.4,0,10.9,12.8,2.4,.16),rect(766.4,0,10.4,12.4,2.35,1.12),
         rect(766.4,0,8.9,11.1,2.25,1.53)],cap,.27)
    def circle(cx,cy,r,z,segments=32):
        return [(cx+r*math.cos(i*math.tau/segments),cy+r*math.sin(i*math.tau/segments),z) for i in range(segments)]
    for x in (769.15,788.8):
        for y in (-5.6,5.6):
            shape("countersunk captive retainer",[circle(x,y,.35,.57),circle(x,y,.34,.65),circle(x,y,.20,.68),
                  circle(x,y,.13,.67,32),circle(x,y,.09,.60,32)],steel)
    # Axial rings and a lobed knurled rubber overmould are separate pieces.
    def drum(name,rings,mat,grip=False):
        ss=[]
        for y,rad in rings:
            ring=[]
            for i in range(112):
                a=i*math.tau/112; r=rad*(.98+.030*math.cos(28*a) if grip else 1.)
                ring.append(deck_point(778+r*math.cos(a),y,-.38+r*math.sin(a)))
            ss.append(ring)
        o=loft(name,ss,mat)
        for p in o.data.polygons[:-2]:p.use_smooth=True
        return o
    drum("journal",[(.05,.58),(4.44,.58)],steel)
    drum("soft ribbed thumbwheel",[(.41,2.21),(.60,2.63),(.92,2.70),(3.44,2.70),(3.80,2.64),(4.02,2.22)],rubber,True)
    drum("wheel index band",[(1.16,2.72),(1.44,2.72)],amber)
    cover("accept key plunger",783.8,-3.45,3.46,2.82,.63,.12,.88,inset)
    cover("concave accept cap",783.8,-3.45,3.32,2.67,.58,.87,1.09,cap)
    for y in (-3.98,-3.50,-3.02):
        cover("raised tactile bar",783.82,y,1.69,.105,.043,1.08,1.15,mark)
    # Narrow physical legends are silk-screened on the operator side.
    fontpath="C:/Windows/Fonts/msyh.ttc"
    ft=bpy.data.fonts.load(fontpath,check_existing=True)
    for string,x,y in (("泊位",773,2.15),("确认",780.0,-3.47)):
        cu=bpy.data.curves.new("Berth selector legend","FONT");cu.font=ft;cu.body=string
        cu.size=1.10;cu.align_x="CENTER";cu.align_y="CENTER";cu.materials.append(mark)
        o=bpy.data.objects.new("K01 selector | "+string,cu);grp.objects.link(o)
        o.location=deck_point(x,y,.67)
        normal=Vector((-.117,0,1)).normalized(); right=Vector((0,-1,0))
        from mathutils import Matrix
        o.rotation_euler=Matrix((right,normal.cross(right),normal)).transposed().to_euler()
    grp["carrierFootContactCM"]="844,-61,78 ; 844,-71,78"
    grp["thumbwheelCentreCM"]=list(deck_point(778,2.25,-.38))
    # A single bent instrument shelf ties the lower lips together, leaving
    # the centre pedal bay open below it. The forward rail is a service
    # raceway. Its outboard end aligns with the flight-deck shoulder.
    finish=material("ceramic grey baked enamel",(.238,.253,.239),.41,.44,True)
    edgecoat=material("anodised service insert",(.115,.131,.126),.38,.70)
    def datum(y):
        tabs=[(-92,845,85.7),(-85,844,82.6),(-55,850.4,79.6),(-36,853.0,80.4),
              (-28,853.6,81.6),(63,853.6,81.6),(81.5,853.8,81.8),(87.5,857.8,84.9)]
        for a,b in zip(tabs,tabs[1:]):
            if y<=b[0]:
                t=(y-a[0])/(b[0]-a[0])
                return a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t
        return tabs[-1][1:]
    def railcoord(y,bx,el):
        x,z=datum(y);return (x+bx,y,z+el)
    spans=(-92.,-85.,-69.,-55.,-36.,-28.,-8.,40.,63.,81.5,87.5)
    # Back wall laps the existing lower cross-rail at X 873 / 866, and
    # the top return extends under the instrument mounting rests.
    rail=[]
    for y in spans:
        back=877.1+11*min(0,max(-1,(y+38)/45))-datum(y)[0]-.5
        section=[(back,1.1),(8.9,1.1),(5.7,.86),(2.8,.5),(.25,-.1),
                 (-.46,-.81),(-.46,-2.25),(1.18,-6.95),(1.93,-7.30),
                 (back,-7.30),(back,-6.51),(2.53,-6.51),(.36,-2.07),(.36,-1.26),
                 (3.0,-.28),(8.95,.33),(back,.33)]
        rail.append([railcoord(y,bx,el) for bx,el in section])
    shelf=loft("continuous cast instrument sill",rail,finish,.22)
    # The case cleanly conceals the void across the old cockpit rack. A
    # short top transition surrounds the OUTER ends of the glass, rather
    # than placing a flat backing panel across the glazing or knee space.
    for side in (1,-1):
        s=[(79.4,84.9,850.1),(80.5,105.,855.0),(80.3,121.,858.8),(78.8,139.7,866.4)] if side==1 else [
            (-83.0,81.4,843.9),(-84.5,98.,849.0),(-87.4,116.5,853.8),(-86.8,129.9,858.1)]
        ss=[]
        ctr=[Vector((*q,ww)) for q,ww in zip(s,(7.4,8.2,7.6,4.0))]
        for j in range(22):
            t=j/7;i=min(2,int(t));t-=i
            a,b,c,d=ctr[max(0,i-1)],ctr[i],ctr[i+1],ctr[min(3,i+2)]
            yy,zz,xx,outer=(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5
            outer*=side
            contour=[(0,0),(.04,.14),(.18,.30),(.47,.46),(.93,.61),(1.54,.74),
                     (2.23,.84),(3.05,.92),(4.19,.976),(5.50,1),(13.76,1),
                     (14.80,.92),(15.42,.73),(15.5,.55),(12.3,-.05),(1.25,-.05)]
            ss.append([(xx+dx,yy+outer*k,zz) for dx,k in contour])
        cheek=loft("instrument cluster curved end casting",ss,finish,.22)
        for p in list(cheek.data.polygons)[:-2]:p.use_smooth=True
        # Fix the outer cheek from the side into the bridge instead of
        # leaving two featureless cast blocks alongside the screen.
        for j in (0,2):
            yy,zz,xx=s[j]
            def sidestud(rad,dx):
                return [(xx+.42-dx,yy+side*2.0+rad*math.cos(i*math.tau/32),
                         zz+2.4+rad*math.sin(i*math.tau/32)) for i in range(32)]
            loft("shoulder anchor counterbore",[sidestud(.66,.11),sidestud(.66,.16),sidestud(.46,.17),
                  sidestud(.39,.10)],inset,ends=False)
            loft("cheek flush anchor",[sidestud(.40,.09),sidestud(.35,.17),sidestud(.15,.17),
                  sidestud(.11,.11)],steel,ends=False)
    # The glare shield lands under the existing window sill on one side
    # and the backs of the independent removable instruments on the other.
    # The berth unit is lower; discharge slots in its top shroud vent its
    # rear cavity without raising the shield into the pilot's sightline.
    def roof(y,t):
        ay=abs(y)
        bx=888. if ay<66 else 888.-7.*min(1.,(ay-66)/27)
        bz=146.12 if ay<66 else 146.12-5.5*min(1.,(ay-66)/27)
        # The two fitted hoods change elevation over the space behind the
        # bevels. Zero end slope prevents a crease above the main display.
        a=max(0.,min(1.,(y+52.)/22.))
        a=a*a*(3.-2.*a)
        fx=(869.2+.268*(y+62.0))*(1-a)+872.5*a
        fz=127.6*(1-a)+140.1*a
        return Vector((fx*(1-t)+(bx+.08)*t,y,
                       fz*(1-t)+bz*t+.17*math.sin(t*math.pi)))
    ys=sorted({-86.4,-84.5,-78.,-72.,-66.,-62.,-54.,-47.,-41.5,-39.,-33.,-30.,22.,61.,78.8,80.6,
               *range(-84,80,2)})
    # Slotted pressing. Each removed quad has four actual folded walls
    # down to the inside of the sheet. Slots share the tangent of the shroud.
    ts=[0.,.12,.24,.305,.41,.475,.58,.645,.75,.815,.92,1.]
    verts=[];faces=[];faceslot=[];indices={}
    def quad(q,m=0):
        face=[]
        for v in q:
            key=tuple(round(k,5) for k in v)
            if key not in indices:
                indices[key]=len(verts);verts.append(v)
            face.append(indices[key])
        faces.append(tuple(face));faceslot.append(m)
    def down(v,d):return v-Vector((0,0,d))
    for iy,(y1,y2) in enumerate(zip(ys,ys[1:])):
        for it,(t1,t2) in enumerate(zip(ts,ts[1:])):
            q=[roof(y1,t1),roof(y1,t2),roof(y2,t2),roof(y2,t1)]
            is_slot=(it in (2,4,6,8)) and ((-78.01<=y1 and y2<=-66.) or (-62.01<=y1 and y2<=-47.0))
            if is_slot:
                quad([down(v,1.85) for v in q],2)
                for edge,(a,b) in enumerate(zip(q,q[1:]+q[:1])):
                    if edge in (1,3) or (edge==0 and y1 in (-78.,-62.)) or (edge==2 and y2 in (-66.,-47.)):
                        quad([a,b,down(b,1.85),down(a,1.85)],1)
                # Recessed sloping vane in the return, not a black rectangle.
                blade=[down(q[0],.89),down(q[1],.46),down(q[2],.46),down(q[3],.89)]
                quad(blade,3)
            else:
                quad(q)
            if it==0:quad([q[3],q[0],down(q[0],1.1),down(q[3],1.1)],1)
            if iy==0:quad([q[0],q[1],down(q[1],1.2),down(q[0],1.2)],1)
            if iy==len(ys)-2:quad([q[2],q[3],down(q[3],1.2),down(q[2],1.2)],1)
    anti=material("light absorbing moulded cowl",(.027,.034,.034),.86,0,True)
    next(n for n in anti.node_tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value=.17
    skin=mesh("serviceable cowl between sill and instruments",verts,faces,anti)
    for m in (edgecoat,gasket,inset):skin.data.materials.append(m)
    for p,i in zip(skin.data.polygons,faceslot):
        p.material_index=i;p.use_smooth=(i==0)
    # Separate normals across the folded return but share them across the
    # developed upper skin, including the old triangulation fan position.
    edges={}
    for p in skin.data.polygons:
        for key in p.edge_keys:edges.setdefault(key,set()).add(p.material_index)
    for e in skin.data.edges:
        if len(edges.get(e.key,()))>1:e.use_edge_sharp=True
    def drawerpoint(y,h,n):
        # Surface normal of the tray's angled face points aft toward pilot.
        return railcoord(y, .19-.36*(h+4.0)-n,h)
    def drawer_rect(name,cy,h,w,hh,rad,layers,ma):
        return loft(name,[[drawerpoint(u,v,dep) for u,v,_ in rect(cy,h,w,hh,rad,0)] for dep in layers],ma,.055)
    drawer_rect("removable avionics access seal",31.,-4.04,55.,4.91,.76,[.46,.64],gasket)
    drawer_rect("avionics access face",31.,-4.04,54.57,4.46,.68,[.64,1.],edgecoat)
    # Narrow real recess around the keeper lever, its pivot and lanyard land.
    for cy in (6.60,55.40):
        drawer_rect("keeper finger relief",cy,-4.04,3.8,2.52,.59,[1.,1.11],gasket)
        drawer_rect("captive lever body",cy,-4.00,2.88,.88,.32,[1.1,1.49],steel)
        drawer_rect("keeper pivot",cy+1.1,-4.00,.41,.54,.17,[1.48,1.57],inset)
    ft_mono=bpy.data.fonts.load("C:/Windows/Fonts/consola.ttf",check_existing=True)
    def printface(label,cy,h,size,ma):
        n=Vector((-1.,0,.36)).normalized();rr=Vector((0.,-1.,0.))
        cu=bpy.data.curves.new(label,"FONT");cu.font=ft_mono;cu.size=size
        cu.body=label;cu.align_x="CENTER";cu.align_y="CENTER";cu.materials.append(ma)
        o=bpy.data.objects.new("K01 selector | raceway ID",cu);grp.objects.link(o)
        o.location=drawerpoint(cy,h,1.13)
        o.rotation_euler=Matrix((rr,n.cross(rr),n)).transposed().to_euler()
    printface("K-01    /    I-O",33.,-4.04,1.22,mark)
    # Service cable mates at a keyed test socket. Threaded retaining ring,
    # insulating body and actual recessed socket lanes are separately visible.
    cy=-12.;h=-4.0
    def port(name,rad,depths,ma,count):
        rings=[[drawerpoint(cy+r*math.cos(i*math.tau/count),h+r*math.sin(i*math.tau/count),d)
                for i in range(count)] for d,r in depths]
        return loft(name,rings,ma,ends=False)
    port("bulkhead test socket shoulder",1.7,[(.35,1.72),(.9,1.72),(1.13,1.57),(1.13,1.24)],steel,32)
    port("socket keyed insulator",1.21,[(1.12,1.25),(.83,1.11),(.83,.66),(.83,.01)],inset,32)
    for yy,hh in ((-.43,-.21),(.43,-.21),(0,.46)):
        drawer_rect("diagnostic socket contact",cy+yy,h+hh,.36,.32,.13,[.83,.88],gasket)
    # Removable right-hand console tongue: a keyed saddle straddles the
    # last 5 cm of the arm. Twin lips bolt onto the sill above its two
    # contact pads. The centre stays open so the tongue can slide out.
    collar_sections=[]
    for xx in (839.3,839.85,841.5,844.0):
        yy,zz,ww,dd=spine(xx)
        outer=[(-ww-1.08,-2.22),(-ww-1.08,.20),(-ww+.20,1.30),
               (ww-.20,1.30),(ww+1.08,.20),(ww+1.08,-2.22),
               (ww+.18,-2.22),(ww+.18,-.10),(ww-.56,.50),
               (-ww+.56,.50),(-ww-.18,-.10),(-ww-.18,-2.22)]
        collar_sections.append([(xx,yy+dy,zz+dz) for dy,dz in outer])
    loft("operator console keyed receiver saddle",collar_sections,edgecoat,.14)
    for y in (-75.4,-55.1):
        # Cover mates to actual inclined surface. Its darker flange is
        # silhouette-readable in the same view as both instruments.
        drawer_rect("carrier side ear seal",y,-2.95,6.40,3.14,.60,[.40,.60],gasket)
        drawer_rect("saddle captive side ear",y,-2.95,6.06,2.82,.51,[.61,1.06],edgecoat)
        ring=lambda r,d,n: [drawerpoint(y+r*math.cos(i*math.tau/n),-2.95+r*math.sin(i*math.tau/n),d) for i in range(n)]
        loft("ear quarter turn ferrule",[ring(.82,1.05,24),ring(.80,1.22,24),ring(.57,1.22,24),
              ring(.51,1.11,24)],steel,ends=False)
        loft("ear cam and recessed drive",[ring(.52,1.11,24),ring(.48,1.19,24),
              ring(.18,1.19,24),ring(.13,1.04,24)],inset,ends=False)
    return grp

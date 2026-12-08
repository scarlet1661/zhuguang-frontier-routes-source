"""Cut, sewn pilot-seat covers, authored in the assembled K-01 hull coordinates (cm)."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def _filament_tile():
    """A single large, band-limited weave tile; RGB stores tone, relief and nap."""
    size=960
    rng=np.random.default_rng(257)
    yy,xx=np.mgrid[:size,:size]/size
    def uneven_courses(t,count):
        widths=rng.uniform(.84,1.16,count)
        edges=np.concatenate(([0],np.cumsum(widths)))
        return np.interp(t,edges/edges[-1],np.arange(count+1))
    # Slightly irregular thread pitches and twist; all phases agree at a tile
    # boundary. An uninterrupted photograph supplies the low-frequency yarn
    # variation, independently of the actual warp/weft crossings below.
    ua=uneven_courses(xx,110)+.115*np.sin(2*np.pi*(3*yy+xx))+.045*np.sin(2*np.pi*(7*yy-4*xx))
    va=uneven_courses(yy,104)+.105*np.sin(2*np.pi*(2*xx-yy))+.035*np.sin(2*np.pi*(5*xx+3*yy))
    warp=.5+.5*np.cos(2*np.pi*ua);weft=.5+.5*np.cos(2*np.pi*va)
    tie=.5+.5*np.cos(np.pi*(ua-va))
    form=.55*(warp*tie+weft*(1-tie))+.21*(warp+weft)
    sample=bpy.data.images["K01 seat | scanned yarn swatch"]
    w,h=sample.size
    rgba=np.empty(w*h*4,np.float32);sample.pixels.foreach_get(rgba)
    scan=rgba.reshape((h,w,4))[:,:,0]
    fy,fx=np.mgrid[:h,:w];fx=np.minimum(fx,w-fx);fy=np.minimum(fy,h-fy)
    # The donor grid itself is deliberately removed. Its narrow peaks caused
    # the former broad interference bands on the obliquely viewed cushion.
    spectrum=np.fft.fft2(scan)
    slow=np.fft.ifft2(spectrum*np.exp(-(fx*fx+fy*fy)/(2*4.5**2))).real
    slow=(slow-np.mean(slow))/max(np.std(slow),.0001)
    tone=slow[(yy*h).astype(int),(xx*w).astype(int)].clip(-2.5,2.5)
    a=np.ones((size,size,4),np.float32)
    a[:,:,0]=(.48+.55*(form-.48)+.040*tone).clip(0,1)
    a[:,:,1]=(.50+.65*(form-.48)).clip(0,1)
    a[:,:,2]=(.46+.085*tone+.14*(weft-warp)).clip(0,1)
    img=bpy.data.images.new("K01 cushion | irregular plain weave and fibre nap",width=size,height=size,alpha=False)
    img.colorspace_settings.name="Non-Color";img.pixels.foreach_set(a.ravel());img.pack()
    return img


def _fabric(base, name, tint, rough, cloth_tile):
    """Shade individual threads only while the camera can resolve their pitch."""
    mat = base.copy()
    mat.name = "K01 upholstery | " + name
    nt=mat.node_tree
    shader=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
    scan=next(n for n in nt.nodes if n.type=="TEX_IMAGE")
    scan.projection="FLAT";scan.interpolation="Cubic";scan.image=cloth_tile
    uv=nt.nodes.new("ShaderNodeUVMap");uv.uv_map="Tailored cover cm"
    scale=nt.nodes.new("ShaderNodeVectorMath");scale.operation="SCALE"
    scale.inputs["Scale"].default_value=5.1/11.3
    nt.links.new(uv.outputs[0],scale.inputs[0]);nt.links.new(scale.outputs[0],scan.inputs["Vector"])
    channels=nt.nodes.new("ShaderNodeSeparateColor");nt.links.new(scan.outputs["Color"],channels.inputs["Color"])
    geometry=nt.nodes.new("ShaderNodeNewGeometry")
    incidence=nt.nodes.new("ShaderNodeVectorMath");incidence.operation="DOT_PRODUCT"
    nt.links.new(geometry.outputs["Normal"],incidence.inputs[0]);nt.links.new(geometry.outputs["Incoming"],incidence.inputs[1])
    absolute=nt.nodes.new("ShaderNodeMath");absolute.operation="ABSOLUTE";nt.links.new(incidence.outputs["Value"],absolute.inputs[0])
    guard=nt.nodes.new("ShaderNodeMath");guard.operation="MAXIMUM";guard.inputs[1].default_value=.14
    nt.links.new(absolute.outputs[0],guard.inputs[0])
    distance=nt.nodes.new("ShaderNodeCameraData")
    projected=nt.nodes.new("ShaderNodeMath");projected.operation="DIVIDE"
    nt.links.new(distance.outputs["View Distance"],projected.inputs[0]);nt.links.new(guard.outputs[0],projected.inputs[1])
    visibility=nt.nodes.new("ShaderNodeMapRange");visibility.interpolation_type="SMOOTHERSTEP"
    for key,value in (("From Min",38),("From Max",195),("To Min",.89),("To Max",.038)):
        visibility.inputs[key].default_value=value
    nt.links.new(projected.outputs[0],visibility.inputs["Value"])
    fine=nt.nodes.new("ShaderNodeMixRGB");fine.inputs[1].default_value=(.50,.50,.50,1)
    nt.links.new(visibility.outputs[0],fine.inputs[0]);nt.links.new(channels.outputs["Red"],fine.inputs[2])
    # Local variations in fibre density are irregular and coarser than a
    # single crossing. They remain legible after the regular yarns average out.
    elongated=nt.nodes.new("ShaderNodeVectorMath");elongated.operation="MULTIPLY"
    elongated.inputs[1].default_value=(49,102,1)
    nt.links.new(scale.outputs[0],elongated.inputs[0])
    slub=nt.nodes.new("ShaderNodeTexNoise");slub.inputs["Scale"].default_value=1.08
    slub.inputs["Detail"].default_value=1.35;slub.inputs["Roughness"].default_value=.52
    nt.links.new(elongated.outputs[0],slub.inputs["Vector"])
    variation=nt.nodes.new("ShaderNodeMath");variation.operation="MULTIPLY_ADD"
    nt.links.new(slub.outputs["Fac"],variation.inputs[0]);variation.inputs[1].default_value=.61;variation.inputs[2].default_value=-.305
    combined=nt.nodes.new("ShaderNodeMath");combined.operation="ADD"
    nt.links.new(fine.outputs[0],combined.inputs[0]);nt.links.new(variation.outputs[0],combined.inputs[1])
    ramp=next(n for n in nt.nodes if n.type=="VALTORGB")
    for e,m in zip(ramp.color_ramp.elements,(.59,1.45)):
        e.color=(*[v*m for v in tint],1)
    nt.links.new(combined.outputs[0],ramp.inputs[0])
    bump=next(n for n in nt.nodes if n.type=="BUMP")
    bump.inputs["Distance"].default_value=.017
    strength=nt.nodes.new("ShaderNodeMath");strength.operation="MULTIPLY";strength.inputs[1].default_value=.23
    nt.links.new(visibility.outputs[0],strength.inputs[0]);nt.links.new(strength.outputs[0],bump.inputs["Strength"])
    nt.links.new(channels.outputs["Green"],bump.inputs["Height"])
    load=nt.nodes.new("ShaderNodeAttribute");load.attribute_name="Compressed nap"
    shades=nt.nodes.new("ShaderNodeMixRGB");shades.blend_type="MULTIPLY"
    shades.inputs[2].default_value=(.81,.87,.90,1)
    nt.links.new(load.outputs["Fac"],shades.inputs[0])
    nt.links.new(ramp.outputs[0],shades.inputs[1]);nt.links.new(shades.outputs[0],shader.inputs["Base Color"])
    old=shader.inputs["Roughness"].links[0].from_node
    old.inputs["To Min"].default_value=rough-.13;old.inputs["To Max"].default_value=rough+.09
    nt.links.new(channels.outputs["Blue"],old.inputs["Value"])
    reduction=nt.nodes.new("ShaderNodeMath");reduction.operation="MULTIPLY_ADD"
    nt.links.new(load.outputs["Fac"],reduction.inputs[0]);reduction.inputs[1].default_value=-.115
    nt.links.new(old.outputs[0],reduction.inputs[2]);nt.links.new(reduction.outputs[0],shader.inputs["Roughness"])
    mat.diffuse_color=(*tint,1)
    return mat


def build(scene=None):
    scene=scene or bpy.context.scene
    collection=bpy.data.collections.new("K01 | seat cover and foam set")
    scene.collection.children.link(collection)
    original=bpy.data.objects["Seat pan | shaped thigh bolster"]
    cloth=original.material_slots[0].material
    cloth_tile=_filament_tile()
    center=_fabric(cloth,"petrol graphite facing",(.039,.059,.069),.82,cloth_tile)
    rail=_fabric(cloth,"reinforced slate bias panel",(.026,.038,.046),.78,cloth_tile)
    boxing=_fabric(cloth,"dense charcoal boxing",(.022,.030,.034),.72,cloth_tile)
    yarn=bpy.data.materials["K01 seat service | bound hem thread"]
    binder=bpy.data.materials["K01 seat service | turned indigo gusset"]
    # Thread and piping from the existing scan have their own shaders.
    def cord(name,paths,rad,mat,loop=False):
        data=bpy.data.curves.new(name,"CURVE");data.dimensions="3D";data.bevel_depth=rad;data.bevel_resolution=2
        for pp in paths:
            path=data.splines.new("POLY");path.points.add(len(pp)-1);path.use_cyclic_u=loop
            for point,pos in zip(path.points,pp):point.co=(*pos,1)
        o=bpy.data.objects.new(name,data);collection.objects.link(o);data.materials.append(mat)
        return o

    def stitches(name,points,step=.43):
        positions=[Vector(p) for p in points]
        ds=np.cumsum([0]+[(b-a).length for a,b in zip(positions,positions[1:])])
        def point(s):
            i=min(int(np.searchsorted(ds,s,side="right"))-1,len(positions)-2)
            return positions[i].lerp(positions[i+1],(s-ds[i])/(ds[i+1]-ds[i]))
        spans=[[point(s),point(s+step*.61)] for s in np.arange(0,ds[-1]-step,step)]
        return cord(name,spans,.034,yarn)

    for o in scene.objects:
        n=o.name
        if n.startswith(("Seat pan | shaped thigh bolster","Seat trim | French welt","Seat cushion | thigh panel topstitch",
                         "Back | contoured","Back | turned cushion perimeter","Back | curved cover dart",
                         "Back | edge of dart stitch")):
            o.hide_render=True;o.hide_set(True)

    def make_cover(name, face, surround, cut, uv_at, nu=113,nv=117):
        # The large face and the boxed returns share vertices along the entire
        # edge. Even at an oblique view there is no gap under a separately laid seam.
        uu=np.linspace(-1,1,nu);vv=np.linspace(-1,1,nv)
        verts=[];wear=[];polys=[];mat_indices=[]
        cut_column=38/56
        def fabric_u(u,v):
            limit=cut(v);a=abs(u)
            value=a*limit/cut_column if a<=cut_column else limit+(a-cut_column)*(1-limit)/(1-cut_column)
            return math.copysign(value,u)
        for v in vv:
            for u in uu:
                pos,nap=face(fabric_u(u,v),v)
                verts.append(pos);wear.append(nap)
        for j in range(nv-1):
            for i in range(nu-1):
                a=j*nu+i;polys.append((a,a+1,a+nu+1,a+nu))
                mat_indices.append(int(abs((uu[i]+uu[i+1])*.5)>cut_column))
        ids=(list(range(nu))+[j*nu+nu-1 for j in range(1,nv)]+
             [(nv-1)*nu+i for i in range(nu-2,-1,-1)]+[j*nu for j in range(nv-2,0,-1)])
        prev=ids[:]
        for k in range(1,8):
            row=[]
            for i in ids:
                j,ii=divmod(i,nu);p=surround(fabric_u(uu[ii],vv[j]),vv[j],verts[i],k)
                row.append(len(verts));verts.append(p);wear.append(wear[i]*(1-k/7.))
            for j,a in enumerate(prev):
                ne=(j+1)%len(prev);polys.append((a,row[j],row[ne],prev[ne]));mat_indices.append(2 if k>=3 else 1)
            prev=row
        polys.append(tuple(reversed(prev)));mat_indices.append(2)
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],polys)
        for mat in (center,rail,boxing):data.materials.append(mat)
        for p,i in zip(data.polygons,mat_indices):p.material_index=i;p.use_smooth=True
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(data);bm.free()
        colors=data.attributes.new("Compressed nap","FLOAT","POINT");colors.data.foreach_set("value",wear)
        uv=data.uv_layers.new(name="Tailored cover cm")
        for f in data.polygons:
            for li in f.loop_indices:
                p=data.vertices[data.loops[li].vertex_index].co
                a,b=uv_at(p)
                if f.material_index==1: a,b=.865*a+.5*b,-.5*a+.865*b
                uv.data[li].uv=(a/5.1,b/5.1)
        obj=bpy.data.objects.new(name,data);collection.objects.link(obj)
        return obj

    def gauss(x,w):return math.exp(-(x/w)**2)
    def smooth(x):return max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
    def seat_geometry(u,v):
        width=32.4-2.15*max(0,-v)**2-1.7*max(0,v)**7
        y=u*width
        x=723+32.45*v-v*(3.15*abs(u)**4+1.95*abs(u)**12)
        a=abs(y)
        z=(68.66+1.56*gauss(a-20,7.2)+1.47*(abs(u)**3)
           +.63*gauss(x-742,12)*gauss(a-12.3,8)-1.13*gauss(x-721,7.8)*gauss(a-8.8,4.7)
           -.77*gauss(x-718,7.7)*gauss(y,5.4)-.34*gauss(x-735,13)*gauss(y,5.1)
           -3.20*smooth((x-(745.9+.036*a))/9.8)+.32*gauss(x-749.6,3.6)*gauss(a-15,13)
           -.58*(abs(u)**11))
        # Each leg wears a small bias in the welt. Keep the centre beneath the
        # lap buckle at design level and leave one gentle residual sit mark.
        path=.675+.066*(v+.32)**2+.04*v
        z-=.275*gauss(abs(u)-path,.023)
        for sign in (-1,1):
            line=-.59+sign*.045+.29*(abs(u)-.7)
            z+=.16*gauss(v-line,.055)*gauss(u-sign*.82,.155)
            z-=.13*gauss(v-line-.058,.039)*gauss(u-sign*.81,.155)
        # The steel receiver beds on its original underside. Adjacent free
        # foam swells slightly, while the footprint is flattened by the
        # casting. Its centre therefore contacts the housing without lifting it.
        dx=x-733
        footprint=(abs(dx/4.52)**4+abs(y/3.29)**4)**.25
        free_crown=.56*gauss(dx,7.8)*gauss(y,5.7)
        loaded=smooth((1.42-footprint)/.50)
        z=(z+free_crown)*(1-loaded)+68.49*loaded
        # The folded and single-ply web follow the actual fixed eye route.
        # Make a shallow, broad impression, with a low displaced shoulder on
        # the fore/aft edges. The outer clevis remains fixed at the pan wall.
        path_x=float(np.interp(a,[7.39,10.8,14.3,17,21,25,28.6,31,32.2],
                               [733,732.9,732.43,731.5,729.3,726.5,723.56,721.8,720.8]))
        belt=abs(x-path_x)
        pressure=smooth((a-8.5)/4.2)*smooth((32.1-a)/3.2)
        z+=pressure*(-.41*math.exp(-(belt/2.04)**4)+.135*gauss(belt-2.92,.73))
        wear=min(1,.54*gauss(x-721,12)*gauss(a-9,8)+.42*gauss(x-743,12)*gauss(a-14,9))
        return Vector((x,y,z)),wear
    seat_offset=68.61-seat_geometry(0,0)[0].z
    def seat(u,v):
        p,wear=seat_geometry(u,v)
        footprint=(abs((p.x-733)/4.52)**4+abs(p.y/3.29)**4)**.25
        p.z+=seat_offset*gauss(p.x-723,7)*gauss(p.y,5)*smooth((footprint-.95)/.50)
        return p,wear
    def seat_return(u,v,p,k):
        # Foam underside lands on the rolled metal pan at z 59.40. The skirt
        # turns below the foam radius, then steps in over the edge of the pan.
        progress=(0,.05,.13,.26,.48,.72,.92,1)[k]
        bulge=(0,.12,.25,.33,.10,-.36,-.80,-1.05)[k]
        return Vector((p.x+bulge*v,p.y+bulge*u,p.z+(59.32-p.z)*progress))
    make_cover("Upholstery | waterfall seat and formed thigh rolls",seat,seat_return,
               lambda v:.675+.066*(v+.32)**2+.04*v,
               lambda p:(p.y,p.x+.46*p.z))
    for s in (-1,1):
        pts=[];ss=[]
        for v in np.linspace(-.985,.98,167):
            u=s*(.675+.066*(v+.32)**2+.04*v)
            p=seat(u,v)[0];p.z+=.032;pts.append(p)
            q=seat(u+s*.022,v)[0];q.z+=.039;ss.append(q)
        cord("Cushion | thigh rolled French seam",[pts],.083,binder)
        stitches("Cushion | topstitch following thigh roll",ss)

    z_knots=[68.7,76,83,91,99,105,114,122,129,136,143,146.5]
    widths=[24,26,27.6,28.7,28.8,29.2,30.5,30.4,28.7,27.8,26.2,24.3]
    def back(u,v):
        z=107.65+38.95*v - max(v,0)**6*(1.8*abs(u)**4+1.0*abs(u)**11)+max(-v,0)**7*1.9*abs(u)**6
        w=float(np.interp(z,z_knots,widths))-2.80*gauss(z-126,18)-1.56*gauss(z-138,8.5)
        y=u*w;a=abs(y)
        x=(712.3-.025*(z-107)+2.94*gauss(a-20.5,7.1)+1.29*abs(u)**4
           +2.16*gauss(z-88.4,11)*gauss(a-5.5,15)-1.18*gauss(y,6.4)*gauss(z-114,23)
           +.85*gauss(z-122,12)*gauss(a-12,8)-1.02*abs(v)**8)
        # Side panels are tensioned on the diagonal. The two wide cut lines
        # traverse one continuous volume, with a deep welt only in the lumbar.
        lower=98.3+3.7*abs(u)**1.7+.22*u
        upper=126.1+5.15*abs(u)**1.9-.27*u
        x-=.63*gauss(z-lower,.84)+.47*gauss(z-upper,.92)
        x+=.54*gauss(z-lower-2.15,2.5)+.43*gauss(z-upper+2.3,2.1)
        x-=.26*gauss(abs(u)-(.69+.088*v*v-.035*v),.027)
        harness_y=float(np.interp(z,[69,74,78,86,96,105,115,119,125.3,131,136,142,145.4,147],
                                   [4.2,5.65,6.51,7.9,9.05,11,13,14.04,15.2,16.4,17.1,18.3,19,19]))
        rail_x=float(np.interp(z,[69,74,78,86,96,105,115,119,121,123,125,131,136,142,144.2,146,147],
                               [727,717.96,716.67,716.04,716.48,716.6,715.56,714.98,715.58,716,715.05,715.6,715.45,714.15,712.7,708.8,708]))
        dist=abs(a-harness_y)
        x-=smooth((8.3-dist)/4.5)*max(0,x-(rail_x-1.12))
        x-=.17*gauss(z-(105.7+.52*(a-21)),.82)*gauss(a-23,4.9)
        wear=min(.90,.39*gauss(y,18)*gauss(z-89,17)+.49*gauss(dist,3.1)*gauss(z-119,29))
        return Vector((x,y,z)),wear
    def back_return(u,v,p,k):
        steps=(0,.05,.14,.27,.44,.65,.86,1)
        radius=(0,.19,.33,.41,.35,.13,-.12,-.54)[k]
        return Vector((p.x+(704.35-p.x)*steps[k],p.y+(radius-3.55*steps[k])*u,p.z+radius*v))
    make_cover("Upholstery | one lumbar shoulder and thoracic cover",back,back_return,
               lambda v:.69+.088*v*v-.035*v,lambda p:(p.y,p.z+.31*p.x))
    for which in (0,1):
        pts=[];st=[]
        for u in np.linspace(-.961,.961,181):
            zz=(98.3+3.7*abs(u)**1.7+.22*u) if which==0 else (126.1+5.15*abs(u)**1.9-.27*u)
            v=(zz-107.65)/38.95
            for out,dz,dx in ((pts,0,.054),(st,.51,.044)):
                q=back(u,v+dz/38.95)[0];q.x+=dx;out.append(q)
        cord("Back cover | inset transverse welt",[pts],.085,binder);stitches("Back cover | fell seam",st)
    for side in (-1,1):
        st=[]
        for v in np.linspace(-.94,.95,162):
            q=back(side*(.69+.088*v*v-.035*v+.014),v)[0];q.x+=.053;st.append(q)
        stitches("Back cover | dart closing side boxing",st)

    # Only the soft head pad is tailored here. Its hard carrier and guide
    # sockets retain the original geometry and the blind installation pocket.
    head=bpy.data.objects["Head | one sewn pad with loaded cheeks"]
    head.data=head.data.copy()
    subdivision=head.modifiers.new("Subdivide the padded face for contact shaping","SUBSURF")
    subdivision.subdivision_type="SIMPLE";subdivision.levels=2
    dg=bpy.context.evaluated_depsgraph_get()
    high=bpy.data.meshes.new_from_object(head.evaluated_get(dg),depsgraph=dg)
    head.modifiers.remove(subdivision);head.data=high
    def dart(z):return 13.4+1.76*((z-170)/11)**2-.14*(z-170)
    for v in head.data.vertices:
        x,y,z=v.co
        mask=smooth((x-697.5)/7.7);a=abs(y)
        v.co.x+=mask*(-1.54*gauss(y,8.8)*gauss(z-170,6.15)+1.27*gauss(a-13.8,5.3)*gauss(z-171,7.1)
                     -.35*gauss(a-dart(z),.64)-.21*gauss(a-12.8,2.8)*gauss(z-164.5-.30*(a-13.5),1.0))
    # Use the photographed yarn on the rear-facing side boxing as well as on
    # the front. The pressure sheen is local to the crown of the removable pad.
    head_face=center.copy();head_face.name="K01 upholstery | headrest central panel and cheeks"
    nt=head_face.node_tree;shader=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
    before=shader.inputs["Base Color"].links[0].from_node
    edge=nt.nodes.new("ShaderNodeAttribute");edge.attribute_name="Cheek return"
    mix=nt.nodes.new("ShaderNodeMixRGB");mix.blend_type="MULTIPLY";mix.inputs[2].default_value=(.70,.73,.77,1)
    nt.links.new(edge.outputs["Fac"],mix.inputs[0]);nt.links.new(before.outputs[0],mix.inputs[1])
    nt.links.new(mix.outputs[0],shader.inputs["Base Color"])
    head.data.materials[0]=head_face;head.data.materials[1]=rail
    nap=head.data.attributes.new("Compressed nap","FLOAT","POINT")
    cheek=head.data.attributes.new("Cheek return","FLOAT","POINT")
    uv=head.data.uv_layers.new(name="Tailored cover cm")
    for i,vertex in enumerate(head.data.vertices):
        x,y,z=vertex.co;nap.data[i].value=.63*smooth((x-697)/8)*gauss(y,12)*gauss(z-172,6)
        cheek.data[i].value=smooth((abs(y)-dart(z)+.2)/.44)
    for poly in head.data.polygons:
        for li in poly.loop_indices:
            p=head.data.vertices[head.data.loops[li].vertex_index].co
            uv.data[li].uv=((p.y+.45*p.x)/5.1,(p.z-.27*p.x)/5.1)
    head.data.update()
    sewn_perimeter=bpy.data.objects["Head | inset front piping"]
    perimeter=[sewn_perimeter.matrix_world@Vector(p.co[:3]) for p in sewn_perimeter.data.splines[0].points]
    perimeter.append(perimeter[0])
    for side in (-1,1):
        def traced(offset):
            ends=[]
            for a,b in zip(perimeter,perimeter[1:]):
                fa=a.y-side*(dart(a.z)+offset);fb=b.y-side*(dart(b.z)+offset)
                if fa*fb<0:ends.append(a.lerp(b,fa/(fa-fb)))
            bottom,top=sorted(ends,key=lambda p:p.z)
            line=[bottom]
            for z in np.linspace(bottom.z+.12,top.z-.12,172):
                y=side*(dart(z)+offset)
                hit,q,n,_=head.ray_cast(Vector((732,y,z)),Vector((-1,0,0)))
                if hit:
                    p=q+n*.044
                    if z-bottom.z<.65:p=bottom.lerp(p,smooth((z-bottom.z)/.65))
                    if top.z-z<.65:p=top.lerp(p,smooth((top.z-z)/.65))
                    line.append(p)
            line.append(top)
            return line
        cord("Head cover | bias cheek and crown seam",[traced(0)],.085,binder)
        stitches("Head cover | cheek fell stitching",traced(.40))
    return collection

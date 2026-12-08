"""Two stowed pilot supplies fixed to the solid vertical side webs."""
import math
import bpy
from mathutils import Vector

def build(scene,folder):
    group=bpy.data.collections.new("K01 | retained sidewall equipment");scene.collection.children.link(group)
    mat=bpy.data.materials
    steel=mat["E2 | bead blasted alloy"]; dark=mat["Cabin | charcoal anodised rail"]
    rubber=mat["E2 | nitrile seals"]; edge=mat["Cabin | champagne anodised retainer"]
    painted=mat["Cabin | dark olive service panel"]

    def point(side,x,z,d):
        return (x,side*(221.25-d),z)
    def mesh(name,v,f,m):
        geo=bpy.data.meshes.new(name);geo.from_pydata(v,[],f);geo.materials.append(m);geo.update()
        o=bpy.data.objects.new(name,geo);group.objects.link(o);return o
    def wrap(name,side,rings,m,caps=True,smooth=False):
        n=len(rings[0]);v=[point(side,*p) for r in rings for p in r]
        f=[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i)
           for a in range(len(rings)-1) for i in range(n)]
        if caps:f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
        o=mesh(name,v,f,m)
        if smooth:
            for face in o.data.polygons[:(len(rings)-1)*n]:face.use_smooth=True
        return o
    def rect(x,z,w,h,r,d):
        return [(x+sx*(w/2-r)+r*math.cos(math.radians(a+i*15)),
                 z+sz*(h/2-r)+r*math.sin(math.radians(a+i*15)),d)
                for sx,sz,a in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)] for i in range(7)]
    def button(name,side,x,z,r,d,m):
        return wrap(name,side,[[(x+r*scale*math.cos(i*math.tau/36),z+r*scale*math.sin(i*math.tau/36),h)
                               for i in range(36)] for scale,h in ((.93,d),(1,d+.08),(.89,d+.17))],m)
    def cable(name,side,knots,m,r):
        c=bpy.data.curves.new(name,"CURVE");c.dimensions="3D";c.resolution_u=6;c.bevel_depth=r;c.bevel_resolution=3
        spl=c.splines.new("BEZIER");spl.bezier_points.add(len(knots)-1)
        for p,coord in zip(spl.bezier_points,knots):
            p.co=point(side,*coord);p.handle_left_type="AUTO";p.handle_right_type="AUTO"
        c.materials.append(m);o=bpy.data.objects.new(name,c);group.objects.link(o);return o

    # The lower half is held by a one-piece folded pocket. The cut-down
    # front exposes the edge of the card so it can be pulled with one hand.
    x=625;z=159
    wrap("Chart stowage | mounted backing",1,[rect(x,z,19.4,24.8,.95,-.05),rect(x,z,19.4,24.8,.95,.41)],dark)
    paper=mat.new("Flight folio | printed synthetic stock");paper.use_nodes=True
    tree=paper.node_tree;surf=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    tex=tree.nodes.new("ShaderNodeTexImage");im=bpy.data.images.load(str(folder/"port-card.png"),check_existing=True);im.pack();tex.image=im
    tree.links.new(tex.outputs["Color"],surf.inputs["Base Color"]);surf.inputs["Roughness"].default_value=.66
    # When the player looks towards +Y their right is +X.
    v=[];uv=[];faces=[];nx,ny=16,14
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx;w=j/ny
            d=.55+.19*math.sin(u*math.pi)+.15*w*w+.14*(u*w)**5
            v.append(point(1,x+(u-.5)*14.8+.33*w,z+(w-.5)*21+2.1,d));uv.append((u,w))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
    card=mesh("Flight folio | removable printed departure card",v,faces,paper)
    uv_layer=card.data.uv_layers.new(name="Card print")
    for loop in card.data.loops:uv_layer.data[loop.index].uv=uv[loop.vertex_index]
    mod=card.modifiers.new("Synthetic stock thickness","SOLIDIFY");mod.thickness=.055
    def pocket(top,depth):
        return [(x-8.45,z-10,depth),(x+8.45,z-10,depth),(x+8.45,z+top,depth),
                (x+6.7,z+top+.40,depth),(x+4.3,z+top-2.1,depth),
                (x-4.2,z+top-2.1,depth),(x-6.7,z+top+.4,depth),(x-8.45,z+top,depth)]
    wrap("Flight folio | thumb-cut spring keeper",1,[pocket(-3.5,1.06),pocket(-3.5,1.32)],painted)
    for dx in (-8.38,8.38):
        wrap("Flight folio | folded edge",1,[rect(x+dx,z-6.25,.51,7.6,.19,.32),rect(x+dx,z-6.25,.51,7.6,.19,1.32)],painted)
    for dx in (-8.73,8.73):
        for dz in (-11.2,11.25):button("Folio | rivet",1,x+dx,z+dz,.31,.42,steel)

    # Opposite the card is a small stowed wired cabin interphone. Its cable
    # exits through a flexible boot, hangs clear of the seat and plugs into
    # a separate bulkhead flange; it does not terminate in the lining.
    x=631;z=160;side=-1
    wrap("Interphone | mounting tray",side,[rect(x,z,11,23,1.3,-.05),rect(x,z,11,23,1.3,.55)],painted)
    wrap("Interphone | resilient pad",side,[rect(x,z,8.6,19.7,1.8,.53),rect(x,z,8.45,19.4,1.75,1.1)],rubber)
    rings=[]
    for dz,w,depth,centre in [(-8,2.5,2.6,2.6),(-7.5,3.3,2.9,2.8),(-5.9,3.2,2.9,3.0),(-2.8,2.4,1.85,3.1),
                              (.8,2.35,1.75,3.1),(3.9,3.0,2.2,2.85),(6,3.65,2.6,2.75),(7.5,3.3,2.4,2.75),(8.5,2.9,2.0,2.9)]:
        rings.append([(x+w*math.copysign(abs(math.cos(i*math.tau/48))**.65,math.cos(i*math.tau/48)),
                       z+dz,centre+depth*math.copysign(abs(math.sin(i*math.tau/48))**.70,math.sin(i*math.tau/48))) for i in range(48)])
    wrap("Interphone | moulded handpiece",side,rings,dark,True,True)
    for j in range(3):
        wrap("Interphone | earpiece slot",side,[rect(x,z+5.8+j*.48,3.85,.24,.12,5.05),rect(x,z+5.8+j*.48,3.85,.24,.12,5.25)],rubber)
    for dz in (-7,6):
        for dx in (-3.8,3.8):
            wrap("Interphone | retaining spring",side,[rect(x+dx,z+dz,1.65,2.8,.36,.45),rect(x+dx*.91,z+dz,1.6,2.65,.38,3.45)],steel)
    for dx in (-4.5,4.5):
        for dz in (-10,10):button("Interphone | countersunk stud",side,x+dx,z+dz,.35,.55,edge)
    button("Interphone | wall feedthrough",side,x+11,z-8,1.36,.04,edge)
    knots=[(x,z-7.9,2.5),(x+.2,z-10.1,3),(x+1,z-12.1,3)]
    for i in range(161):
        t=i/160;a=math.tau*10*t;knots.append((x+1+8*t,z-12.1-4*math.sin(math.pi*t)+.43*math.sin(a),2.59+.41*math.cos(a)))
    knots.extend([(x+10.25,z-11.5,2.4),(x+11,z-9.4,1.8),(x+11,z-8,.32)])
    cable("Interphone | coiled cable and return",side,knots,rubber,.18)

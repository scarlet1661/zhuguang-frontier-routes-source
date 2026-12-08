"""Usage on the K-01's moving leaves, foot controls and tailored seat. Hull dimensions in cm."""
import math

import bpy
import numpy as np


class Atlas:
    """RGB is polish, rubber transfer, and finish cut by sliding contact."""
    def __init__(self, name, bounds, axes, density=6):
        self.name, self.bounds, self.axes = name, bounds, axes
        x0, y0, x1, y1 = bounds
        self.w, self.h = round((x1-x0)*density), round((y1-y0)*density)
        self.d = density
        self.map = np.zeros((self.h, self.w, 3), np.float32)

    def mark(self, channel, point, length, width, angle, strength, bend=0):
        # Antialiased tapered stroke. A local bounding window keeps a tiny scratch cheap.
        px, py = point
        a = math.radians(angle)
        c, s = math.cos(a), math.sin(a)
        x0,y0,_,_ = self.bounds
        dx = abs(c)*length + abs(s)*(width+abs(bend)) + 1
        dy = abs(s)*length + abs(c)*(width+abs(bend)) + 1
        l = max(0, int((px-dx-x0)*self.d))
        r = min(self.w, math.ceil((px+dx-x0)*self.d))
        b = max(0, int((py-dy-y0)*self.d))
        t = min(self.h, math.ceil((py+dy-y0)*self.d))
        if l>=r or b>=t:
            return
        x = (np.arange(l,r)[None,:]+.5)/self.d + x0-px
        y = (np.arange(b,t)[:,None]+.5)/self.d + y0-py
        along = (x*c+y*s)/length
        across = (-x*s+y*c-bend*(1-along*along))/width
        stroke = np.clip(1-along*along-across*across, 0, 1)*strength
        target = self.map[b:t,l:r,channel]
        np.maximum(target, stroke, out=target)

    def image(self, rng):
        # Break up strokes along individual grains without adding dirt beyond the contact zone.
        h,w=self.map.shape[:2]
        self.map *= rng.uniform(.66,1,(h,w,1)).astype(np.float32)
        rgba=np.ones((h,w,4),np.float32)
        rgba[:,:,:3]=np.clip(self.map,0,1)
        return packed_image(self.name,rgba)


def packed_image(name,pixels):
    h,w=pixels.shape[:2]
    image=bpy.data.images.new(name,width=w,height=h,alpha=True)
    image.colorspace_settings.name='Non-Color'
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image


def coordinates(obj,name,axes,rect):
    """Store rest-pose hull projections on the source mesh, including moving door leaves."""
    mesh=obj.data
    old_active=mesh.uv_layers.active_index
    uv=mesh.uv_layers.get(name) or mesh.uv_layers.new(name=name)
    verts=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',verts)
    world=np.array(obj.matrix_world)
    pos=verts.reshape(-1,3)@world[:3,:3].T+world[:3,3]
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',ids)
    x,y,u,v=rect
    value=(pos[ids][:,axes]-[x,y])/[u-x,v-y]
    uv.uv.foreach_set('vector',np.ascontiguousarray(value,dtype=np.float32).ravel())
    if old_active>=0:
        mesh.uv_layers.active_index=old_active


def mix_socket(tree, target, amount, color):
    mix=tree.nodes.new('ShaderNodeMixRGB')
    if target.is_linked:
        tree.links.new(target.links[0].from_socket,mix.inputs[1])
    else:
        base=target.default_value
        mix.inputs[1].default_value=(base,base,base,1) if isinstance(base,float) else base
    mix.inputs[2].default_value=(*color,1)
    tree.links.new(amount,mix.inputs[0])
    tree.links.new(mix.outputs[0],target)


def image_node(tree,image,uv_name):
    uv=tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map=uv_name
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=image
    tree.links.new(uv.outputs['UV'],tex.inputs[0])
    return tex


def finish(base,atlas,photo,colors):
    new=base.copy()
    new.name='K01 in service | '+atlas.name+' '+base.name.split(' | ')[-1]
    tree=new.node_tree
    shader=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
    tex=image_node(tree,photo,atlas.name)
    tex.extension='CLIP'
    split=tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(tex.outputs[0],split.inputs['Color'])
    for channel,(tint,roughness) in enumerate(colors):
        mix_socket(tree,shader.inputs['Base Color'],split.outputs[channel],tint)
        mix_socket(tree,shader.inputs['Roughness'],split.outputs[channel],(roughness,)*3)
    return new


def tread_marks(atlas,rng,x,y,angle,length=11):
    atlas.mark(0,(x,y), length*1.45,5.8,angle,.64)
    rad=math.radians(angle)
    # A sole twists and withdraws. Isolated interrupted ribs, not a stamped shoe print.
    for j in range(10):
        a=rng.uniform(-length*.74,length*.74)
        b=rng.uniform(-4.0,4.0)
        p=(x+a*math.cos(rad)-b*math.sin(rad),y+a*math.sin(rad)+b*math.cos(rad))
        atlas.mark(1,p,rng.uniform(1.2,4.2),rng.uniform(.25,.82),angle+rng.uniform(-9,9),
                   rng.uniform(.25,.82),rng.uniform(-.52,.52))


def door_surfaces(rng):
    door=Atlas('Sliding leaves',(-92,0,92,249),(1,2))
    for y,z,angle,length in ((-32,21,13,10),(21,17,-18,8),(48,24,-6,7),(-11,30,23,5)):
        tread_marks(door,rng,y,z,angle,length)
    for y,z,angle in ((-36,26,21),(-30,14,6),(27,20,-15),(45,20,-18),(-10,32,29)):
        for j in range(9):
            door.mark(2,(y+rng.uniform(-4,4),z+rng.uniform(-2.4,2.4)),
                      rng.uniform(1.3,6.6),rng.uniform(.12,.34),angle+rng.uniform(-4,4),
                      rng.uniform(.40,.95),rng.uniform(-.28,.28))
    for sign in (-1,1):
        # The glove sweeps onto the pocket from the meeting stile.
        door.mark(0,(sign*20.6,117),9.3,4.2,sign*77,.94)
        door.mark(0,(sign*25.2,116.5),6.9,2.8,sign*84,.77)
        for j in range(8):
            door.mark(2,(sign*rng.uniform(21.9,24.1),rng.uniform(112.3,121.3)),
                      rng.uniform(.45,1.7),.13,sign*rng.uniform(54,85),rng.uniform(.35,.64))
    return door


def floor_surfaces(rng):
    atlas=Atlas('Entry tread', (436,-93,604,93),(0,1))
    for x,y,angle,length in ((451,-14,8,12),(461,18,23,13),(482,-17,-7,14),
                             (516,21,20,13),(555,-13,-10,12),(582,12,28,14)):
        tread_marks(atlas,rng,x,y,angle,length)
    # Parallel burnishing only on the guide flanks swept by the moving leaves.
    for x in (438.80,439.37,441.61,442.16):
        for j in range(22):
            atlas.mark(2,(x+rng.uniform(-.1,.1),rng.uniform(-83,83)),rng.uniform(4,16),
                       rng.uniform(.12,.31),90,.88)
    return atlas


def heel_surfaces(rng):
    atlas=Atlas('Pilot heel cups',(774,-50,846,50),(0,1),8)
    for sign in (-1,1):
        x,y=796+sign,sign*25
        atlas.mark(0,(x,y),15,7.8,sign*6,.98)
        for j in range(33):
            atlas.mark(2,(x+rng.uniform(-9,9),y+rng.uniform(-5.6,5.6)),rng.uniform(.7,4.7),
                       rng.uniform(.12,.39),sign*6+rng.uniform(-8,8),rng.uniform(.3,.85))
        for j in range(8):
            atlas.mark(0,(x+rng.uniform(-9,9),y+rng.uniform(-6,6)),rng.uniform(4.5,7),
                       rng.uniform(.5,1.5),rng.uniform(-18,18),.87)
    return atlas


def woven_surface(material):
    """A blue-grey twill. Floats follow the cut of the cloth rather than world-space noise."""
    size=512
    row,col=np.mgrid[:size,:size]
    warp=col/size*32
    weft=row/size*32
    u,v=warp%1-.5,weft%1-.5
    warp_over=((warp.astype(int)-weft.astype(int))%4)<2
    ridge=np.where(warp_over,np.cos(u*math.pi)**1.45,np.cos(v*math.pi)**1.45)
    filament=np.where(warp_over,np.sin((warp*5+weft*.25)*math.tau),
                      np.sin((weft*6+warp*.25)*math.tau))
    grey=np.clip(.25+.49*ridge+.064*filament+.065*warp_over,0,1)
    pixels=np.ones((size,size,4),np.float32)
    pixels[:,:,:3]=grey[:,:,None]
    weave=packed_image('K01 upholstery | yarn crossing, 32 repeats',pixels)
    tree=material.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    tex=image_node(tree,weave,'Tailor grain')
    ramp=tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.014,.027,.030,1)
    ramp.color_ramp.elements[1].color=(.115,.151,.148,1)
    tree.links.new(tex.outputs['Color'],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.035
    bump.inputs['Strength'].default_value=.36
    tree.links.new(tex.outputs['Color'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    bs.inputs['Sheen Weight'].default_value=.40
    return bs


def build(scene=None):
    scene=scene or bpy.context.scene
    rng=np.random.default_rng(2909)
    door=door_surfaces(rng)
    floor=floor_surfaces(rng)
    heel=heel_surfaces(rng)
    mats=bpy.data.materials
    steel=(((.29,.28,.244),.33),((.032,.039,.037),.63),((.44,.42,.37),.30))
    paint=(((.18,.205,.177),.34),((.065,.073,.061),.58),((.255,.242,.194),.40))
    rubber=(((.079,.080,.073),.41),((.030,.031,.027),.67),((.12,.117,.093),.56))

    def apply(atlas,items):
        image=atlas.image(rng)
        cache={}
        for obj,base,parameters,face_filter in items:
            key=(base.name,parameters)
            if key not in cache:
                cache[key]=finish(base,atlas,image,parameters)
            coordinates(obj,atlas.name,atlas.axes,atlas.bounds)
            if face_filter is None:
                idx=obj.data.materials.find(base.name)
                if idx<0:
                    raise ValueError((obj.name,base.name))
                obj.data.materials[idx]=cache[key]
            else:
                original=obj.data.materials.find(base.name)
                faces=[p for p in obj.data.polygons if p.material_index==original and face_filter(obj,p)]
                if not faces:
                    raise ValueError(('empty material face set', obj.name,base.name))
                obj.data.materials.append(cache[key])
                for face in faces:
                    face.material_index=len(obj.data.materials)-1

    leaves=[obj for obj in scene.objects if obj.get('source_part') in ('part_01075','part_01081')]
    apply(door,[(obj,mats[name],params,None) for obj in leaves for name,params in (
        ('E2 | bead blasted alloy',steel),('Cabin | warm grey glass-reinforced trim',paint))])
    sill=bpy.data.objects['Cockpit sill | rolled guide and flush approach']
    tread=bpy.data.objects['Entry frame and tread | batch_003_part_00739']
    apply(floor,[(sill,mats['E2 | bead blasted alloy'],steel,None),
                 (tread,mats['Cabin | charcoal anodised rail'],
                  (((.097,.104,.092),.44),((.018,.021,.019),.65),((.20,.208,.186),.38)),None)])
    rack=bpy.data.objects['Reference rack, pedal shaft and side stations']
    def cup_region(obj,p):
        x,y,z=obj.matrix_world@p.center
        return 777<x<820 and 1<abs(y)<48.5 and 35<z<42
    apply(heel,[(rack,mats['rubber'],rubber,cup_region)]+[
        (o,mats['Retainer | hard satin edge'],steel,None) for o in scene.objects
        if o.name.startswith('Heel trough | pressed stainless perimeter')])

    base=mats['Seat | blue graphite aviation twill']
    seat=base.copy()
    seat.name='K01 in service | cut graphite twill'
    woven_surface(seat)
    pressure=(((.057,.090,.091),.59),((.049,.065,.066),.82),((.116,.149,.139),.68))
    for reclined in (False,True):
        atlas=(Atlas('Seat pan pressure',(686,-40,760,40),(0,1),7) if not reclined else
               Atlas('Seat back pressure',(-40,61,40,183),(1,2),7))
        if reclined:
            for y,z,length,width,angle in ((-14,88,15,7,70),(12,89,13,7,-77),(-14,123,15,6,67),
                                          (14,123,15,6,-70),(0,163,12,7,4)):
                atlas.mark(0,(y,z),length,width,angle,.65)
        else:
            for y in (-12,13):
                atlas.mark(0,(727,y),24,8.8,3,.79)
        image=atlas.image(rng)
        final=finish(seat,atlas,image,pressure)
        for obj in scene.objects:
            if obj.type!='MESH' or base not in obj.data.materials[:]:
                continue
            is_pan=obj.name.startswith('Seat pan |') or obj.name=='part_00063'
            if is_pan==reclined:
                continue
            coordinates(obj,'Tailor grain',atlas.axes,(0,0,4.65,4.65))
            coordinates(obj,atlas.name,atlas.axes,atlas.bounds)
            obj.data.materials[obj.data.materials.find(base.name)]=final
    return [door.name,floor.name,heel.name,'Seat pan pressure','Seat back pressure']

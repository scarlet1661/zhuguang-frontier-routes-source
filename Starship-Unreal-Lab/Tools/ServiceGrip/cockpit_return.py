"""Fair the habitat-side fixed cockpit jambs into the recessed header, in ship centimetres."""
import hashlib
import json
import math
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
evidence = lab/'Automation/Evidence'
seat_crown = '--seat-crown' in sys.argv
out = evidence/('CockpitReturn733r1' if seat_crown else 'CockpitReturn733')
baseline = evidence/'K01Frames730'
anchor = 'part_01041'
owner = 'batch_005_'+anchor


def write(name, data):
    (out/name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf8'))


def blend(t):
    t = min(1.0, max(0.0,t))
    return t*t*(3-2*t)


def source_projection(stock, front, rear, base, parts):
    """Identify the closest fixed surfaces at both photographed jamb tips."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from ship_frames import original
    def tree(obj, origin):
        mesh = obj.data
        mesh.calc_loop_triangles()
        positions = [(origin[0]+100*v.co.x, origin[1]-100*v.co.y, origin[2]+100*v.co.z)
                     for v in mesh.vertices]
        return BVHTree.FromPolygons(positions,[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)

    geom = {anchor:tree(stock,base),'front_return':tree(front,base),'rear_return':tree(rear,base)}
    for key in ('part_01003','part_01006','part_01018','part_01025','part_01028','part_01040',
                'part_00997','part_01000','part_01019','part_01022'):
        info = parts[key]
        obj = original(info)
        geom[key] = tree(obj, info['origin'])
        mesh = obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(mesh)

    eye = Vector((0,15,160))
    forward = (Vector((430,0,142))-eye).normalized()
    right = Vector((0,0,1)).cross(forward).normalized()
    up = forward.cross(right)
    focal = 640/math.tan(math.radians(38))
    # Keep the same sample centres as the released wide observer, at 1280x720.
    samples = [(446,y) for y in (149,158,168,180,199,232)]
    samples += [(832,y) for y in (149,158,168,180,199,232)]
    samples.extend([(635,146),(635,154),(580,148),(470,148)])
    def cast():
        result = []
        for x,y in samples:
            ray = (forward+(x+.5-640)/focal*right+(360-y-.5)/focal*up).normalized()
            hits = []
            for key,bvh in geom.items():
                p,_,_,dist = bvh.ray_cast(eye,ray,1000)
                if p is not None:
                    hits.append((dist,key,[round(e,3) for e in p]))
            if hits:
                _,key,p = min(hits)
                result.append(dict(pixel=[x,y],surface=key,shipCm=p))
        return result
    before = cast()
    def updated_front():
        geom['front_return'] = tree(front,base)
        return cast()
    return before,updated_front


def shape_front(obj,origin):
    """Re-cut the released nine folded edges. The rear and original header remain separate."""
    from mathutils import Vector
    mesh = obj.data
    half,height = 90.02,250.02
    post_x,head_x = 400.32,407.22
    ox,oy,oz = origin
    section=[(0,0,.22,2.05),(.26,.65,-.03,-.03),(1.15,1.45,-.03,-.03),
             (1.48,1.94,.07,.07),(2.70,2.80,.07,.07),(2.84,2.98,0,0),
             (7.63,7.76,0,0),(7.87,8.04,.16,.16),(7.87,8.04,.5,.5)]
    assert len(mesh.vertices)==9*26
    uv=mesh.uv_layers.active
    assert uv
    expected=[]
    lower=[]
    for j,(w0,w1,d0,d1) in enumerate(section):
        for k in range(26):
            idx=26*j+k
            q=k if k<13 else 25-k
            sign=1 if k<13 else -1
            vert=mesh.vertices[idx]
            if q<=2:
                lower.append((idx,vert.co.copy()))
                continue
            if q==3:
                side,z,d=half+w0,212.0,d0
            elif q<=8:
                theta=(q-4)*math.pi/8
                side=half-.03+(.03+w1)*math.cos(theta)
                z=height-.03+(.03+w1)*math.sin(theta)
                d=d1
            else:
                distance=(3.5,9,15.5,22)[q-9]
                side,z,d=half-distance,height+w1,d1
            # Follow the actual jamb plane around the bend, then ease into the
            # recessed lintel over the last 22 cm of its span at either end.
            x=post_x+(head_x-post_x)*blend((half-side)/22)
            if seat_crown:
                # The top of a fixed jamb ends at 250 cm. Above it the outer
                # fold can roll directly onto the head web, all the way to
                # the original crown plane, instead of lifting the two tips.
                x+=(head_x-x)*blend((z-height+.03)/6.8)
            if j==8:
                # Fold the outside flange back to its supporting wall above the light.
                d+=max(0,407.68-(x+d))*blend((z-212)/(height-212))
            x+=d
            assert side>=90-.035 or z>=250-.035
            vert.co=((x-ox)/100,(oy-sign*side)/100,(z-oz)/100)
            if j in (0,2,5,8) and q in (4,6,8,10,12):
                expected.append([round(x,4),round(sign*side,4),round(z,4)])
    mesh.update()
    for idx,point in lower:
        assert (mesh.vertices[idx].co-point).length==0
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(v.y,v.z)
    # Smooth along the bends of each strip, keeping the formed edges between
    # adjacent strips sharp. The lower E2 seams retain their original normals.
    sums={}
    polygons=[]
    for p in mesh.polygons:
        band=min(v//26 for v in p.vertices)
        polygons.append((p,band))
        for idx in p.vertices:
            key=(idx,band)
            sums[key]=sums.get(key,Vector((0,0,0)))+p.normal
    normals=[None]*len(mesh.loops)
    for p,band in polygons:
        p.use_smooth=True
        for loop in p.loop_indices:
            idx=mesh.loops[loop].vertex_index
            z=oz+100*mesh.vertices[idx].co.z
            n=sums[(idx,band)].normalized() if z>213 else p.normal
            normals[loop]=tuple(n)
    mesh.normals_split_custom_set(normals)
    return expected


def generate():
    import bpy
    sys.path.insert(0,str(Path(__file__).parent))
    from ship_frames import parts
    base=parts[anchor]['origin']
    source=baseline/'cockpit.blend'
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    objs=list(bpy.context.scene.objects)
    stock=next(o for o in objs if not o.name.startswith('cockpit formed return'))
    skins=sorted((o for o in objs if o!=stock),key=lambda o:min(v.co.x for v in o.data.vertices))
    assert len(skins)==2
    front,rear=skins
    def unchanged(obj):
        mesh=obj.data
        return hashlib.sha256(repr(([tuple(v.co) for v in mesh.vertices],
                                    [(tuple(p.vertices),p.material_index) for p in mesh.polygons],
                                    [tuple(v.uv) for uv in mesh.uv_layers for v in uv.data],
                                    [m.name for m in mesh.materials],
                                    [tuple(n.vector) for n in mesh.corner_normals])).encode()).hexdigest()
    protected={o.name:unchanged(o) for o in (stock,rear)}
    before,after=source_projection(stock,front,rear,base,parts)
    witness=shape_front(front,base)
    after_rays=after()
    write('pixel-sources.json',dict(eyeCm=[0,15,160],targetCm=[430,0,142],fov=76,
                                   scope='fixed frame surfaces; projected double-sided triangles',
                                   before=before,after=after_rays))
    assert protected=={o.name:unchanged(o) for o in (stock,rear)}
    bpy.context.view_layer.objects.active=stock
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_CockpitFold.blend'))
    bpy.ops.object.join()
    stock.name=owner
    stock.data.calc_loop_triangles()
    triangles=len(stock.data.loop_triangles)
    slots=[m.name for m in stock.data.materials]
    bpy.ops.export_scene.fbx(filepath=str(out/(owner+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        mesh_smooth_type='OFF',bake_anim=False)
    write('profiles.json',[dict(name=owner,slots=slots,triangles=triangles)])
    write('design.json',dict(sourceBlendSha256=hashlib.sha256(source.read_bytes()).hexdigest(),source='MAIN730 E2',
                             fixedMesh=owner,originCm=base,cornerInspectPoints=witness,
                             protectedStockAndRear=protected,crownRunCm=22,pocketDepthDifferenceCm=6.9,
                             seatedCrownRiseCm=6.8 if seat_crown else 0,
                             clearWidthCm=180.04,headerUndersideZCm=250.02,installed=False))
    print('Fixed frame sample',triangles,slots,[(r['pixel'],r['surface']) for r in before])


def capture():
    sys.path.insert(0,str(Path(__file__).parent))
    from flush_capture import game,observe_stop_request
    observe_stop_request()
    prior=evidence/'K01DoorOverview732'
    record=game.read(prior/'observer/build.json')
    exe=prior/'observer'/record['binary']
    assert record['hostRestored'] and game.digest(exe)==record['sha256']
    dest=out/'after'
    if not (dest/'captures.json').exists():
        game.capture('Doorways730',binary=exe,folder=dest,base_version=731,bundle_dir=out/'bundle',
                     seed=prior/'shipping-720/crew-seed.json',fixed_step=True,height=720)
    a=game.read(prior/'shipping-720/captures.json')
    b=game.read(dest/'captures.json')
    assert a['samples']==b['samples'] and a['clientSha256']==b['clientSha256']
    assert a['images']['cockpit.png']!=b['images']['cockpit.png']


if __name__=='__main__':
    if '--capture' in sys.argv:
        capture()
    else:
        generate()


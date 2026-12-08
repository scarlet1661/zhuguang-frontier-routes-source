"""Two inspection angles; each also isolates the newly shaped ring and cowl faces."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
OUT=LAB/'Automation/Evidence/K01Nozzle832/review'
GUIDES=LAB/'Automation/Evidence/K01HullShellStudy/zone-plan-main831/multiview'
sys.path.insert(0,str(GUIDES))


def render():
    import bpy
    import numpy as np
    from mathutils import Vector
    from render_geometry import geometry, fbx, tri_data

    rows,parts,pivots,_=geometry()
    specs=json.loads((HERE/'model/manifest.json').read_bytes())['parts']
    previous=parts.copy()
    for key,spec in specs.items():
        path=HERE/'model'/spec['fbx']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==spec['sha256']
        parts.update(fbx.batch_models(path,{key}))
        if 'pivot' in spec:
            pivots[key]=spec['pivot']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    tone={}
    def material(value):
        if value not in tone:
            mat=bpy.data.materials.new('Clay '+str(value))
            mat.use_nodes=True
            p=mat.node_tree.nodes.get('Principled BSDF')
            p.inputs['Base Color'].default_value=(value,value,value,1)
            p.inputs['Roughness'].default_value=.56
            tone[value]=mat
        return tone[value]
    def tri_keys(obj,indices):
        return [tuple(np.rint(row.flatten()*100000).astype(np.int64)) for row in obj['V'][indices]]
    changed_counts={}
    for key,obj in parts.items():
        origin=pivots.get(key,rows.get(key,{}).get('origin',[0,0,0]))
        v=obj['V']+np.asarray(origin)*[.01,-.01,.01]
        f,ci=tri_data(obj)
        slotids=np.repeat(obj['mat'],obj['sizes']-2)
        delta=np.zeros(len(f),dtype=bool)
        if key in specs:
            if key in ('part_02475','part_02476'):
                delta[:]=True
            else:
                lhs=previous[key]
                old_faces=set(tri_keys(lhs,tri_data(lhs)[0]))
                delta=np.array([t not in old_faces for t in tri_keys(obj,f)])
            changed_counts[key]=int(delta.sum())
        for new,mask in ((True,delta),(False,~delta)):
            if not mask.any():
                continue
            m=bpy.data.meshes.new(key)
            m.from_pydata(v.tolist(),[],f[mask].tolist())
            m.update()
            for slot in obj['slots']:
                dark=any(k in slot.lower() for k in ('graphite','seal','ventwell','plenum','dark','gap'))
                silver=any(k in slot.lower() for k in ('silver','steel','alloy'))
                m.materials.append(material(.13 if dark else .44 if silver else .36))
            m.polygons.foreach_set('material_index',slotids[mask].astype(np.int32))
            if obj['N'] is not None:
                m.polygons.foreach_set('use_smooth',np.ones(int(mask.sum()),dtype=bool))
                m.normals_split_custom_set(obj['N'][ci[mask]].reshape(-1,3).tolist())
            ob=bpy.data.objects.new(key,m)
            scene.collection.objects.link(ob)
            ob['new_geometry']=new
    assert min(changed_counts.values())>0,changed_counts
    aim=Vector((-10,-2.35,1.0))
    for loc,power,size in [((-12,-16,13),7500,10),((-22,4,6),5700,8),((2,5,15),8500,9),((-8,-3,-7),1100,7)]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy,data.size=power,size
        lamp=bpy.data.objects.new('Softbox',data)
        scene.collection.objects.link(lamp)
        lamp.location=loc
        lamp.rotation_euler=(aim-lamp.location).to_track_quat('-Z','Y').to_euler()
    scene.world=bpy.data.worlds.new('Neutral')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.105,.113,.12,1)
    bg.inputs[1].default_value=.65
    camera=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Aft assembly'))
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera.data.type='ORTHO'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=920,640,100
    OUT.mkdir(exist_ok=True,parents=True)
    for name,pt,direction,width in [('side',(-10.8,-4.60,1.16),(.20,-1,.16),6.1),
                                    ('rear',(-11.45,-4.15,1.10),(-1,-.79,.34),7.2)]:
        target=Vector(pt)
        camera.location=target+Vector(direction).normalized()*35
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=width
        for isolated in (False,True):
            for ob in scene.objects:
                if ob.type=='MESH':
                    ob.hide_render=isolated and not ob['new_geometry']
            scene.render.filepath=str(OUT/f"clay-{name}-{'parts' if isolated else 'assembly'}.png")
            bpy.ops.render.render(write_still=True)
    (OUT/'clay-source.json').write_text(json.dumps(dict(modelHashes={k:s['sha256'] for k,s in specs.items()},
                                                        isolatedTriangles=changed_counts),indent=2),encoding='utf8')


if __name__=='__main__':
    if '--plate' in sys.argv:
        sys.path.insert(0,str(HERE))
        from review import board,picture
        tiles=[]
        for key,label in [('side','登船侧'),('rear','尾斜')]:
            for state,text in [('assembly','装配'),('parts','银圈与罩壳改面')]:
                tiles.append((label+'   ·   '+text,picture(OUT/f'clay-{key}-{state}.png')))
        board('two-angle-clay.jpg',tiles,655,456,2)
    else:
        render()

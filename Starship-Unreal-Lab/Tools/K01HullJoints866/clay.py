"""Three clay views of the static exterior joints on the two exported hull skins."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey

def main(assembly=None, output=None, *, views=None, solid=False):
    out=output or survey.LAB/'Automation/Evidence'/HERE.name/'review'
    parts,positions=assembly or survey.assembly(HERE.name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    mats=[]
    for name,value in [('sheet',.43),('paint',.33),('return',.17),('rubber',.08)]:
        m=bpy.data.materials.new(name);m.use_nodes=True
        sh=m.node_tree.nodes.get('Principled BSDF')
        sh.inputs['Base Color'].default_value=(value,value,value,1);sh.inputs['Roughness'].default_value=.60
        mats.append(m)
    for key,raw in parts.items():
        idx=survey.fbx.triangles(raw)
        v=raw['V']+np.array(positions[key])*[.01,-.01,.01]
        mesh=bpy.data.meshes.new(key);mesh.from_pydata(v.tolist(),[],raw['corners'][idx].tolist());mesh.update()
        obj=bpy.data.objects.new(key,mesh);scene.collection.objects.link(obj)
        for m in mats:mesh.materials.append(m)
        mapping=[3 if any(s in mat for s in ('Seal','Plenum','VentWell')) else 2 if any(s in mat for s in ('Graphite','Slate','Dark','mat_0237')) else 1 if 'Sage' in mat else 0 for mat in raw['slots']]
        if not solid:mesh.polygons.foreach_set('material_index',np.array(mapping,dtype=np.int32)[np.repeat(raw['mat'],raw['sizes']-2)])
        if raw.get('N') is not None:
            mesh.polygons.foreach_set('use_smooth',np.ones(len(idx),dtype=bool))
            mesh.normals_split_custom_set(raw['N'][idx].reshape(-1,3))
    scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.18,.19,1)
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(cam);scene.camera=cam
    cam.data.type='ORTHO'
    lights=[]
    for power,size,offset in [(3400,8,(1,-9,11)),(2400,7,(-6,9,8)),(1000,6,(8,3,5))]:
        b=bpy.data.lights.new('Softbox','AREA');b.energy=power;b.shape='DISK';b.size=size
        ob=bpy.data.objects.new('Softbox',b);scene.collection.objects.link(ob);lights.append((ob,Vector(offset)))
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=800,478,100
    for name,aim,direction,width in views or [('aft',(-9.4,-3.2,2.3),(-1,-.78,.64),8.6),
                                      ('fore',(6.50,-3.1,1.41),(.42,-.97,.29),7.6),
                                      ('roof',(3.58,-2.2,3.1),(.45,-.88,.43),8.2)]:
        at=Vector(aim);cam.location=at+Vector(direction).normalized()*26.
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=width
        for light,v in lights:
            light.location=at+v;light.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(out/('clay-'+name+'.png'));bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    main()

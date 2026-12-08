"""Whole editable cockpit in grey, from the original display-scene optics, on CPU."""
from pathlib import Path
import json,math
import sys
import bpy
from mathutils import Matrix,Vector


args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve();out.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
cameras=json.loads((Path(scene['k01_source_root'])/'day/cameras.json').read_text(encoding='utf8'))
for obj in scene.objects:
    if obj.name.startswith(('Transparency | front laminated pane','Side transparency | laminate')):
        obj.hide_render=True
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1
scene.cycles.use_denoising=True;scene.render.resolution_x=1024;scene.render.resolution_y=576
scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=0;scene.view_settings.gamma=1
mat=bpy.data.materials.new('Inspection clay | CPU');mat.use_nodes=True
nodes=mat.node_tree.nodes;links=mat.node_tree.links;nodes.clear()
geom=nodes.new('ShaderNodeNewGeometry')
diff=nodes.new('ShaderNodeVectorMath');diff.operation='DOT_PRODUCT'
links.new(geom.outputs['Normal'],diff.inputs[0]);diff.inputs[1].default_value=(-.52,-.34,.78)
tone=nodes.new('ShaderNodeMath');tone.operation='MULTIPLY_ADD'
links.new(diff.outputs['Value'],tone.inputs[0]);tone.inputs[1].default_value=.29;tone.inputs[2].default_value=.40
ao=nodes.new('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=3
shaded=nodes.new('ShaderNodeMath');shaded.operation='MULTIPLY'
links.new(tone.outputs[0],shaded.inputs[0]);links.new(ao.outputs['AO'],shaded.inputs[1])
emit=nodes.new('ShaderNodeEmission');links.new(shaded.outputs[0],emit.inputs[0])
surface=nodes.new('ShaderNodeOutputMaterial');links.new(emit.outputs[0],surface.inputs['Surface'])
bpy.context.view_layer.material_override=mat
data=bpy.data.cameras.new('Inspection original optics');camera=bpy.data.objects.new('Inspection original camera',data)
scene.collection.objects.link(camera);scene.camera=camera;data.sensor_fit='HORIZONTAL';data.clip_start=.05;data.clip_end=1500
for name in (args[1:] or ['pilot-workspace','over-shoulder','seat-rear-quarter']):
    if name=='seat-rear-quarter':
        camera.location=(550,-59,144);target=Vector((692,0,98))
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
        data.angle=math.radians(98)
    else:
        info=cameras[name];camera.matrix_world=Matrix(info['matrix']);data.angle=math.radians(info['horizontalFov'])
    for phase in ('before','after'):
        for group in bpy.data.collections:
            if group.name.startswith('R7 |'):group.hide_render=(phase=='before')
        scene.render.filepath=str(out/f'{name}-{phase}.png')
        bpy.ops.render.render(write_still=True)

"""Ray-identify material under the reported Shipping highlights in three original cameras."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

out=Path(sys.argv[-1])
root=Path(bpy.context.scene['k01_source_root']); cameras=json.loads((root/'day/cameras.json').read_bytes())
bindings=json.loads((out/'native-surface-bindings.json').read_bytes())
for ob in bpy.context.scene.objects:
    if ob.hide_render or not ob.visible_camera:ob.hide_set(True)
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
rows=[]
for camera,pts in [('heels',[(300,610),(300,650),(960,650),(290,225),(264,247),(300,277),(290,355),(300,382),(272,483)]),
                   ('pilot-workspace',[(640,174),(640,166),(615,174),(580,177),(490,187)]),
                   ('over-shoulder',[(170,516),(340,544),(500,560),(545,580),(165,645),(465,548),(473,548),(480,548),(490,548)])]:
    cam=cameras[camera];world=np.asarray(cam['matrix']);eye=Vector(cam['eye'])
    tan=np.tan(np.radians(cam['horizontalFov'])/2)
    for x,y in pts:
        ray=Vector(world[:3,:3]@np.array([((x+.5)/640-1)*tan,(1-(y+.5)/360)*tan*720/1280,-1.])).normalized()
        hit,pt,n,idx,o,_=bpy.context.scene.ray_cast(deps,eye,ray)
        evaluated=o.evaluated_get(deps);mesh=evaluated.data
        mat=evaluated.material_slots[mesh.polygons[idx].material_index].material
        principal=next(i for i in mat.node_tree.nodes if i.type=='BSDF_PRINCIPLED')
        keys=['Metallic','Roughness','IOR','Specular IOR Level','Coat Weight','Sheen Weight']+[s.name for s in principal.inputs if 'Anisotrop' in s.name and s.type=='VALUE']
        values={k:{'default':principal.inputs[k].default_value,'linked':principal.inputs[k].is_linked} for k in keys}
        record={'camera':camera,'pixel':[x,y],'object':o.name,'material':mat.name,'BRDF':values,'pointCm':list(pt),
                'normal':list(n),'boundMaps':bindings.get(mat.name)}
        if mat.name.startswith('K01 upholstery |'):
            mesh.calc_loop_triangles()
            lp=np.array(o.matrix_world.inverted() @ pt)
            for tri in mesh.loop_triangles:
                if tri.polygon_index!=idx:continue
                ids=list(tri.vertices);v=np.array([mesh.vertices[j].co[:] for j in ids])
                uv=np.linalg.lstsq((v[1:]-v[0]).T,lp-v[0],rcond=None)[0];w=np.r_[1-uv.sum(),uv]
                if min(w)<-.002:continue
                record['pressure']={key:float(w@np.array([mesh.attributes[key].data[j].value for j in ids])) for key in ('Cheek return','Compressed nap') if mesh.attributes.get(key)}
                coords=np.array([mesh.uv_layers['Tailored cover cm'].uv[j].vector[:] for j in tri.loops]);u,v=w@coords*(5.1/11.3)
                record['nativeClothUV']=[u%1,(1-v)%1];break
        rows.append(record)
(out/'targeted-material-spots.json').write_text(json.dumps(rows,indent=1),encoding='utf8')
for k in sorted({r['material'] for r in rows}):
    a=[r for r in rows if r['material']==k];print(k,[r['pixel'] for r in a],a[0]['BRDF'])

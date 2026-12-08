"""One read-only native inspection of the two wall receivers identified in MAIN604."""
from pathlib import Path
import json
import os
import unreal as u

L = Path(os.environ['WF605_LAB'])
H = L / 'Automation/Work/Release382Assets'
O = L / 'Automation/Evidence/Cabin605/native-r2'
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
rows = json.loads((O.parent/'inputs.json').read_bytes())['parts']
edit = u.MaterialEditingLibrary
sub = u.get_default_object(u.StaticMeshEditorSubsystem)
meshes, materials = {}, {}
for p in rows:
    m = u.load_asset(p['asset'])
    assert isinstance(m,u.StaticMesh), p['asset']
    sections=[]
    for section in range(m.get_num_sections(0)):
        vs,ix,ns,uv,ts = u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,section)
        sections.append(dict(positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),
                             normals=[[n.x,n.y,n.z] for n in ns],uv0=[[v.x,v.y] for v in uv]))
    slots=[]
    for s in m.static_materials:
        mi=s.material_interface
        assert isinstance(mi,u.MaterialInstanceConstant)
        slots.append(dict(name=str(s.get_editor_property('imported_material_slot_name')),material=mi.get_path_name()))
        if mi.get_path_name() in materials:
            continue
        parent=mi.get_base_material()
        properties={}
        for name,prop in [('baseColor',u.MaterialProperty.MP_BASE_COLOR),('normal',u.MaterialProperty.MP_NORMAL),
                          ('roughness',u.MaterialProperty.MP_ROUGHNESS),('metallic',u.MaterialProperty.MP_METALLIC),
                          ('ao',u.MaterialProperty.MP_AMBIENT_OCCLUSION)]:
            node=edit.get_material_property_input_node(parent,prop)
            entry=dict(node=None if node is None else node.get_class().get_name())
            if isinstance(node,u.MaterialExpressionCustom):
                entry['code']=node.get_editor_property('code')
                entry['description']=node.get_editor_property('description')
            properties[name]=entry
        scalar={str(n):edit.get_material_instance_scalar_parameter_value(mi,n)
                for n in edit.get_scalar_parameter_names(parent)}
        vectors={}
        for n in edit.get_vector_parameter_names(parent):
            v=edit.get_material_instance_vector_parameter_value(mi,n)
            vectors[str(n)]=[v.r,v.g,v.b,v.a]
        textures={str(n):(v.get_path_name() if (v:=edit.get_material_instance_texture_parameter_value(mi,n)) else None)
                  for n in edit.get_texture_parameter_names(parent)}
        materials[mi.get_path_name()]=dict(parent=parent.get_path_name(),inputs=properties,scalars=scalar,vectors=vectors,textures=textures,
                                         twoSided=parent.get_editor_property('two_sided'),blend=str(parent.get_editor_property('blend_mode')))
    settings=sub.get_lod_build_settings(m,0)
    meshes[p['id']]=dict(path=m.get_path_name(),sections=sections,slots=slots,
                        triangles=sum(len(s['indices'])//3 for s in sections),
                        recomputeNormals=settings.recompute_normals,recomputeTangents=settings.recompute_tangents)
(O/'read.json').write_bytes(json.dumps(dict(readCompleted=True,meshes=meshes,materials=materials,
    gpuUsed=False,assetSaved=False,personalSaveAccessed=False),ensure_ascii=False,indent=2).encode('utf-8'))

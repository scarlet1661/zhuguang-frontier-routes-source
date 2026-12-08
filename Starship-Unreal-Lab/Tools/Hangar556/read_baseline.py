"""Read existing assets under NullRHI; never import, save, or change an asset."""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

L = Path(os.environ['WF556_LAB'])
H = L / 'Automation/Work/Release382Assets'
E = L / 'Automation/Evidence/Hangar556/native-baseline-r2'
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
c = json.loads((L / 'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main556.json').read_bytes())
sub = u.get_default_object(u.StaticMeshEditorSubsystem)
edit = u.MaterialEditingLibrary
rows = []
materials = {}

def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()

for item in c['main']['parts'] + c['backup']['parts']:
    mesh = u.load_asset(item['ueAsset'])
    assert isinstance(mesh, u.StaticMesh), item['id']
    sections = []
    for section in range(mesh.get_num_sections(0)):
        vs, ix, ns, uv, tangents = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, section)
        sections.append(dict(
            section=section,
            positions=[[v.x, v.y, v.z] for v in vs],
            indices=list(ix),
            normals=[[v.x, v.y, v.z] for v in ns],
            uv0=[[v.x, v.y] for v in uv],
            tangents=[dict(x=[t.tangent_x.x, t.tangent_x.y, t.tangent_x.z], flip=t.flip_tangent_y) for t in tangents]))
    triangles = sum(len(s['indices']) // 3 for s in sections)
    assert triangles == item['triangles'], (item['id'], triangles, item['triangles'])
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots == item['slots'], (item['id'], slots, item['slots'])
    material_paths = []
    for slot in range(len(slots)):
        m = mesh.get_material(slot)
        assert m is not None, (item['id'], slot)
        key = m.get_path_name()
        material_paths.append(key)
        if key not in materials:
            record = dict(path=key, parent=m.parent.get_path_name())
            record['scalars'] = {p: edit.get_material_instance_scalar_parameter_value(m, p)
                                 for p in ('Metallic', 'Roughness', 'Family', 'Broad', 'Stain', 'Variation', 'Patterned')}
            tint = edit.get_material_instance_vector_parameter_value(m, 'Tint')
            record['tintLinear'] = [tint.r, tint.g, tint.b, tint.a]
            record['textures'] = {}
            for p in edit.get_texture_parameter_names(m):
                texture = edit.get_material_instance_texture_parameter_value(m, p)
                record['textures'][str(p)] = texture.get_path_name() if texture else None
            materials[key] = record
    bounds = mesh.get_bounding_box()
    build = sub.get_lod_build_settings(mesh, 0)
    body = mesh.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    simple = {k: len(agg.get_editor_property(k)) for k in ('box_elems', 'sphere_elems', 'sphyl_elems', 'convex_elems')}
    assert not any(simple.values()), (item['id'], simple)
    rows.append(dict(id=item['id'], asset=item['ueAsset'], triangles=triangles, slots=slots, materials=material_paths,
                     lods=mesh.get_num_lods(), uvChannels=sub.get_num_uv_channels(mesh, 0),
                     boundsLocalCm=dict(min=[bounds.min.x, bounds.min.y, bounds.min.z], max=[bounds.max.x, bounds.max.y, bounds.max.z]),
                     sourceOriginUeCm=item['origin'], geometrySHA256=digest(sections), sections=sections,
                     build=dict(recomputeNormals=build.recompute_normals, recomputeTangents=build.recompute_tangents),
                     collision=dict(simple=simple, traceFlag=str(body.get_editor_property('collision_trace_flag')))))

output = dict(task='MAIN556', passed=True, readOnly=True, nativeLoaded=True, candidateValidated=False,
              gpuVerified=False, source='existing installed assets, isolated copies', parts=rows, materials=materials)
(E / 'baseline.json').write_bytes((json.dumps(output, ensure_ascii=False, indent=2) + '\n').encode('utf8'))
u.log('MAIN556_READ_ONLY_BASELINE: 20 assets; no import, save or gameplay run.')

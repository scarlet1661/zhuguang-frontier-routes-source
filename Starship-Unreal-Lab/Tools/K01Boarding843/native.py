"""Fixed NullRHI native import and fresh-process verification for the two MAIN843 boarding-side meshes."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ['WF_K01_BOARDING843']).resolve()
lab = Path(os.environ['WF_EXTERIOR_LAB']).resolve()
phase = os.environ['WF_EXTERIOR_PHASE']
assert dest.parent in {lab / 'Automation/Evidence' / case / 'assets' for case in ('K01Boarding843','K01Boarding844','K01Boarding845','K01Boarding846','K01Boarding847','K01Boarding848','K01Boarding849','K01Access850','K01Canopy851','K01Brow852','K01Flush853','K01Recess854','K01Retainer855','K01Glazing856','K01Integral857','K01Fold858','K01Seat859','K01Even860','K01Bend861','K01Outer862','K01Heel863','K01Rim864','K01Joints865','K01HullJoints866','K01HullArcs867','K01FoldLines868','K01HardFolds869','K01ShoulderLanding870','K01ShoulderJoint871','K01EngineShell872','K01EngineReturn873','K01CowlBlend874','K01CowlCrease875','K01CowlCrown876','K01CowlInboard877','K01CowlRoot878','K01CowlFillet879','K01CowlCorner880','K01CowlFair881','K01CowlSeam882','K01NoseCheek883','K01NoseJoints884','K01SillClip885','K01SillReturn886','K01RubRail887','K01BeamFoot888','K01JambShoe889','K01JambBlend890','K01RailTurn891','K01RailFace892','K01ForeShoe893','K01ForeShoe894','K01ForeFootShip899','K01ForeFootBay900','K01ForeFootBox902','K01ForeFootYoke903','K01ForeFoot908','K01ForePlate909','K01AnkleSeat910','K01Carrier911','K01Carrier912','K01ForeGear915','K01BellyDoors916','K01DoorBeads917','K01FourGear918','K01Transom920','K01TransomLocks921','K01Port18Study','K01AftPorts924','K01Keel927','K01KeelEdge928','K01AftWell929','K01ServiceLadder930','K01RoofLadder931','K01FlushLadder932','K01LadderRim933','K01LadderRetract934','K01RoofService935','K01VentBay936','K01VentService937','K01VentTrim938','K01VentBead939','K01VentDetail940')}
assert Path(ue.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower() and phase in ('import', 'reopen')
recipe = json.loads((dest / 'recipe.json').read_bytes())
lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()


def package(obj):
    return obj.get_path_name().split('.')[0]


def import_mesh(row):
    opts = ue.FbxImportUI()
    opts.automated_import_should_detect_type = False
    opts.import_as_skeletal = opts.import_materials = opts.import_textures = False
    opts.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    data = opts.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
    data.generate_lightmap_u_vs = data.auto_generate_collision = data.remove_degenerates = False
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    folder, name = row['asset'].rsplit('/', 1)
    task = ue.AssetImportTask()
    task.filename = row['fbx']
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.options = opts
    task.factory = ue.FbxFactory()
    tools.import_asset_tasks([task])
    assert list(task.imported_object_paths) == [row['asset'] + '.' + name], task.imported_object_paths


def check_mesh(name, row):
    if phase == 'import':
        import_mesh(row)
    mesh = lib.load_asset(row['asset'])
    extra_lods = row.get('extraLods',[])
    if phase == 'import' and extra_lods:
        assert row['asset']=='/Game/Wayfarer/Inspection608/Liner/part_02241'
        for i,lod in enumerate(extra_lods,1):
            assert sub.import_lod(mesh,i,lod['fbx']) == i
        for i in range(len(extra_lods)+1):
            settings=sub.get_lod_build_settings(mesh,i)
            settings.recompute_normals=False
            settings.recompute_tangents=True
            settings.use_full_precision_u_vs=True
            sub.set_lod_build_settings(mesh,i,settings)
    assert mesh and mesh.get_num_lods() == 1+len(extra_lods)
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots == row['slots'] and set(slots) == set(row['slotAssets']), (name,slots)
    if phase == 'import':
        for i, slot in enumerate(slots):
            mat = lib.load_asset(row['slotAssets'][slot])
            assert mat, (name,slot)
            mesh.set_material(i, mat)
        mesh.set_editor_property('allow_cpu_access', True)
        if extra_lods:
            assert sub.set_lod_screen_sizes(mesh,row['screenSizes'])
        assert lib.save_loaded_asset(mesh, False)
    bindings = {slot:package(mesh.get_material(i)) for i,slot in enumerate(slots)}
    assert bindings == row['slotAssets'] and mesh.get_editor_property('allow_cpu_access')
    sections = {}
    witnesses = row['orientationWitnessesLocalCm']
    errors = [float('inf')] * len(witnesses)
    for i in range(mesh.get_num_sections(0)):
        slot = slots[sub.get_lod_material_slot(mesh, 0, i)]
        positions, indices, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        sections[slot] = sections.get(slot,0) + len(indices)//3
        coords = [(v.x,v.y,v.z) for v in positions]
        for j, p in enumerate(witnesses):
            error = min(max(abs(x-p[0]), abs(y-p[1]), abs(z-p[2])) for x,y,z in coords)
            errors[j] = min(errors[j], error)
    assert max(errors) < .05, (name, errors, witnesses)
    assert sections == row['sectionTriangles'] and sum(sections.values()) == row['triangles'], (name,sections)
    assert sub.get_simple_collision_count(mesh) == 0 and sub.get_num_uv_channels(mesh, 0) == row['uvChannels'] == 2
    bounds = mesh.get_bounds()
    cen, ext = bounds.origin, bounds.box_extent
    limits = [[cen.x+s*ext.x, cen.y+s*ext.y, cen.z+s*ext.z] for s in (-1,1)]
    assert max(abs(a-b) for end,ref in zip(limits,row['boundsLocalCm']) for a,b in zip(end,ref)) < .2, (name,limits)
    result = dict(asset=package(mesh), slots=slots, bindings=bindings, triangles=sum(sections.values()),
                  sections=sections, uvChannels=2, simpleCollision=0, boundsLocalCm=limits,
                  sourcePivotCm=row['sourcePivotCm'], witnessErrorsCm=errors)
    if extra_lods:
        result['screenSizes']=list(sub.get_lod_screen_sizes(mesh))
        assert len(result['screenSizes'])==len(row['screenSizes']) and all(abs(a-b)<.00001 for a,b in zip(result['screenSizes'],row['screenSizes'])), (name,result['screenSizes'],row['screenSizes'])
        result['extraLodTriangles']=[]
        for i,lod in enumerate(extra_lods,1):
            assert mesh.get_num_sections(i)==1 and sub.get_lod_material_slot(mesh,i,0)==0
            assert sub.get_num_uv_channels(mesh,i)==2
            _,indices,*_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,i,0)
            assert len(indices)//3 == lod['triangles']
            result['extraLodTriangles'].append(len(indices)//3)
    return result


for path, refs in recipe['atlases'].items():
    mi = lib.load_asset(path)
    assert package(mi.parent) == refs['parent']
    for parameter, expected in [('BaseColor', refs['baseColor']), ('ORM', refs['orm'])]:
        assert package(edit.get_material_instance_texture_parameter_value(mi, parameter)) == expected

rows = recipe['rows']
result = {name:check_mesh(name, row) for name, row in rows.items()}
(dest / (phase + '.json')).write_text(json.dumps(result, indent=2), encoding='utf8')

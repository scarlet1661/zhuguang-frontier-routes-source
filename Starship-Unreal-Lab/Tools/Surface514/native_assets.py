"""MAIN514 private material/mesh copies; run only in the guarded NullRHI host.

WF514_CHECK is the accepted texture-check report. The caller must use the
existing World279 launcher and resource reservation, then reopen with reload.
This script never changes the live vessel bindings or the source assets.
"""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

L = Path(os.environ['WF514_LAB']).resolve()
H = L/'Automation/Work/Release382Assets'
E = Path(os.environ['WF514_OUT']).resolve()
phase = os.environ['WF514_PHASE']
assert phase in ('create', 'finish', 'reload')
creating = phase in ('create', 'finish')
assert Path(u.Paths.project_dir()).resolve() == H
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert E.is_relative_to(L/'Automation/Evidence/Surface514')
E.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
cp = L/'Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json'
contract = json.loads(cp.read_bytes())
report_path = Path(os.environ['WF514_CHECK']).resolve()
assert report_path.is_relative_to(L/'Automation/Evidence/Surface514')
r = json.loads(report_path.read_bytes())
assert r['structuralChecksPassed'] and r['contractSHA256'] == sha(cp)
kind = r['kind']
assert kind in ('exterior', 'deck')
scope = contract['primary' if kind == 'exterior' else 'backup']
package = Path(r['package']).resolve()
expected = Path(scope['outputDirectory']).resolve()
assert package.parent == expected.parent and package.name.startswith(expected.name)
assert set(r['maps']) == {'BaseColor', 'ORM'}
assert (not r['appearanceAccepted']) and (kind != 'deck' or r['declaredScopeRespected'])
F = '/Game/Wayfarer/Inspection514/'+('Exterior' if kind == 'exterior' else 'Deck')
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()

def save(asset):
    assert lib.save_loaded_asset(asset, False)

def native_path(asset):
    return H/'Content'/(asset.split('.')[0].removeprefix('/Game/')+'.uasset')

def checked_load(asset):
    obj = u.load_asset(asset)
    assert obj, asset
    return obj

# Protect the exact installed source used for cloning, including both parents.
refs = [contract['baseline']['nativeAssets'][n] for n in scope['assetIds']]
refs.append(scope['installedParent'])
for ref in refs:
    assert sha(native_path(ref['asset'])) == ref['sha256'], ref['asset']

textures = {}
for param, suffix in (('BaseColor', 'BC'), ('ORM', 'ORM')):
    relative = r['maps'][param]
    source = (package/relative).resolve()
    assert source.is_relative_to(package) and sha(source) == r['textureSHA256'][relative]
    name = 'T_C03_'+('Exterior514_' if kind == 'exterior' else 'Deck514_')+suffix
    path = F+'/Textures/'+name
    if phase == 'create':
        assert not lib.does_asset_exist(path), path
        task = u.AssetImportTask()
        task.filename = str(source)
        task.destination_path = F+'/Textures'
        task.destination_name = name
        task.automated = True
        tools.import_asset_tasks([task])
        assert len(task.imported_object_paths) == 1
        tex = checked_load(path)
        for key, value in dict(srgb=param=='BaseColor',
                compression_settings=u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS,
                compression_no_alpha=True, never_stream=False,
                virtual_texture_streaming=False, lod_bias=0).items():
            tex.set_editor_property(key, value)
        save(tex)
    tex = checked_load(path)
    assert tex.srgb == (param == 'BaseColor') and tex.compression_no_alpha
    assert tex.compression_settings == (u.TextureCompressionSettings.TC_DEFAULT if param=='BaseColor' else u.TextureCompressionSettings.TC_MASKS)
    textures[param] = tex

materials = {}
rows = []
for name in scope['assetIds']:
    ref = contract['baseline']['nativeAssets'][name]
    old = checked_load(ref['asset'])
    path = F+'/Meshes/'+name
    if creating:
        assert not lib.does_asset_exist(path), path
        assert lib.duplicate_asset(ref['asset'].split('.')[0], path)
    mesh = checked_load(path)
    assert [str(s.material_slot_name) for s in mesh.static_materials] == [str(s.material_slot_name) for s in old.static_materials]
    slots = []
    for i, slot in enumerate(old.static_materials):
        slot_name = str(slot.material_slot_name)
        assert slot_name in (('mat_0028','mat_0000','mat_0004','mat_0003') if kind=='exterior' else ('mat_0000',))
        prior = old.get_material(i)
        expected_prior = ('/Game/Wayfarer/Inspection482/Wear/MI_C03_Exterior_' if kind=='exterior' else '/Game/Wayfarer/Inspection472/C03Interior/Materials/MI_C03_Interior_')+slot_name
        assert prior.get_path_name().split('.')[0] == expected_prior
        target = F+'/Materials/MI_C03_'+kind+'514_'+slot_name
        if target not in materials:
            if creating:
                assert not lib.does_asset_exist(target), target
                mi = lib.duplicate_asset(expected_prior, target)
                assert mi
                for param, tex in textures.items():
                    # UE 5.8 returns a constant false here, even after assigning.
                    # Inspect the actual parameter now and again after reopen.
                    edit.set_material_instance_texture_parameter_value(mi, param, tex)
                    assert edit.get_material_instance_texture_parameter_value(mi, param) == tex
                edit.update_material_instance(mi)
                save(mi)
            mi = checked_load(target)
            assert mi.parent == prior.parent
            assert mi.parent.get_path_name().split('.')[0] == scope['installedParent']['asset']
            assert edit.get_material_instance_texture_parameter_value(mi, 'Normal') == edit.get_material_instance_texture_parameter_value(prior, 'Normal')
            for param, tex in textures.items():
                assert edit.get_material_instance_texture_parameter_value(mi, param) == tex
            materials[target] = mi
        if creating:
            mesh.set_material(i, materials[target])
        assert mesh.get_material(i) == materials[target]
        slots.append(dict(slot=slot_name, previous=expected_prior, candidate=target))
    if creating:
        save(mesh)
    rows.append(dict(id=name, source=ref['asset'], candidate=path, slots=slots))
for ref in refs:
    assert sha(native_path(ref['asset'])) == ref['sha256'], ref['asset']
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True, phase=phase,
    kind=kind, textureCheckSHA256=sha(report_path), meshes=rows,
    privateInstances=len(materials), normalReused=True,
    installed=False, gpuVerified=False), indent=2).encode('utf-8'))

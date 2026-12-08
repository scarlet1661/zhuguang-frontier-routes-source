"""CPU coverage of MAIN408's changed package/binding boundary; not Unreal QA."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
sys.dont_write_bytecode = True
import material_adapter as a

OUT = a.LAB / 'Automation/Evidence/Exterior408'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    spec = {
        'textures': {'bc':'textures/bc.png','orm':'textures/orm.png'},
        'materials': {'K01Port': {}},
        'parts': {pid: {'fbx':'fbx/'+pid+'.fbx',
                       'slotMaterials':{s: 'SRC' if pid=='part_02484' and s!='mat_k01port' else 'K01Port' for s in slots}}
                  for pid, slots in a.SLOTS.items()},
    }

    def reject(name, action):
        try:
            action()
        except ValueError as e:
            results.append({'name':name, 'passed':True, 'rejectedWith':str(e)})
        else:
            raise AssertionError('Unexpected acceptance: '+name)

    with tempfile.TemporaryDirectory(prefix='adapter-', dir=OUT) as temp:
        root = Path(temp).resolve()
        assert root.parent == OUT.resolve() and root.name.startswith('adapter-')
        files = ['data/candidate.json', *spec['textures'].values(), *(p['fbx'] for p in spec['parts'].values())]
        for name in files:
            p = root/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(json.dumps(spec).encode() if name.endswith('.json') else b'CPU identity fixture, not a native asset')
        sums = root/'SHA256SUMS.txt'
        sums.write_text(''.join(a.sha(root/n)+'  '+n+'\n' for n in files), 'utf-8')
        identity = a.sha(sums)
        assert a.validate_package(root, spec, identity) == a.SLOTS
        paths = a.binding_paths('part_02484', spec, a.SLOTS['part_02484'], {'K01Port':a.FOLDER+'/Materials/MI_K01Port'})
        assert paths[:3] == list(a.SOURCE_MATERIALS.values()) and paths[-1].startswith(a.FOLDER)
        results.append({'name':'Frozen identity and three SRC bindings plus one private tail', 'passed':True})
        altered = copy.deepcopy(spec)
        altered['parts']['part_02484']['slotMaterials']['mat_0239'] = 'K01Port'
        reject('Protect original hull slots', lambda:a.validate_layout(altered))
        altered = copy.deepcopy(spec)
        altered['parts']['part_02487']['slotMaterials']['mat_0237'] = 'SRC'
        reject('Reject SRC outside retained hull', lambda:a.validate_layout(altered))
        reject('Reject reordered native slots', lambda:a.binding_paths('part_02484',spec,list(reversed(a.SLOTS['part_02484'])),{}))
        reject('Reject public material write target', lambda:a.binding_paths('part_02487',spec,a.SLOTS['part_02487'],{'K01Port':'/Game/Wayfarer/Materials/MI_bad'}))
        altered = copy.deepcopy(spec)
        altered['parts']['part_02485'] = altered['parts']['part_02484']
        reject('Reject extra part', lambda:a.validate_layout(altered))
        reject('Reject unknown frozen identity', lambda:a.validate_package(root,spec,'0'*64))
        (root/'textures/orm.png').write_bytes(b'changed')
        reject('Reject changed consumed texture', lambda:a.validate_package(root,spec,identity))
        (root/'textures/orm.png').unlink()
        reject('Stop before import when texture missing', lambda:a.validate_package(root,spec,identity))
        altered = copy.deepcopy(spec)
        altered['textures']['orm'] = '../outside.png'
        reject('Reject escaping source path', lambda:a.package_file(root,altered['textures']['orm']))
    baseline = json.loads((a.LAB/'Automation/Evidence/Exterior407/plan.json').read_bytes())
    # Obtain the actual source root from the existing planner, not a guessed root.
    sys.path.insert(0, str(a.LAB/'Tools'))
    from Workflow import plan
    current = plan.source_hashes()
    assert current == baseline['sourceHashes'], 'Production source changed; inspect rather than overwrite'
    contract = json.loads((a.LAB/'Docs/ArtContracts/ART-K01-01-port-section-main407.json').read_bytes())
    assert all(a.sha(a.LAB.parent/p['nativeAsset']['path']) == p['nativeAsset']['sha256'] for p in contract['parts'])
    report = {'task':'MAIN408','passed':True,'checks':results,
              'productionSourceUnchanged':len(current),'productionThreeMeshesUnchanged':True,
              'nativeImportRun':False,'gpuRun':False,'installed':False,
              'temporaryFixtureRemoved':not root.exists(),
              'limits':'Synthetic boundary fixtures only. No FBX decode, native import, shading, geometry or GPU acceptance.'}
    (OUT/'adapter-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({k:report[k] for k in ['passed','productionSourceUnchanged','productionThreeMeshesUnchanged','nativeImportRun','gpuRun','temporaryFixtureRemoved']},ensure_ascii=False))


if __name__ == '__main__':
    main()

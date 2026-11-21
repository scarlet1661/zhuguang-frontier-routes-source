# list the parts of the 1U supplies case prototypes (RuntimeCargo import-manifest) with slots, bounds and materials
import json, os, sys
LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'; RC = os.path.join(LAB, 'SourceData', 'RuntimeCargo'); M = json.load(open(os.path.join(RC, 'import-manifest.json'), encoding='utf-8'))
print('manifest keys', list(M.keys())); MATS = {m['id']: m for m in M['materials']}
protos = sorted({p['sourcePath'].split('/')[1] for p in M['parts'] if p['sourcePath'].startswith('CasePrototypes/')})
print('case prototypes', protos)
for pr in ('supplies_S1_secured', 'supplies_S1_loose'):
    print('==', pr)
    for p in M['parts']:
        if p['sourcePath'].startswith('CasePrototypes/%s/' % pr):
            s = p.get('slots', ['-'])[0]; mm = MATS.get(s, {})
            print(' ', p['id'], p['sourcePath'].split('/')[-1], s, mm.get('name', ''), [round(v, 1) for v in p['boundsMin']], [round(v, 1) for v in p['boundsMax']], p.get('fbx'), 'tris', p.get('triangles'))
print({k: v for k, v in M.items() if k not in ('parts', 'materials')})

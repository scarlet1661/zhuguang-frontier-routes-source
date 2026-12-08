"""Reuse unchanged support proofs and check the current neighbouring asset owners."""
from prepare import L,E,P,read,write,sha,ref

c=read(E/'cpu.json');assert read(E/'native-verification.json')['passed']
root=P/'ART-FUT-DETAIL-01-console-shell-v1-r3/staging'
prior=read(L/'Automation/Evidence/ConsoleR3-20261027/review.json')
f=root/'data/export-check.json';assert sha(f)==prior['delivery']['inventory']['data/export-check.json']
proof=read(f);assert proof['pass']
supports={k:v['supports'] for k,v in proof['files'].items() if 'supports' in v}
assert supports and max(s['maxDeviationCm'] for x in supports.values() for s in x.values())<=.000042
bake=P/'ART-FUT-DETAIL-01-console-shell-v1/staging/source/build_shell.py';s=bake.read_text('utf8')
assert 'ao.only_local = True' in s and 'o.hide_render = o not in (HI, low)' in s
bindings=read(L/'SourceData/runtime-bindings.json')['actors'];b={x['actor']:x for x in bindings}
assert not b['part_00076']['collisionEnabled'] and not b['part_00076']['mechanism']
unchanged=['part_00077','part_00089','part_00100','part_00095','part_00106']
manifest={x['id']:x for x in read(L/'SourceData/import-manifest.json')['parts']}
neighbours=[]
for pid in unchanged:
    x=manifest[pid];native=L/'Content/Wayfarer/Meshes'/(x['fbx'].removesuffix('.fbx')+'_'+pid+'.uasset')
    assert native.is_file();neighbours.append(dict(id=pid,binding=b[pid],asset=ref(native)))
owners=[L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'/n for n in ('WayfarerControls602.h','WayfarerCockpit600.h')]
for p in owners:assert p.is_file() and all('TEXT("'+pid+'")' not in p.read_text('utf8') for pid in unchanged)
write(E/'contacts.json',dict(passed=True,method='Unchanged geometry/support proof reused by SHA; current protected neighbours and selector scope read directly.',
    supportEvidence=ref(f),supportRows=supports,maximumSampleDeviationCm=.000042,neighbours=neighbours,selectors=[ref(p) for p in owners],
    localAO=dict(source=ref(bake),onlyLocal=True,rangeCm=3,externalOccluders=False),
    basisOnlyRepair=ref(E/'basis-fix.json'),limits='No new collision or continuous sweep claim. Final ordinary views must confirm current display/pad contacts and shading.',installed=False))

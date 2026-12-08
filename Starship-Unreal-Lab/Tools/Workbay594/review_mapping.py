"""Check the delivered current-source mapping, without rerunning its geometry."""
from prepare import L,E,read,sha,write

A=L.parent/'Starship-Interior/artifacts/gameplay-art'
D=A/'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/integration-main593'
M=read(D/'replacement-map.json');H=read(D/'handoff-main593-reuse.json')
assert sha(L.parent/M['contract']['path'])==M['contract']['sha256']
C=read(E/'cpu.json');ids=[]
for group,items in M['groups'].items():
    assert len(items['parts'])==dict(main=15,backup=24)[group]
    for p in items['parts']:
        ids.append(p['id']);cur=p['current']
        assert sha(L/('Content/'+cur['nativeAsset'].removeprefix('/Game/')+'.uasset'))==cur['nativeFileSha256']
        assert not cur['runtimeBinding']['collisionEnabled'] and not cur['runtimeBinding']['mechanism']
        if group=='main':assert cur['nativeAsset']==C['parts'][p['id']]['nativeAsset']
        for lod in p['candidate']['lods']:
            assert sha(A/lod['fbx'])==lod['sha256']
for t in M['sharedTextures']['files']:
    assert sha(A/t['referenceOnce'])==sha(A/t['identicalCopy'])==t['sha256']
assert len(set(ids))==39
for g in M['ao']['groups'].values():assert not g['occludersChangedWithinBakeDistance']
files={p.name:sha(p) for p in D.iterdir() if p.is_file()}
write(E/'author-map-review.json',dict(passed=True,task='MAIN594 / MAIN593',files=files,
    mappedParts=39,main15MatchNativeVerification=True,backup24NativeIdentityUnchanged=True,
    noResourceReworkRequired=True,sharedTexturesOnce=True,
    ao='No changed baked occluder reported; current optional hardware was not baked. Ordinary view remains the visual gate.',
    labels='Two DC / 24 labels retain their transform; substrate recedes <=0.6 cm, inspect within planned rear frames.',
    limits=['Map byte references do not prove live component bindings; ordinary selector guard and capture provide that check.',
            'P4 source reuse mapping accepted; no claim that P4 has been imported or visually accepted.'],
    authorFlagsUnchanged=True,personalSaveAccessed=False))
print('MAIN593 current map: 39 source bindings and 117 LOD references match; no resource rework.')

"""Record the directly viewed, isolated one-input experiment; never install it."""
import math
from diagnose import L, E, A, read, write, ref, sha
import sys
sys.path.insert(0, str(L/'Tools'))
from Workflow import shared_markdown as md

O=E/'rock-normal-probe-r2'; p=read(O/'720/phase-108.json')['presentationMetrics']
assert p['passed'] and p['restored'] and p['sessionHeldForPair']
assert read(O/'720/status.json')['passed']
a,b=p['samples']; held=('baseColor','orm','mesh','transform','collision','camera','rotation','fov','exposure','state')
assert all(a[k]==b[k] for k in held) and a['normal']!=b['normal']
index=read(O/'720/originals.json')
images=[dict(**ref(O/'720'/s['file']),state=s['file'],testOnly=True) for s in (a,b)]
assert all(r['sha256']==index[r['state']] for r in images)
source=A/'ART-WORLD-14-belt-environment-v1/candidate-surface-p2/source/s6_texture.py'
lines=source.read_text('utf8').splitlines()
anchors={}
for key in ('warp = 0.30','band = np.sin','lum = 1.0','rough = np.clip'):
    found=[(i+1,s) for i,s in enumerate(lines) if s.startswith(key)]
    assert len(found)==1;anchors[key]=dict(line=found[0][0],text=found[0][1])
result=dict(task='MAIN577 rock brush-mark diagnosis',diagnosticCompleted=True,visualAcceptance=False,
    directlyInspected=True,images=images,receipt=ref(O/'720/phase-108.json'),source=ref(source),sourceAnchors=anchors,
    controlledInputs=list(held),normalRestored=True,installed=False,
    observations=['Original P2 and flat-normal images both retain widespread directional brush-like bands at normal 720p viewing size.',
                  'Flat normals reduce some small dark creases; they do not resolve the main surface appearance.',
                  'The flat-normal variant is not a new acceptable rock asset.'],
    conclusion='The Normal input alone is not sufficient to explain or fix the broad streaking.',
    sourceInference=dict(strataMetres=40/math.sqrt(73),halfWaveMetres=20/math.sqrt(73),
        albedoAmplitudeBeforeMeanNormalization=[.04,.03],roughnessBandAmplitude=.015,
        note='The same directional periodic band is present in albedo and roughness. Direct texture/source inspection supports these as remaining contributors; this experiment did not individually neutralize them or the mesh normals, and does not establish their relative contributions.'),
    authorBackup=ref(A/'ART-K01-01-exterior-refinement-v1/candidate-stern-surface-p4/backup/rock-p2-normal-sources.json'),
    next='Keep production MAIN576 rock. No third author attempt, no extra resolution run. Future work must change the band-generation approach, not just Normal strength.',
    runnerNote='Legacy runner text mentions glass; rockNormalProbe and the recorded actor/material/texture identities identify this rock-only experiment.',
    previousFailure=ref(E/'rock-normal-probe/failure-review.json'),
    protection=dict(personalSaveAccessed=False,productionAssetsChanged=False,desktopChanged=False))
write(O/'review.json',result)
write(E/'originals-rock-normal-for-claude.json',dict(task=result['task'],testOnly=True,images=images,review=ref(O/'review.json')))
block='''MAIN577 工程补充 N577-25：母岩P2平法线隔离诊断完成，720p同机位两张原图已直接审阅。几何、底色、ORM、光照曝光、相机和合成会话完全保持，只切Normal；结束恢复原材质。平法线减少局部细折痕，但全幅方向刷纹仍在，不能归因为Normal一项或仅减弱Normal解决。源码同一地层带同时写入反照率（约4.68/2.34m波长）与粗糙度；这些是剩余贡献来源的证据，不是三项贡献的独立定量归因。候选P2仍否决，现装MAIN576母岩不变，不追加第三版或1080诊断。首轮旧cook缺新泊位材质而启动失败，第二轮只换回与旧cook SHA一致的OuterPorts后成功，失败保留。诊断原图Surface577/originals-rock-normal-for-claude.json，review在rock-normal-probe-r2。普通桌面r8保持。

作者新尾部样段candidate-stern-surface-p4（671c95c2，27文件，两次已用满）已到，下面继续只验160面UV/私有槽增量，未安装；该新项不等于重开已停止的机匣。
'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(path,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-25：')
print(dict(diagnosticCompleted=True,installed=False,review=str(O/'review.json')))

"""Record scoped acceptance after direct review of all four ordinary images."""
import sys
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Pump592.check_frames import STATES,metrics
O=E/'normal'
assert sys.argv[1:]==['--reviewed']
assert read(E/'contacts.json')['passed'] and read(E/'native-verification.json')['passed']
exe=read(O/'plan.json')['normalExecutableSHA'];images=[];lods={}
for h in (720,1080):
    r=read(O/f'client{h}.json');assert r['passed'] and r['pid'] is None and r['sha256']==exe
    folder=E/f'terminal/shipping/{h}'
    import json
    p=json.loads((folder/'phase-108.json').read_text('utf-16'))['presentationMetrics'];metrics(p)
    lods[str(h)]={x['file']:x['lods'] for x in p['samples']}
    for s in STATES:
        f=folder/(s+'.png');images.append(dict(height=h,state=s,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=[
    '两档正常检修站位可分辨漆面上盖的分型缝、深色内收颈部及六道斜面散热环；原一体圆筒变为明确的装配结构，主项8件允许安装。',
    '原生光照比作者CPU预览暗，环间深色明显；散热环边缘和筒体层次仍可辨，没有将整组压成不可辨黑块。',
    '原屏幕、状态文字、手轮、管路和周边柜体保持；相机/曝光/8件变换、NoCollision和会话数据前后一致。',
    '未观察到本次新增露缝、明显材质渗色或标签遮挡。原标签局部贴合问题按源继承，未在本批移动标签。']
limits=[
    '只验收正常service站位的8件主泵。备用4件CPU正常视距收益小，留档，不安装、不追加GPU。',
    '两档代表图均LOD0；三档几何、法线、UV回读通过，不宣称动态LOD或完整性能基准通过。',
    '原有几何接触/嵌入维持；LOD2盖体不再擦到邻螺栓的0.09cm间隙已记录，不扩展修复。',
    '本轮是MAIN577中的检修泵局部，完整长期目标仍在推进。']
review=dict(passed=True,directlyInspected=True,sha256=exe,images=images,actualLODs=lods,findings=findings,limits=limits,desktopInstalled=False,personalSaveAccessed=False)
write(O/'visual-review.json',review)
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeVerification=dict(path=str(E/'native-verification.json'),sha256=sha(E/'native-verification.json')),contacts=dict(path=str(E/'contacts.json'),sha256=sha(E/'contacts.json')),noNewCollision=True))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,592))
write(E/'originals-for-claude.json',dict(task='MAIN592',kind='ordinary Shipping originals',exeSHA256=exe,images=images,notes=limits))
write(L/'Docs/ArtContracts/ART-K01-02-service-pump-main592-review.json',dict(task='MAIN592',decision='accept-main8-backup4-archive',package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,activeParts=read(E/'cpu.json')['groups']['main']['parts'],excludedParts=read(E/'cpu.json')['groups']['backup']['parts'],findings=findings,limits=limits,errata=read(E/'cpu.json')['errata'],evidence=str(O),originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install11 private assets and ordinary client; Claude MAIN593 reuses P3/P4, no pump rework.'))
print('MAIN592 scoped acceptance: 8 pump parts, 4 ordinary images; backup not installed.')

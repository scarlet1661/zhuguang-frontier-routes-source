"""Accept only after both normal-client image sets have been directly reviewed."""
from prepare import L,E,read,sha,write
from pathlib import Path
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from ServiceTools598.check_frames import STATES,metrics
assert sys.argv[1:]==['--reviewed'];O=E/'normal';exe=read(O/'plan.json')['normalExecutableSHA']
assert not read(O/'plan.json')['testOnly'];images=[];actual={};basis=[]
for n in ('native-verification','contacts'):assert read(E/(n+'.json'))['passed']
for h in (720,1080):
    receipt=read(O/f'client{h}.json');assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==exe
    folder=E/f'terminal/shipping/{h}';p=read(folder/'phase-108.json')['presentationMetrics'];metrics(p)
    basis.extend(r['basis'] for r in p['parts']);actual[str(h)]={s['file']:s['lods'] for s in p['samples']}
    for s in STATES:
        f=folder/(s+'.png');images.append(dict(height=h,state=s,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=['两档正常后壁与侧板工位，叉头平面/倒边、杆身凹槽和尾环棱面均可辨，圆管拼接感减轻；12件允许安装。',
    '游戏中金属较CPU预览暗，但面与棱条仍可辨，没有以整体加亮代替材料结构；所审代表图未见明显纹理渗色。',
    '12组件原点/变换/原绑定及NoCollision保持，屏字/夹具/板框/泵/手轮与其它资源保持；36组三LOD实际渲染U/V切线方向通过。',
    '同一普通客户端前后对照相机/FOV/曝光/会话一致；载入通知自然消失不计入美术收益。']
limits=['仅两个正常静态工位，不宣称动态LOD往返或完整帧时基准；实际静态LOD记录附后。',
    '工具是既有静态显示件，未增加拾取或作业动画；手轮备用无收益停止，不安装。',
    '本轮仅这四把工具收口，不代表整船材料质感目标完成；作者冻结标记保持原样。']
write(O/'visual-review.json',dict(passed=True,directlyInspected=True,sha256=exe,images=images,findings=findings,limits=limits,actualLODs=actual,
    basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),desktopInstalled=False,personalSaveAccessed=False))
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],noNewCollision=True,reusedEvidence={n:dict(path=str(E/(n+'.json')),sha256=sha(E/(n+'.json'))) for n in ('cpu','native-verification','contacts')}))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,598))
write(E/'originals-for-claude.json',dict(task='MAIN598',authorTask='MAIN595',kind='ordinary Shipping originals',exeSHA256=exe,images=images,findings=findings,limits=limits))
write(L/'Docs/ArtContracts/ART-K01-03-service-tools-main598-review.json',dict(task='MAIN598',authorTask='MAIN595',decision='accept12-tools-backup-stopped',package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,findings=findings,limits=limits,originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install15 private assets and ordinary MAIN598; no author rework. MAIN599 existing cockpit candidates reuse map assigned.'))
print('MAIN598 ordinary two-resolution acceptance complete; installation remains.')

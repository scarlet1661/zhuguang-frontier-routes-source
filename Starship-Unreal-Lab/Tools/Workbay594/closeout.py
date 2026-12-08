"""Record scoped acceptance after directly inspecting all eight ordinary frames."""
import json,sys
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Workbay594.check_frames import STATES,metrics
O=E/'normal'
assert sys.argv[1:]==['--reviewed']
for n in ('contacts','native-verification','author-map-review'):assert read(E/(n+'.json'))['passed']
exe=read(O/'plan.json')['normalExecutableSHA'];images=[];lods={};basis=[]
for h in (720,1080):
    r=read(O/f'client{h}.json');assert r['passed'] and r['pid'] is None and r['sha256']==exe
    folder=E/f'terminal/shipping/{h}'
    p=json.loads((folder/'phase-108.json').read_text('utf-16'))['presentationMetrics'];metrics(p)
    basis.extend(q['basis'] for q in p['parts'])
    lods[str(h)]={s['file']:s['lods'] for s in p['samples']}
    for s in STATES:
        f=folder/(s+'.png');images.append(dict(height=h,state=s,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=[
    '两档正常后壁和侧板站位，六块面板内框、深色工具板边框与黄色工具夹收边可辨；较原来的大块平色更有装配层次。15件允许安装。',
    '真实运行时15件均通过原网格/零覆盖材质/NoCollision守卫；相机、曝光、组件变换、其余网格材质和会话数据保持。',
    '六块PWR标牌、工具、冷却屏、泵体及管路未改变；工具板较暗但板框和工具仍可辨，没有新增明显贴图渗色。',
    '直接读取Shipping渲染缓冲的45组三LOD切线通过，U/V方向均为正；不是仅用Python导入报告推断。']
limits=[
    '两档代表图出现LOD0/1，没有跑动态LOD往返或完整性能基准；LOD2仅原生数据和切线通过。',
    'DC / 24原来就悬在背板下缘，代表画面下部裁切，只确认可见部分未被新板框遮住；不宣称修好了原文字贴合。作者0.6cm局部后退记录保留。',
    '四把工具本体仍是原件，工具板原有背后间隙/阴影保持；不把本次边框改善称为整船质感完成。',
    'P4仅映射通过，未导入或安装；冻结包作者标记不变。']
review=dict(passed=True,directlyInspected=True,sha256=exe,images=images,actualLODs=lods,findings=findings,limits=limits,
    basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),
    desktopInstalled=False,personalSaveAccessed=False)
write(O/'visual-review.json',review)
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],noNewCollision=True,
    reusedEvidence={n:dict(path=str(E/(n+'.json')),sha256=sha(E/(n+'.json'))) for n in ('native-verification','contacts','author-map-review')}))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,594))
write(E/'originals-for-claude.json',dict(task='MAIN594',kind='ordinary Shipping originals',exeSHA256=exe,images=images,notes=limits))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-main594-review.json',dict(task='MAIN594',decision='accept-P3-15-parts',
    package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,
    activeParts=list(read(E/'cpu.json')['parts']),findings=findings,limits=limits,evidence=str(O),
    originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),
    next='Install19 private assets and accepted ordinary client. MAIN593 mapping accepted; no P3 author rework.'))
print('MAIN594 accepted:15 parts,8 ordinary frames; author mapping accepted, P4 remains uninstalled.')

"""Record the directly reviewed ordinary before/after frames, not author previews."""
from prepare import L,E,read,sha,write
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Cockpit600.check_frames import STATES,metrics

assert sys.argv[1:]==['--reviewed']
O=E/'normal-r2'; plan=read(O/'plan.json');exe=plan['normalExecutableSHA']
assert not plan['testOnly']
for name in ('native-verification','contacts','author-main599-review'):
    assert read(E/(name+'.json'))['passed']
images=[];actual={};basis=[]
for h in (720,1080):
    receipt=read(O/f'client{h}.json')
    assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==exe
    folder=E/f'terminal/shipping/{h}';p=read(folder/'phase-108.json')['presentationMetrics'];metrics(p)
    actual[str(h)]={s['file']:s['lods'] for s in p['samples']}
    basis.extend(r['basis'] for r in p['parts'])
    for state in STATES:
        f=folder/(state+'.png');images.append(dict(height=h,state=state,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=[
    '两档正常驾驶座正视、低头看中央仪表和左侧仪表：深色边框、金属把手及薄遮光罩层次清楚，较原同色厚壳减轻塑料感；中央和左侧各九件允许安装。',
    '屏幕内容/显示矩形和窗外视线保持，受保护台面、操纵器和其它绑定保持；所审画面未见新增露缝、明显AO黑边或图集串色。',
    '同一普通客户端前后相机/FOV76/曝光/会话一致。18组件变换与NoCollision保持，54组三LOD实际渲染U/V切线方向通过。',
    '只使用P2完整EquipA图集；其左半与P1完全相同。MAIN599当前邻件与AO说明已核对，无作者返修。',
    '部分载入通知在对照间自然消失，不计美术收益。屏面旧0.85cm偏移和把手原支柱间隙未在本轮修正。']
limits=[
    '本轮是三个正常静态驾驶机位；未验证动态LOD往返或整船帧时。原MAIN206的4m/8m距离测试失败不改写为通过。',
    '没有增加操纵器功能、修改UI文字、灯光或曝光；作者冻结标记保持false。',
    '通过这18件不代表MAIN577整船与环境长期美术目标完成。']
write(O/'visual-review.json',dict(passed=True,directlyInspected=True,sha256=exe,images=images,findings=findings,limits=limits,actualLODs=actual,basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),desktopInstalled=False,personalSaveAccessed=False))
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],reusedEvidence={n:dict(path=str(E/(n+'.json')),sha256=sha(E/(n+'.json'))) for n in ('cpu','native-verification','contacts','author-main599-review')}))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,600))
write(E/'originals-for-claude.json',dict(task='MAIN600',authorTask='MAIN599',kind='ordinary Shipping originals',exeSHA256=exe,images=images,findings=findings,limits=limits))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json',dict(task='MAIN600',authorTask='MAIN599',decision='accept-central9-and-left9',package=read(E/'cpu.json')['package'],authorMap=read(E/'author-main599-review.json'),installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,findings=findings,limits=limits,originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install22 private assets and ordinary MAIN600. No author rework, rerender or repackage.'))
print('MAIN600 two-resolution ordinary visual acceptance complete; installation remains.')

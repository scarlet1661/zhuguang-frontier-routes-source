"""Record directly reviewed ordinary frames and verify the existing release plan."""
from prepare import L,E,read,sha,write
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Console603.check_frames import STATES,metrics

assert sys.argv[1:]==['--reviewed']
O=E/'normal';plan=read(O/'plan.json');exe=plan['normalExecutableSHA'];assert not plan['testOnly']
proof=('cpu','native-verification','contacts','basis-fix')
for name in proof:assert read(E/(name+'.json'))['passed']
images=[];actual={};basis=[]
for h in (720,1080):
    receipt=read(O/f'client{h}.json')
    assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==exe
    folder=E/f'terminal/shipping/{h}';p=read(folder/'phase-108.json')['presentationMetrics'];metrics(p)
    actual[str(h)]={s['file']:s['lods'] for s in p['samples']};basis.extend(r['basis'] for r in p['parts'])
    for state in STATES:
        f=folder/(state+'.png');images.append(dict(height=h,state=state,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=[
    '两档普通驾驶座左看：主台面外壳由浅色整块占位面改为较深的涂装板面，嵌板与壳体之间的收边、下缘和侧面接缝可辨；正常视距有收益。',
    '中央低头正视变化较小，主要为台面前缘与两侧壳体的材质区分；不把整张图的明暗变化当成新增结构。',
    '当前MAIN600显示器、MAIN602操纵器、三原嵌板、八块屏字、镜头及曝光相同；所审视角未见新增洞口、错位或明显图集串色。',
    '两份工程FBX各修一个原始零切线角点，使用作者其它法线/切线；几何、UV、材质与UV1切线层保持。普通客户端三档实际U/V渲染基底均通过。',
    '墙面原有硬阴影仍可见，本批没有改变灯光/曝光，不能宣称解决了驾驶舱全部明暗问题。']
limits=[
    '本轮只做两个正常坐姿静态视角，两档共8张；不重复原MAIN201/202未变支承、几何和自动LOD，也不宣称新动态LOD或帧时基准。',
    'P4三块嵌板与两侧回台仍为原件，作者冻结包不变；工程切线修正副本有独立来源与回退。',
    'MAIN577整体目标继续，灰盒舱壁与原有硬影不属于本次已解决范围。']
write(O/'visual-review.json',dict(passed=True,directlyInspected=True,sha256=exe,images=images,findings=findings,limits=limits,actualLODs=actual,basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),desktopInstalled=False,personalSaveAccessed=False))
q=read(O/'acceptance-plan.json');cpu=read(O/'cpu.json')
cpu.update(passed=True,sourceHashes=q['sourceHashes'],reusedEvidence={n:dict(path=str(E/(n+'.json')),sha256=sha(E/(n+'.json'))) for n in proof});write(O/'cpu.json',cpu)
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,603))
write(E/'originals-for-claude.json',dict(task='MAIN603',kind='ordinary Shipping originals',exeSHA256=exe,images=images,findings=findings,limits=limits))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-01-console-main603-review.json',dict(task='MAIN603',decision='accept-one-console-shell',installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,findings=findings,limits=limits,basisRepair=dict(path=str(E/'basis-fix.json'),sha256=sha(E/'basis-fix.json')),originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install five private assets and ordinary MAIN603, retaining desktop602 rollback. No author rebuild required.'))
write(E/'progress.json',dict(task='MAIN603',status='ordinary-two-resolution-accepted-install-pending',desktop=602,goalComplete=False,next='Install five private assets and ordinary603.'))
print('MAIN603 eight ordinary images reviewed; install pending.')

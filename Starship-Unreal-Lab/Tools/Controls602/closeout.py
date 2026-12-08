"""Record directly reviewed ordinary frames and verify the existing release plan."""
from prepare import L,E,read,sha,write
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Controls602.check_frames import STATES,metrics

assert sys.argv[1:]==['--reviewed']
O=E/'normal';plan=read(O/'plan.json');exe=plan['normalExecutableSHA'];assert not plan['testOnly']
proof=('cpu','native-verification','contacts','current-context')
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
    '两档普通驾驶座右看：橡胶握持区、折层护套、金属轴与夹板、按键边框分层明确，较原同色块状操纵器有明显改善。',
    '左看油门：深色握持带、金属杆和导轨、底座与按键可分；中央开关条收益较小，边缘收口可辨。16件整体接受。',
    '已装MAIN600显示器、8块屏面、文字、台面、隐藏护套环、原支承、其它绑定和NoCollision保持；未见新增明显露缝、AO黑带或图集串色。',
    '相同普通客户端、驾驶座三个静态转头方向、FOV76和曝光；实际48组三LOD渲染U/V切线通过。',
    'MAIN601仍在building，未冒称作者已冻结交付；等价工程源码审阅关闭P3当前运动/邻件风险。显示器包围盒最近18.085cm，大于15cm烘焙范围。P4不作为本轮安装前提。',
    '载入通知随时间消失不计美术收益。没有增加摇杆或油门动画/交互。']
limits=[
    '静态代表机位验收；三档数据通过不代表动态LOD往返或性能基准。MAIN206旧距离测试失败仍保留。',
    '三块P4嵌板未导入或安装，独立备用；原生切线和冻结几何证明与当前静态画面组合使用，不重复全量几何检查。',
    '作者冻结标记未改；当前接入不等于MAIN577长期目标完成。']
write(O/'visual-review.json',dict(passed=True,directlyInspected=True,sha256=exe,images=images,findings=findings,limits=limits,actualLODs=actual,basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),desktopInstalled=False,personalSaveAccessed=False))
q=read(O/'acceptance-plan.json');cpu=read(O/'cpu.json')
cpu.update(passed=True,sourceHashes=q['sourceHashes'],reusedEvidence={n:dict(path=str(E/(n+'.json')),sha256=sha(E/(n+'.json'))) for n in proof});write(O/'cpu.json',cpu)
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,602))
write(E/'originals-for-claude.json',dict(task='MAIN602',authorTask='MAIN601',kind='ordinary Shipping originals',exeSHA256=exe,images=images,findings=findings,limits=limits))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-main602-review.json',dict(task='MAIN602',authorTask='MAIN601',decision='accept-P3-controls16',package=read(E/'cpu.json')['package'],currentContext=dict(path=str(E/'current-context.json'),sha256=sha(E/'current-context.json')),installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,findings=findings,limits=limits,originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install20 private assets and ordinary MAIN602. Existing author MAIN601 remains unchanged; no rework or rerender.'))
write(E/'progress.json',dict(task='MAIN602',status='ordinary-two-resolution-accepted-install-pending',desktop=600,goalComplete=False,next='Install20 private assets and ordinary602; preserve old600 rollback.'))
print('MAIN602 ordinary visual acceptance complete; installation remains.')

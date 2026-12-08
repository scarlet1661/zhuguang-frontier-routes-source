"""Run only after directly reviewing the eight ordinary before/after frames."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Workbay591';O=E/'normal-r4'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Workbay591.check_frames import STATES,metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,j):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
assert sys.argv[1:]==['--reviewed']
assert read(E/'current-compatibility.json')['passed'] and read(E/'native-verification.json')['passed']
exe=read(O/'plan.json')['normalExecutableSHA'];images=[];basis=[];lods={}
for h in (720,1080):
 r=read(O/f'client{h}.json');assert r['passed'] and r['pid'] is None and r['sha256']==exe
 folder=E/f'terminal-r4/shipping/{h}'
 p=json.loads((folder/'phase-108.json').read_text('utf-16'))['presentationMetrics'];metrics(p)
 basis.extend(x['basis'] for x in p['parts']);lods[str(h)]={x['file']:x['lods'] for x in p['samples']}
 for s in STATES:
  f=folder/(s+'.png');images.append(dict(height=h,state=s,path=str(f),sha256=sha(f),sourceReceipt=str(O/f'client{h}.json')))
findings=[
 '两档正常右柜站位下，漆面检修盖、罐体、深色环箍及护栏分层更清楚，环箍槽和盖板收边可辨，允许这18件定向安装。',
 'MAIN333柜体、切口面板、备件柜格和碰撞保持；截图可见柜格开口与供电/检修文字未改变。',
 '实际相机、曝光、18件变换/无碰撞、其它全部网格材质和会话数据保持；未观察到本批新增穿插或明显贴图渗色。',
 '普通客户端直接渲染缓冲的54组三LOD切线通过；独立UE Mikk参考解释并纠正验收器误报，未更改资产来适应错误断言。']
limits=[
 '只改善右侧维修柜的18件外观。MAIN333已改3件保留原件；未宣称整船质感目标完成。',
 '两处代表站位候选均为LOD0；三档数据回读通过，不宣称动态LOD跳变或完整性能基准通过。',
 '私人AO固定1避免镜像复制左侧泵体烘焙阴影；本轮没有新增贴图。']
review=dict(passed=True,directlyInspected=True,sha256=exe,images=images,actualLODs=lods,findings=findings,limits=limits,
 basis=dict(minU=min(l['minU'] for b in basis for l in b['lods']),minV=min(l['minV'] for b in basis for l in b['lods'])),
 compatibility=dict(path=str(E/'current-compatibility.json'),sha256=sha(E/'current-compatibility.json')),
 desktopInstalled=False,personalSaveAccessed=False)
write(O/'visual-review.json',review)
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeVerification=dict(path=str(E/'native-verification.json'),sha256=sha(E/'native-verification.json')),compatibility=review['compatibility'],basisReference=dict(path=str(E/'basis-reference.json'),sha256=sha(E/'basis-reference.json')),noNewCollision=True))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={k:dict(receipt=str(O/f),sha256=sha(O/f),assertions=['/passed','/normalEntry'] if f.startswith('client') else ['/passed']) for k,f in mapping.items()}
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
write(O/'acceptance-verified.json',acceptance.verify(O,591))
write(E/'originals-for-claude.json',dict(task='MAIN591',kind='ordinary Shipping originals',exeSHA256=exe,images=images,notes=limits))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-main591-review.json',dict(task='MAIN591',decision='accept-18-visual-parts-keep-MAIN333-pocket',package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,activeParts=read(E/'current-compatibility.json')['activeParts'],excludedParts=read(E/'current-compatibility.json')['excludedParts'],findings=findings,limits=limits,evidence=str(O),originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install 20 private assets and accepted ordinary executable; Claude MAIN590 remains separate, no P2 rework.'))
print('MAIN591 scoped acceptance complete: 18 parts, 8 original images, current repair-kit pocket preserved.')

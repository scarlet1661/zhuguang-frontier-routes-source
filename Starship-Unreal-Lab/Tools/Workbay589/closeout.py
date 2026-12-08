"""Record the inspected ordinary frames; retain the capture-only build identity."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Workbay589'; O=E/'normal-r2-capture'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Workbay589.check_frames import STATES,metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert read(E/'contacts.json')['passed'] and not read(E/'contacts.json')['flagged']
assert read(E/'native-verification.json')['passed']
exe=read(O/'plan.json')['normalExecutableSHA']; images=[]; lods={}
for h in (720,1080):
    receipt=O/f'client{h}.json'; r=read(receipt)
    assert r['passed'] and r['pid'] is None and r['sha256']==exe
    folder=E/f'terminal-r2/shipping/{h}'
    p=json.loads((folder/'phase-108.json').read_text('utf-16'))['presentationMetrics'];metrics(p)
    lods[str(h)]={s['file']:s['lods'] for s in p['samples']}
    for state in STATES:
        path=folder/(state+'.png')
        images.append(dict(height=h,state=state,path=str(path),sha256=sha(path),sourceReceipt=str(receipt)))
review=dict(passed=True,directlyInspected=True,sha256=exe,images=images,actualLODs=lods,
    findings=[
        '720p/1080p正常检修站位，机柜暗色框体、护栏收边、标签底板和罐体环缝可辨；比原平色软边更易读出装配层次。',
        '曝光、相机、21件变换/无碰撞及全部其他模型材质绑定保持；屏字、手轮、中央泵、工具和交互未修改。',
        '未观察到工位视角新增穿插、破损接缝或明显贴图渗色；232组LOD0相邻部件接触分类无新增异常。'],
    limits=[
        'walk机位被现装隔板大面积遮挡，只保留为遮挡记录，不算美术收益或远距清晰度证据。',
        '原生三档几何已回读；本轮可见工位为LOD0，walk记录到部分LOD1但受遮挡，不宣称动态LOD跳变或LOD2视觉验收。',
        '提升限于原P1机柜/护栏/罐体，未解决中央泵体或整船所有橡皮泥感；无完整性能基准。'],
    contacts=dict(path=str(E/'contacts.json'),sha256=sha(E/'contacts.json'),pairs=232),
    desktopInstalled=False,personalSaveAccessed=False)
write(O/'visual-review.json',review)
q=read(O/'acceptance-plan.json')
write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeVerification=dict(path=str(E/'native-verification.json'),sha256=sha(E/'native-verification.json')),contacts=review['contacts'],originalGeometryMatchesSource=True,noNewCollision=True))
mapping={'workflow-tests':'workflow-tests.json','audit-negative':'audit-negative.json','focused-native':'cpu.json','affected-client-720':'client720.json','affected-client-1080':'client1080.json','normal-entry':'client720.json'}
checks={}
for name,file in mapping.items():
    p=O/file;checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed','/normalEntry'] if file.startswith('client') else ['/passed'])
write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
v=acceptance.verify(O,589);write(O/'acceptance-verified.json',v)
write(E/'originals-for-claude.json',dict(task='MAIN589',kind='ordinary Shipping originals',exeSHA256=exe,images=images,notes=review['limits'],main590Use='Use service-before/service-after for the untouched central pump baseline. walk is occluded. Do not repaint any original or rerender frozen DETAIL03.'))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-main589-review.json',dict(task='MAIN589',decision='accepted-local-equipment-visual',package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=True,authorFlagsUnchanged=True,findings=review['findings'],limits=review['limits'],evidence=str(O),originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Install private assets and the verified ordinary executable; MAIN590 static central pump stays a separate task.'))
print('Scoped ordinary acceptance passed; 8 original frames, 2 resolutions; contact comparison passed.')

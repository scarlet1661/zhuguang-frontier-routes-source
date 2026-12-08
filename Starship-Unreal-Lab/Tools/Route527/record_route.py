import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];W=L.parent;E=L/'Automation/Evidence/Route527';D=E/'terminal/shipping/1080';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
status=read(D/'status.json');r=read(D/'phase-108.json');m=r['presentationMetrics'];assert status['passed'] and m['passed'] and m['arrived'] and status['pid'] is None
images=[dict(path=str(D/x['file']),sha256=sha(D/x['file']),height=1080,state=x['file'][:-4],phase=x['phase'],seconds=x['time']) for x in m['samples']]
write(E/'originals-for-claude.json',dict(task='MAIN527',clientSHA256=status['sha256'],ordinary=True,sourceReceipt=str(D/'phase-108.json'),sourceReceiptSHA256=sha(D/'phase-108.json'),images=images,acceptedVisualQuality=False,frameCap=30,naturalSimulationTime=True,manualHelmTest=False,fixture='Independent synthetic Vessel459 snowowl.json; never personal save'))
findings=[dict(id='V527-01',image='quantum-exterior.png',observation='Large rectangular/straight hard edges of the quantum flow layer are visible against the planet. Layer is present and animating, but visual quality is not accepted.',next='Inspect actual material shader, vertex fade and spatial transform before editing.'),dict(id='V527-02',image='depart-exterior.png',observation='Current default side/front camera crops the C03 tail; observation repeated at approach. Default distance is 3100cm in Character.h; no ship-size adjustment observed.',next='Check framing using actual C03 bounds and existing orbit controls; preserve manual orbit/collision.'),dict(id='V527-03',image='approach-cockpit.png',observation='At orbital approach midpoint the target is 97 degrees right and the forward view has no obvious station reference.',next='Keep as representative-view limitation; do not infer an entire-route absence from one frame or change navigation without diagnosis.')]
write(E/'visual-review.json',dict(accepted=False,images=images,findings=findings,directlyViewed=True,skip720Reason='Visible 1080p defects already establish the next work; no player change is being released. Do not duplicate the same failing visual survey at 720p.',notPerformanceBenchmark=True))
write(E/'route-summary.json',dict(task='MAIN527',ordinaryClient=status['sha256'],route=['haven','meadow'],arrived=True,simulationSeconds=m['elapsedSimulationSeconds'],transitions=m['transitions'],screenshots=6,visualPassed=False,desktopVersion=526,desktopUnchanged=True,personalSaveAccessed=False,unityUnchanged=True,authorPackagesUnchanged=True,p26CPUAndNativePassed=True,p26GPU=False,P27='contract dispatched and source appeared',allOwnProcessesFinished=True))
note='''MAIN527航线基线完成：普通客户端beaf17b2…在独立C03档从启明到麦穗，实际模拟77.03秒到站，1080六张原图、两视角量子可见且时钟前进。只新增观察入口，不改生产航行规则。直接审图发现V527-01量子外视矩形硬边、V527-02默认侧前机位裁船尾；轨道进近中点目标右97度，前窗无明显站点参照，仅列该帧局限。画质不通过，不补重复720、不安装这份观察包；桌面仍MAIN526。原图/SHA及逐项说明见Route527/originals-for-claude.json、visual-review.json。所有自有拍摄/导入/封包已结束，无OS窗口输入、个人档/Unity/作者包未改。下一工程先查实际量子材质和船型相机尺度；P26原生已过、拟与P27完整空间一并实拍，不重复已过灯光。

'''
for p in (L/'Docs/ArtRequests.md',W/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN526 · 驾驶区最终配光与机头内衬收口',note,identity='MAIN527航线基线完成：普通客户端beaf17b2')
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();a='待选择代表航线并核现有证据；不改航行玩法'.encode();b='MAIN527启明→麦穗现装1080基线已跑完；量子外视硬边与默认机位裁船尾待工程修，不重复720失败基线'.encode();assert raw.count(a)==1;md.atomic_write(p,raw.replace(a,b,1),expected=raw)
print('Six originals indexed; route ran successfully but visual quality rejected. Desktop remains MAIN526.')

"""Register MAIN459's newly delivered windshield and next bounded author task."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=L/'Automation/Evidence/Vessel460'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p4-windshield'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
expected='639356915821d775f66f2f481b14622c0d05d9e0d88d655a5d81cd2e3f142334'
assert sha(P/'SHA256SUMS.txt')==expected
entries=[]
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    digest,name=line.split(None,1);q=(P/name.lstrip('*')).resolve()
    assert q.is_relative_to(P.resolve()) and q.is_file() and sha(q)==digest,name
    entries.append(str(q))
assert len(entries)+1==len([q for q in P.rglob('*') if q.is_file()])==23
reuse=read(P/'data/reuse.json')
write(E/'windshield-registration.json',dict(package=str(P),sha256=expected,files=23,hashesPassed=True,
    reuse= reuse,installed=False,unrealVerified=False,gpuVerified=False,scope='Package identity only; native rays and import follow.'))
prompt='''先读 MAIN460 和现行文案、资源预算要求。candidate-p4-windshield 保持冻结，原生导入与视线复验由 Codex 完成。

主要任务：补齐风挡前端内侧收边。另建 source-p5-window-liner／candidate-p5-window-liner，只处理 X925–984、现有玻璃开口内侧缺少内衬的区域；延续现有内衬与开口内壁，遮住驾驶座正常转头时能看到的裸露船壳内侧。玻璃、窗柱、外轮廓、三屏、相机及机构不动。只改 SM_C03_Interior，沿用 mat_0028、两套UV，不加贴图或碰撞，新增不超过400三角。
先用固定驾驶座(842,0,220)、水平FOV76、16:9、正视及左右30.5°确认可见范围；若缺口在这些视角完全不可见，交证据即可，不为补齐几何而制作。交局部差分、复用SHA和最多两张CPU对照，最多两次尝试；需要挪屏、扩玻璃或改轮廓时停止。

备用项：登船梯活动踏板机构可行性，不建正式网格。保留两段梯现有枢轴、滑移和外轮廓，评估12级可折平踏板如何消除2.7cm交接落差、避开抽屉收纳；踢面≤20cm、踏面≥25cm。给展开/收起尺寸、驱动关系、必要空间和不可满足项，不改碰撞，不展开扶手等细节。与主项合并交付；无法满足则明确最小所需变更，不擅自扩包络。
保留冻结包、存档和Unity；后台按资源预算运行，不渲长片。N374-01仍留下一次实际UI11交付。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode())
write(L/'Docs/ArtContracts/ART-SHIP-C03-window-liner-main460.json',dict(task='MAIN460',source=dict(path=str(P),sha256=expected),
    allowedFile='SM_C03_Interior.fbx',allowedRegion='X925..984 only, existing windshield inner boundary',maxAddedTriangles=400,
    textureCount=0,collisionOutput=False,maxAttempts=2,maxImages=2,requireVisibleBenefit=True,
    camera=dict(cm=[842,0,220],horizontalFov=76,aspect='16:9',yaws=[0,-30.5,30.5]),prompt=prompt,
    backup='Articulated tread feasibility only. Existing two-flight pivots, extension and outer silhouette retained. No final mesh or collision.',installed=False))
paragraph='''
本轮中途收到MAIN459风挡candidate-p4-windshield（63935691…23文件），包身份已核；改为在同一隔离场景导入Hull/Interior两件，原三屏安装面不变。复用已完成p3-r1导入对照，不重跑旧机构。新Claude提示词先在聊天给出并落window-liner-main460契约：主要X925–984可见内侧收边，最多400新增面/0贴图/2CPU图/2次尝试，不可见即不制；备用12级活动踏板机构可行性，仅尺寸/驱动/收纳分析、不建正式网格。冻结包不动。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN459 · 雪鸮停靠换船',paragraph,identity='本轮中途收到MAIN459风挡candidate-p4-windshield')
for src,dst in [('import_assets.py','windshield_import.py'),('native_assets.py','windshield_native.py'),('check_import.py','windshield_check.py')]:
    s=(H/src).read_text('utf8').replace('Vessel460/cockpit-native','Vessel460/windshield-native').replace('Inspection460/C03Cockpit','Inspection460/C03Windshield')
    s=s.replace('candidate-p3-cockpit-r1','candidate-p4-windshield').replace('native_assets.py','windshield_native.py')
    s=s.replace("LAB/'Automation/Evidence/Vessel459/cockpit-registration.json'","LAB/'Automation/Evidence/Vessel460/windshield-registration.json'")
    s=s.replace('1 repaired carriage','2 windshield')
    (H/dst).write_bytes(s.encode())
print('Windshield identity verified; author main and backup contracted')

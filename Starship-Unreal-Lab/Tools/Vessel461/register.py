import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel461'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p5-window-liner'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
expected='7ae54f2d83e637868d2e029f001b2d27cb858f8f372bf7b65b46e6f1e73a0a27'
assert sha(P/'SHA256SUMS.txt')==expected
files=[]
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    digest,name=line.split(None,1);q=(P/name.lstrip('*')).resolve()
    assert q.is_relative_to(P.resolve()) and q.is_file() and sha(q)==digest,name
    files.append(str(q))
assert len(files)+1==len(list(p for p in P.rglob('*') if p.is_file()))==22
write(E/'liner-registration.json',dict(sha256=expected,files=22,hashesPassed=True,package=str(P),installed=False,gpuVerified=False))
for src,dst in [('windshield_import.py','liner_import.py'),('windshield_native.py','liner_native.py'),('windshield_check.py','liner_check.py')]:
    s=(L/'Tools/Vessel460'/src).read_text('utf8').replace('Vessel460','Vessel461').replace('WF460','WF461').replace('Inspection460/C03Windshield','Inspection461/C03Liner').replace('windshield-native','liner-native').replace('windshield-registration','liner-registration').replace('windshield_native.py','liner_native.py').replace('candidate-p4-windshield','candidate-p5-window-liner').replace('2 windshield','1 liner')
    (T/dst).write_bytes(s.encode())
prompt='''先读MAIN461。P4风挡及P5内衬保持冻结，工程负责原生与实拍验收，不继续精修其它机头区域。
主要任务：另目录source-p6-boarding-treads / candidate-p6-boarding-treads，按P5可行性方案制作11块活动踏板及必要局部框架、铰接或连杆。保留两段梯原枢轴、滑移端点、门洞、闭合外轮廓；允许切除抽屉上方妨碍收纳的梯面。船壳、气闸门、甲板和其它机构不动。
顺序定为原梯完全展开→踏板展开；踏板折平→原梯收回。不新增玩家输入，工程只在全部展开后开放通行。交独立tread进度0..1的父子矩阵、端点、停住反向与扫掠；现有airlock_stair的两个端点不变。踢面≤20cm、有效踏面≥25cm，消除两段交接2.7cm落差；顶部原5cm门槛不改。新踏板必须单独运动，不把旧斜板和新板重复叠放。
仅新增/修改件，未变按SHA复用；≤1800新增三角、0新纹理、现装槽、最多2CPU图/2次尝试。不做扶手、灯带或PBR精修。若运动与抽屉、门框或自身相交，报告具体姿态和最小空间，不扩船体轮廓。属于游戏灰模，不称真实载荷认证。
备用同包：踏板简单盒碰撞提案与通行状态表，每块真实踏面一盒，不用隐藏斜坡代替台阶；列清固定框架碰撞。不要写Unreal、存档、Unity或冻结包。N374-01留实际UI11。
'''
(E/'claude-prompt.txt').write_bytes(prompt.encode())
write(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-treads-main461.json',dict(task='MAIN461',source=dict(path=str(P),sha256=expected),main='11 articulated boarding treads and necessary local frame',backup='Simple tread collision proposal and walkability states',treadProgress=dict(stowed=0,deployed=1,sequence='Old ramp fully deployed first; treads fully flat before old ramp retracts',walkableOnlyFullyDeployed=True),maxAddedTriangles=1800,maxTextures=0,maxImages=2,maxAttempts=2,scope=prompt,unrealVerified=False,gpuVerified=False,installed=False))
block='''## MAIN461 · 雪鸮登船与驾驶座交互（Codex，2026-11-11，进行中）

复用MAIN460实际风挡/仪表和MAIN453–459通路、机构、换船事务。只补玩家船型坐标、看向/可达入座、离座占用、视角返回；用现有AWayfarerCharacter与Runtime Interact在实际雪鸮组件走通，不重复整船机构或经济回归。收到P5内衬7ae54f2d…22文件，工作区SHA已验；只导入一件，P4不重验。X984–990前端6cm收边属内侧局部闭合，接受为范围勘误，外轮廓/屏/机构不动；原生和GPU结论分别记录。

已先在聊天给Claude完整任务：按P5方案做11块活动踏板及必要框架，原梯先展开/踏板后展开，收回反序，独立踏板0..1，保留原端点和闭合外轮廓。备用同包真实踏面简单盒与通行表，不用隐藏斜坡。≤1800新增面/0纹理/2CPU图/2次尝试；无扶手、灯带或其它精修。契约boarding-treads-main461。P4/P5保持冻结。正式桌面/编辑器仍448，不访问个人档，Unity保持。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN460 · 雪鸮驾驶仪表与风挡',block,identity='## MAIN461 · 雪鸮登船与驾驶座交互')
print('P5 identity registered, next author task written')

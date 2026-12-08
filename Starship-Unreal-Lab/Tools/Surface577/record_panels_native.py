"""Record new native evidence and the bounded glass experiment without claiming release."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,A,E,read,write,ref,sha
sys.path.insert(0,str(L/'Tools/Workflow'))
import shared_markdown as md

P=A/'ART-K01-01-exterior-refinement-v1/candidate-large-panels-p2'
O=E/'large-panels'
assert read(O/'native-verification.json')['passed'] and not read(E/'glass-probe/review.json')['visualAccepted']
receipt=L/'Docs/ArtContracts/ART-K01-01-large-panels-main577-review.json'
assert not receipt.exists()
write(receipt,dict(package=str(P),packageSha256sums=sha(P/'SHA256SUMS.txt'),status='Engineering correction native passed; ordinary whole-ship review pending',
    authorGeometryAttempts=1,additionalAuthorAttemptAllowed=False,
    issues=[dict(id='E577-02',file='fbx/part_02484.fbx',metric='Return-face winding and outward normal',
        observed='283 return triangles have negative geometric-normal dot relative to their source faces and inverted imported normals.',
        expected='All new return triangles preserve source-facing winding; imported normals agree with corrected geometry.',
        resolution='Fixed in an engineering copy; vertex positions, panel geometry, UV associations, materials unchanged.',evidence=ref(O/'winding-failure.json')),
        dict(id='N577-precision',metric='Untouched corner attributes',observed='Positions exact; normals and UVs rounded to 12 decimal places, maximum ~5e-13. Not bitwise-identical arrays.',blocking=False)],
    correction=ref(O/'corrected/correction.json'),cpu=ref(O/'cpu-corrected.json'),native=ref(O/'native-verification.json'),
    unrealVerified=True,gpuVerified=False,installed=False,authorPackageChanged=False,
    authorNext='保持冻结包；工程已处理导出绕序，不重做造型、不重渲或重包。等待两档普通实拍结论。'))
block='''MAIN577 工程补充 N577-17：用户额外批准的一版12cm大块面candidate-large-panels-p2已交（de737cda，22文件，7443三角/+464）。全包身份通过；独立检查发现283个收边三角绕序与法线同时朝内（E577-02），不是新造型问题。工程在包外仅交换这些面的角点次序、反转法线并保持UV/切线角点关联，修正版FBX为5b48a588；原作者64b6f015与冻结包未动，不追加一次造型尝试。

修正后独立复算：最大内凹12.00000000014cm、6890个未改面位置逐角点保持、周界/271条开放边/五槽保持。作者称属性逐角点相同需勘误：旧法线与UV经过12位小数舍入，最大约5e-13，不是位相同。隔离导入并重开已通过，7443面/两层UV/五槽/原碰撞设置保持，原生位置误差0.000104cm、最小法线方向点积0.999979；UV0按现装半精度一致，未宣称原生逐角点UV1导出验证。回执large-panels-main577-review、Surface577/large-panels/各报告留证。普通r7两档整船实拍尚待完成，桌面仍r6。

玻璃补充诊断结束：现装已为SurfacePerPixelLighting；只在测试客户端将Lumen前层反射0→1，同光照/曝光/机位720两组。整船变化小，驾驶座反而有模糊反光，停止不接入、不加1080重复诊断，正式材质/照明未改。Surface577/glass-probe/review.json明确test-only及负结论。个人档未访问、Unity与冻结包不动；整体六方向目标继续。
'''
current='**当前有效状态（N577-17，2026-11-16）**：桌面MAIN577 r6保持。12cm大块面候选已交；工程隔离副本修正283个反向收边面后，CPU与原生重开通过，正做普通r7两档整船验收。新增玻璃反射诊断无收益，停止不接入；冻结包不改、不要求作者重出，整体目标未完成。下方旧记录按时序保留。'
for p in (L/'Docs/ArtRequests.md',A.parents[1]/'docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-17：')
    raw=p.read_bytes();s=raw.decode('utf8');lines=s.splitlines();old=next(x for x in lines if x.startswith('**当前有效状态（N577-16'))
    assert s.count(old)==1;md.atomic_write(p,md.crlf(s.replace(old,current,1)),expected=raw)
print('N577-17: corrected native hull accepted, ordinary review pending; glass diagnostic rejected.')

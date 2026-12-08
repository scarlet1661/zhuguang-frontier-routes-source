import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel461'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,crlf
def ref(p):return dict(path=str(p),sha256=sha(p))
C=read(E/'native-current.json');N=Path(C['folder']);R=read(E/'player-results.json')
assert C['passed'] and R['passed'] and read(N/'host-restored.json')['passed'] and C['productionSourceHashes']==sources()
for name,digest in C['inputs']['candidate'].items():assert sha(T/name)==digest
A=E/'liner-native';assert read(A/'assets.json')['passed'] and read(A/'geometry-review.json')['passed']
safety=[]
for folder in (N,A,Path(R['mainFolder'])):
    for p in folder.glob('*-safety.json'):
        x=read(p);assert x['exitCode'] in (0,7) and x['windows']==x['endpoints']==0;safety.append(ref(p))
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p5-window-liner'
assert sha(P/'SHA256SUMS.txt')==read(E/'liner-registration.json')['sha256']
v=read(P/'reports/visibility.json')['perHeadYaw']
coverage=[dict(yaw=k,before=x['before']['glassClear'],after=x['after']['glassClear'],netAdditionalBlocked=x['before']['glassClear']-x['after']['glassClear'],source='author CPU samples, native geometry imported; no additional ray rerun') for k,x in v.items()]
review=dict(task='MAIN461',passed=True,status='isolated actual player boarding and seat interaction accepted; full client composition still pending',
    native=ref(E/'player-results.json'),inputs=ref(N/'input-hashes.json'),imports=ref(A/'assets.json'),geometry=ref(A/'geometry-review.json'),authorIdentity=ref(E/'liner-registration.json'),preservedFailures=R['preservedFailures'],
    checks=R['checks'],writes=R['writes'],nativeSafety=safety,images=read(E/'figures/index.json'),cleanup=[ref(E/'cleanup.json'),ref(E/'cleanup-orbit.json')],cleanupBytes=int(read(E/'cleanup.json')['bytes']+read(E/'cleanup-orbit.json')['bytes']),reuseProof=R['reuseProof'],
    authorDecisions=dict(region='Accept X984..990 inner front-edge closure, within existing outer hull. No silhouette changes.',
      reportCorrection='README 26 / 206 are rays blocked by new liner/reveal, not net additional blockage. Net is 6 forward / 33 each side from visibility.json; no repack needed.',
      nativeGeometry='3482 triangles, original four slots/two UVs, no automatic collision; author visible benefit localized and sufficient to proceed to final GPU review.'),
    coverage=coverage,authorBlockingRepairs=[],remaining=['Full client startup and active-vessel actor selection, all existing cargo/robot/port hooks on C03','Ship-specific physical wall terminals/kit locker bindings before exposing those interactions','Same-client GPU glass, fonts, screen lower margin and seam lighting, then desktop publication'],
    installed=False,gpuVerified=False,playable=False,desktop=448,editor=448,personalSaveAccessed=False,authorFlagsUnchanged=True,hostRestored=True,noBackgroundTests=True,
    claudeContract=ref(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-treads-main461.json'))
write(E/'review.json',review);write(L/'Docs/ArtContracts/ART-SHIP-C03-player-main461-review.json',review)
C.update(hostRestored=True,noBackgroundTests=True,scope='Orbit-only final probe; combined C03 and K01 results in player-results.json',combined=ref(E/'player-results.json'));write(E/'native-current.json',C)
block='''## MAIN461 · 雪鸮登船与驾驶座交互（Codex，2026-11-11，隔离原生通过）

复用MAIN460风挡/仪表和MAIN453–459几何、装卸、机器人与换船事务，只补实际AWayfarerCharacter的船型座位坐标与Runtime E目标。真实角色从地面经现有登船斜板、内门、七级台阶走到座椅侧方；看向且可达才入座，眼位为(842,0,220)+泊位偏移。外视返回保持入座，暂停不交互；原站位被占用时不离座，移开后恢复。座位及返回点随船型坐标，红隼原眼位保留。屏幕和工作台布局不变，不显示仍未绑定的红隼旧物理终端。无存档写入/状态变更。

实测外视坐标暴露镜头被自身船壳拉进船内；修正相机查询只忽略本船，平滑/原相机均恢复3100cm外视距离，外部障碍仍缩短镜臂，回座眼位不变。只补相机分支，反向该一行后的候选SHA与先前登船证据完全一致，其余不重跑。两次夹具失败保留：无本地玩家的控制器不推进移动；红隼回归误放在雪鸮碰撞内。分别修测试入口和只测红隼的空场景后通过，未为此改游戏移动规则。

P5内侧收边7ae54f2d…22文件已逐文件核对，只导入并重开Interior一件3482面、四槽/两UV/法线绕序通过，位置差0.000128949cm、法线0.330668°。接受X984–990内侧前端6cm收边为局部闭合；不改变船壳轮廓。作者CPU对照已审，收益局限窗框内侧，未重复射线整套；README的26/206是新内壁遮挡数，净新增遮挡按visibility.json为6/33，不要求重包。GPU接缝、玻璃及仪表字体仍待完整客户端。

已先在聊天给Claude完整下一任务并落boarding-treads-main461契约：11块活动踏板及必要框架，旧梯先展开、踏板后展开，收回反序；独立踏板0..1且支持停止/反向，保留旧端点和闭合轮廓。≤1800新增面/0贴图/2CPU图/2次尝试；备用同包真实踏面简单盒和通行表，不用隐藏斜坡、不扩扶手等精修。P4/P5保持冻结，N374-01留实际UI11。

范围是实际玩家类在原生组合场景中操作，不是完整客户端已能选船。正式源码、桌面/编辑器仍448，C03 Playable=false。下一工程为启动/换船时船型Actor、装卸/机器人/港口的完整装配及同版实拍，不再重复独立模块检查。回执Vessel461/review.json与player-main461-review；所有宿主恢复、零窗口/端点/OS输入，不访问个人档，Unity/冻结包保持，重复回退按SHA清理，唯一回退与失败证据保留。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN461 · 雪鸮登船与驾驶座交互','## MAIN460 · 雪鸮驾驶仪表与风挡',block)
    assert p.read_bytes()==crlf(p.read_bytes())
print('MAIN461 reviewed; desktop remains 448 until complete client acceptance')

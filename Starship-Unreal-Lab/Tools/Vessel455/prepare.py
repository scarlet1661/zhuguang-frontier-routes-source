"""Create the incremental cargo candidate, retaining author assets and prior evidence."""
import sys,shutil,json
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel455'
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before
E.mkdir(parents=True,exist_ok=True)
for origin,names in [('Cargo451',['Public/WayfarerCargo.h','Private/WayfarerCargo.cpp','Public/WayfarerCargoPresentation.h','Private/WayfarerCargoPresentation.cpp','Public/WayfarerVessel.h','Private/WayfarerVessel.cpp']),('Vessel454',['Private/WayfarerVesselInterior.h','Private/WayfarerVesselInterior.cpp'])]:
 for name in names:
  target=HERE/'candidate'/name
  assert not target.exists(),target
  target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/'Tools'/origin/'candidate'/name,target)
runner=(LAB/'Tools/Vessel454/verify.py').read_text(encoding='utf8')
runner=runner.replace('Vessel454','Vessel455').replace('MAIN454','MAIN455').replace('WF454','WF455')
runner=runner.replace("rover='--rover' in sys.argv","rover=False")
runner=runner.replace("read(E/'native/assets.json')","read(LAB/'Automation/Evidence/Vessel454/native/assets.json')")
runner=runner.replace("E/'scene.json'","LAB/'Automation/Evidence/Vessel454/scene.json'").replace("E/'oracles.json'","LAB/'Automation/Evidence/Vessel454/oracles.json'")
runner=runner.replace("scene=sha(LAB/'Automation/Evidence/Vessel454/scene.json'),oracles=sha(LAB/'Automation/Evidence/Vessel454/oracles.json')","scene=sha(LAB/'Automation/Evidence/Vessel454/scene.json'),routes=sha(E/'routes.json')")
runner=runner.replace("env['WF455_BINDINGS']=", "env['WF455_ROUTES']=str(E/'routes.json')\n    env['WF455_BINDINGS']=")
runner=runner.replace('Incremental parent transforms and actual geometry contacts for new gear and ramps; no prior walking/UI/transactions rerun. No save access or GPU.','Actual C03 loaded cargo loop, ramps/lift interlocks and surface following. Existing 451 transaction and 453 walking evidence reused. No personal saves or GPU.')
(HERE/'verify.py').write_text(runner,encoding='utf8',newline='\n')
block='''## MAIN455 · 雪鸮实物装卸与坡边联动（Codex，2026-11-11，进行中）

上轮已完成新增机构与坡边试件验收，两处模型干涉交Claude按MAIN454三件范围返修；新源目录已存在，未发现新冻结候选。本轮继续工程可独立推进部分：复用Cargo451四货位队列和Vessel454实际船体/货梯/三坡边，接搬运车随坡俯仰横滚、托盘水平与货梯顺序，原生无图形验证整批32U装入/卸出、阻挡恢复和最后归位。只验新增实际几何路径，不重复旧UI/经济事务/已验走路。

独立瞬态场景，无个人存档访问、GPU、窗口或键鼠；正式源码/桌面/编辑器保持448。作者MAIN454修内衬与前架门的范围不变，不重复派工或出包。结果与具体阻断完成后补回本段。

'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
 insert_before(p,'## MAIN454 · 雪鸮起落架与货梯机构增量',block,identity='## MAIN455 · 雪鸮实物装卸与坡边联动')
print('MAIN455 isolated candidate and progress entry created')

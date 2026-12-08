"""C03 work-site adapter; keep published K01 and authored resources unchanged."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel458';E.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1'
sites=read(P/'data/robot-contact-sites.json');write(E/'sites.json',sites)
for rel in ['Private/WayfarerEngineerPawn.cpp','Public/WayfarerEngineerPawn.h']:
 p=T/'candidate'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():p.write_bytes((LAB/'Tools/Vessel456/candidate'/rel).read_bytes())
p=T/'verify.py'
if not p.exists():
 s=(LAB/'Tools/Vessel456/verify.py').read_text('utf8')
 s=s.replace('Vessel456','Vessel458').replace('MAIN456','MAIN458').replace('WF456','WF458')
 s=s.replace("    for p in (HERE/'candidate').rglob('*'):","    for p in (LAB/'Tools/Vessel456/candidate').rglob('*'):\n        if p.is_file():q=host/src/p.relative_to(LAB/'Tools/Vessel456/candidate');changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)\n    for p in (HERE/'candidate').rglob('*'):")
 s=s.replace("    env['WF458_RETURN_ONLY']='1' if '--return-only' in sys.argv else '0'", "    env['WF458_SITES']=str(E/'sites.json')")
 s=s.replace("Only C03 robot navigation, wheel support, berth fold, pause and yield. Reuse geometry/cargo; no save writes or GPU.","C03 two cooling service contact poses, interrupted/released work and return. Reuse prior navigation/geometry; no gameplay repair progress, saves or GPU.")
 s=s.replace("scene=sha(LAB/'Automation/Evidence/Vessel455/repair-scene.json')", "sites=sha(E/'sites.json'),reusedCandidate={str(p):sha(p) for p in (LAB/'Tools/Vessel456/candidate').rglob('*') if p.is_file()},scene=sha(LAB/'Automation/Evidence/Vessel455/repair-scene.json')")
 p.write_bytes(s.encode('utf8'))
block='''## MAIN458 · 雪鸮机器人检修接触适配（Codex，2026-11-11，进行中）

上轮真实增量：港口隔离通行、货梯r1开槽和8支承实际装卸已验；本轮不重复。只补现有机器人工作动作按船型工位取站位/朝向/接触点，验证两制冷柜的到位伸臂、暂停、接手收臂、返回；动作不改，接触表现不自行产生维修进度或写存档。Tools/Vessel458隔离候选，复用Vessel456路网及Vessel455相同柜体，MAIN457驾驶仪表作者任务不变，无需重发提示词。无GPU/窗口/OS输入；桌面448、个人档、Unity、冻结包保护不变。

'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
 insert_before(p,'## MAIN457 · 雪鸮港口停泊基准与净空',block,identity='## MAIN458 · 雪鸮机器人检修接触适配')
print('prepared contact adapter')

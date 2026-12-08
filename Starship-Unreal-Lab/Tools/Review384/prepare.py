"""Record the bounded production integration before changing source."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
ART=LAB.parent/'Starship-Interior'
OUT=LAB/'Automation/Evidence/Review384'
paths=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/'+p for p in (
    'Public/WayfarerCargoPresentation.h','Private/WayfarerCargoPresentation.cpp',
    'Private/WayfarerCargoStraps384Audit.inl','Private/WayfarerAssets382Audit.inl')]
assert not (OUT/'before.json').exists()
OUT.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,'-B','Tools/Workflow/plan.py',*paths,'--release'],cwd=LAB,check=True)
shutil.copy2(LAB/'Automation/Evidence/Workflow290/current-test-plan.json',OUT/'test-plan.json')
before={}
for rel in paths:
    p=LAB/rel
    if p.exists():
        dest=OUT/'backup'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
        before[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
(OUT/'before.json').write_text(json.dumps(before,indent=2),'utf-8')
section='''## MAIN384 · 六段固定绑带正式接入（Codex，2026-11-06）

接续MAIN383已验收范围：仅cpart_00470–00475的组件使用一个GC持有、可复用的私有MID，继承原MI_cmat_0004，只改Tint与Broad。不改变共享132件材质、几何、纹理、货签、碰撞、存档或玩法。作者candidate-p0与箱壳/护边停止结论不变。

Codex独占CargoPresentation及专项验收、Tools/Review384；先原生NullRHI验证固定/松开、装卸全程、MID复用与垃圾回收、清空残留；再普通Shipping货运/航行/两档F12画面，通过后更新桌面。开工endfield.exe正在运行，即使GPU低负载也不启动图形；保留MAIN382桌面。个人档/Unity/冻结包不访问或修改。当前分支沿MAIN383，其它未提交工作保持；本轮待提交。

**给Claude**：继续MAIN383契约ART-UI-12-patrol-practice-main383.json：紧凑演练HUD为主要阶段，同演练暂停/接应成功/错过结果页为独立备用，合并一次交付。绑带、箱壳、窗柱、货签和三灯无新返修，不重渲、不重包。N374-01仍随下一次实际UI-11交付。

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    text=p.read_text('utf-8-sig');at=text.index('## MAIN383')
    assert '## MAIN384' not in text
    p.write_text(text[:at]+section+text[at:],'utf-8')
print(OUT)

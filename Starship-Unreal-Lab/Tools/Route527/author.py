import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];W=L.parent;P=W/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1';E=L/'Automation/Evidence/Route527'
sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
contract=L/'Docs/ArtContracts/ART-SHIP-C03-side-liner-main527.json';assert not contract.exists()
refs=[P/'candidate-p26-forward-liner/SHA256SUMS.txt',P/'candidate-p26-forward-liner/data/residual-paths.json',P/'candidate-p26-forward-liner/fbx/SM_C03_ForwardLiner.fbx',P/'candidate-p24-cockpit-joints/fbx/SM_C03_CockpitClosure.fbx',P/'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx',P/'candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx',P/'staging-p0/fbx/SM_C03_Glass.fbx',L/'Automation/Evidence/Cabin526/originals-for-claude.json',L/'Automation/Evidence/Cabin526/terminal/shipping/1080/approach.png']
sources=[L/'Content/Vessels/C03/bindings.json',L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlightVisuals.cpp',L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlightVisualState.cpp',L/'Tools/FlightVisuals237-materials.py',L/'Tools/Flight292/material.py']
write(contract,dict(task='MAIN527 P27',authorWorkAuthorized=True,goal='Close the evidenced starboard-side cockpit cavity without revising accepted P24/P26 geometry',sources=[dict(path=str(p),sha256=sha(p)) for p in refs],
 output=str(P/'candidate-p27-side-liner'),source=str(P/'source-p27-side-liner'),
 main=dict(addOnly='SM_C03_StarboardLiner',boundsCm=dict(x=[925,965],y=[245,285],z=[128,162]),rule='Follow real opaque hull inner surface; bounds are maxima, not a filled box. No camera-facing masks or glass blockage.',maxTriangles=96,uvLayers=2,slot='mat_0028',material='/Game/Wayfarer/Inspection517/C03Cockpit/Materials/MI_C03_Cockpit517_mat_0028',uvReuse='P24 swatch',newTextures=0,collision='none',mechanisms='none',lighting='unchanged',
  protected=['all old meshes including P24 and P26','silhouette','glass and seated +/-30-degree clear views','screens and supports','console and seat','walking routes'],
  minDelivery=['one FBX and editable source','assembly/material/rollback','seam and protected-sightline checks','at most one 720p approach pair; explicit backface-culling policy'],
  stop='At most two justified attempts. Stop if no normal-view benefit, changes to old assets or out-of-bounds geometry are required. No third attempt.'),
 backup=dict(type='read-only current glass/quantum occlusion mapping',sources=[dict(path=str(p),sha256=sha(p)) for p in sources],required=['C03 glass assets, slots and material references','quantum coordinate transform, depth-test/depth-write and visibility/view conditions','Separate source-confirmed facts from native material state still to inspect'],delivery='One page plus one mapping JSON in same handoff; no renders, assets, code changes, new shader or re-created effects'),
 engineering=dict(P26='CPU review passed; native import and ordinary-client visuals pending, not installed',remaining='Right-front triangle outside P26 is the new scope; no re-open of stopped P24 attempts',GPU='handled by Codex'),flags=dict(installed=False,unrealVerified=False,gpuVerified=False)))
write(L/'Docs/ArtContracts/ART-SHIP-C03-forward-liner-main527-cpu-review.json',dict(task='MAIN527 review MAIN526 P26',package=str(P/'candidate-p26-forward-liner'),packageSHA256SUMS=sha(P/'candidate-p26-forward-liner/SHA256SUMS.txt'),cpuReview=str(E/'p26-cpu-review.json'),cpuSHA256=sha(E/'p26-cpu-review.json'),cpuPassed=True,authorRepairRequired=False,nativeImportPending=True,gpuPending=True,installed=False,limitations=['P26 closes only in-bounds paths; remaining right-side gap has separate P27 scope','Geometry routine reuses reviewed author triangle test; independent implementation not claimed','CPU images not engine acceptance'],nextContract=str(contract)))
note='''P26已在本轮交齐：f80dc33a…、34文件，工作区SHA/156三角/两UV/绕序法线/原范围通过；在实际FBX上复用已审三角相交算法复算周边五件，零穿插/共面，40+2接触，见Route527/p26-cpu-review.json。不是原生/GPU通过，尚未安装。CPU对照可见仪表间缝封住；右前小三角在X940–960，仍在已装MAIN526实拍中，单列未完成。

已先在聊天给Claude完整P27提示词并落ART-SHIP-C03-side-liner-main527.json：只新建右舷侧内衬，X925–965/Y245–285/Z128–162、≤96三角、同P22材质、零贴图/碰撞，所有旧件冻结，最多一对720/两次。独立备用只读现装C03玻璃与量子层的资产/深度/视角可见映射，一页一表，无渲染或资源改动。P26无需返修/重包，后续原生按新增风险验收。

航线观察首次编译误用弱指针bool转换，已改IsValid；原失败保留normal，新构建normal-r1。仅审计入口，未改运行玩法或桌面。

'''
for p in (L/'Docs/ArtRequests.md',W/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN526 · 驾驶区最终配光与机头内衬收口',note,identity='P26已在本轮交齐：f80dc33a')
print('P26 CPU receipt and P27 bounded main/backup written; prompt already given.')

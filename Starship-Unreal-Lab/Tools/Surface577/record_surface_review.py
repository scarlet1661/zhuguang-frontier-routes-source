"""Record the failed visual gate without changing frozen bytes or the desktop."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import shared_markdown as md,handoff
from Surface577.check import metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def main():
 identity=read(E/'normal/plan.json')['normalExecutableSHA'];images=[]
 for h in (720,1080):
  rec=E/f'normal/client{h}.json';r=read(rec);assert r['passed'] and r['pid'] is None and r['sha256']==identity
  out=Path(r['output']);m=read(out/'phase-108.json')['presentationMetrics'];metrics(m)
  for sample in m['samples']:
   p=out/sample['file'];images.append(dict(height=h,state=p.stem,path=str(p),sha256=sha(p),sourceReceipt=str(rec)))
 observed=dict(passed=False,directlyInspected=True,sha256=identity,images=images,
  runtimeFlowPassed=True,nativeGeometryPassed=True,visualGate='changes-required',
  observations=['Both resolutions: fine folds and sharp intersecting ridges cover most natural rock, especially lower near-exterior and the berth wall.',
   'Original low-resolution smear is reduced, but the new nearly uniform crumpled pattern does not yet establish convincing larger rock surfaces.',
   'No route/query failure, new gap or exposure change observed in these eight frames; do not repeat geometry/native tests if their bytes stay unchanged.'],
  diagnosis='Texture/source inspection points to the per-Voronoi-block tilt height and its derived normal map; this is a source inference, not an isolated flat-normal render proof.',
  installed=False,desktopVersionRetained='MAIN576 r3')
 write(E/'visual-observations.json',observed)
 write(E/'originals-for-claude.json',dict(task='MAIN577',ordinaryClient=True,sha256=identity,images=images,
  syntheticSave=True,visualReview=str(E/'visual-observations.json'),visualAccepted=False))
 adoption=read(E/'frozen-adoption.json')
 receipt=L/'Docs/ArtContracts/ART-WORLD-14-surface-main577-review.json'
 repair=dict(id='E577-01',file='textures/T_W14_RockFace_N.png; source/s5_texture.py (per-block tilt / height -> normal)',
  actual='Normal near-exterior/berth views in both resolutions show pervasive small angular folds, including the lower natural surface; sharper than baseline but visually crumpled.',
  expected='Readable larger coherent rock faces, sparse directional joints and subdued secondary texture at unzoomed 720/1080. No whole-surface mosaic of sharp folds. Preserve original mean tone, geometry, UV, cut-face material and scene lighting.',
  scope='One remaining attempt, new incremental directory. Adjust natural-rock textures only; BC/ORM only if necessary to keep layers coherent. Do not change frozen FBX or replay geometry checks for identical bytes.')
 write(receipt,dict(packageSha256sums=adoption['packageSha256sums'],status='CPU/native/ordinary route passed; visual rejected, not installed',
  allowedNext='E577-01 texture-only second attempt, then queued K01 upper-fore-hull task and read-only shoulder backup.',
  blockingAuthorRepairs=[repair],evidence=str(E/'originals-for-claude.json'),installed=False,unrealVerified=True,gpuVerified=False))
 handoff.record(Path(adoption['package']),adoption['packageSha256sums'],receipt=receipt)
 prompt='''MAIN577 E577-01：candidate-surface-p1（54120eae）几何与原生导入通过，但普通720/1080实拍满面细碎折纹，局部像揉皱的纸，未安装。先读ART-WORLD-14-surface-main577-review.json和Surface577/originals-for-claude.json。
第二次只调整自然岩贴图，优先检查s5_texture.py逐块倾斜高度与法线生成：保留较完整的岩面、少量有走向的节理和大断面，压低遍布整面的碎折线。网格、UV、切削面、轮廓、碰撞、曝光与共享材质不变。新目录交最小贴图增量，一组720同机位对照，标CPU；原候选不动，不重复几何/原生检查。第二次无明确收益即停；若必须改网格先报告，不扩大范围。
备用candidate-connections-p1（2b97f8ca）工程已收到并完成原件/增量身份检查，继续原生验收。上述返修后按已发ART-K01-01-hard-surface-main577.json推进前壳主项和动力肩只读备用；已定范围不重开。'''
 (E/'claude-surface-repair.txt').write_bytes(prompt.encode())
 block='''MAIN577 工程补充 N577-06：母岩candidate-surface-p1已冻结（54120eae，27文件），网格dbebc1ed及三贴图与此前工程快照一致；复用独立几何与隔离原生重开结果，无重复导入。材料实例仅工程路径映射为Surface577根目录，参数相同。普通MAIN577（db4e2ac9）720/1080自然北辰→砾环、query和8张同位对照均跑完，两个进程退出。

视觉未通过：旧贴图糊面有所改善，但新自然岩表面细碎硬折纹遍布，近进近下缘与靠泊后墙有揉纸观感。按E577-01发唯一剩余一次贴图定向返修，优先逐块倾斜高度/法线；这是源码推断，未冒称平法线诊断证明。网格/UV/切面/曝光保持，新目录最小增量；不改冻结包、不安装本候选，桌面仍MAIN576 r3。回执ART-WORLD-14-surface-main577-review.json；原图/SHA见Surface577/originals-for-claude.json。提示词已先在聊天给出，随后继续已排红隼阶段，不无限精修。

设备接合备用candidate-connections-p1同时已交（2b97f8ca）：新增1064三角，旧140/384三角的角点、法线、UV与槽位保持，包络无扩张；仅这部分CPU通过，原生/视觉待验。首次工程误用了禁止点UV的岩体读取器，已改用这些设备原来验收的解析器，未放宽既有岩体检查或修改作者文件。所有个人档、Unity与冻结包不动。
'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
  md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-06：')
 print('Visual gate held; exact originals and one remaining texture attempt recorded.')
if __name__=='__main__':main()

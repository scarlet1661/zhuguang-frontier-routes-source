"""Record reviewed originals and isolated acceptance; never install author assets."""
import hashlib,json
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
ROOT=LAB.parent
OUT=LAB/'Automation/Evidence/Review381'
def read(p):return json.loads(p.read_bytes())
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')

def main():
 frozen=read(OUT/'frozen.json');pkg=Path(frozen['package'])
 assert sha(pkg/'SHA256SUMS.txt')==frozen['sha256']
 assert all(sha(pkg/n)==h for n,h in frozen['files'].items())
 original=LAB/'Content/Wayfarer/Meshes/batch_010_part_01838.uasset'
 rollback=OUT/'rollback'/original.name
 assert sha(original)==sha(rollback)=='ca6d3a4184c2db01356a6ff03aa91745e7721fe6fcb47bda4c9fbd9bd52abd91'
 images=[];builds={}
 for series in ['shipping','detail']:
  b=read(OUT/series/'build.json');binary=OUT/series/'WayfarerCandidate-Win64-Shipping.exe'
  assert b['testOnly'] and b['hostRestored'] and not b['installed'] and sha(binary)==b['sha']
  assert all(sha(LAB/'Plugins/WayfarerRuntime/Source'/n)==h for n,h in b['productionSources'].items())
  builds[series]=b['sha']
  for height in [720,1080]:
   folder=OUT/series/str(height);s=read(folder/'status.json')
   assert s['passed'] and s['sha256']==b['sha'] and s['height']==height and s['pid'] is None
   assert s['nativeWindows']==0 and not s['osInput'] and not s['personalSaveAccessed']
   report=read(folder/'phase-108.json');assert report['passed'] and report['actualPackagedClient']
   samples={x['file']:x for x in report['presentationMetrics']['samples']}
   for name,h in read(folder/'originals.json').items():
    p=folder/name;assert sha(p)==h
    sample=samples[name]
    excluded=name.startswith('full-length-')
    images.append(dict(path=str(p),sha256=h,height=height,exeSHA256=b['sha'],series=series,
      camera=sample['camera'],rotation=sample['rotation'],fov=sample['fov'],candidate=sample['candidate'],
      acceptedVisualEvidence=not excluded,exclusion='椅背遮挡；改用detail/full-left与full-right' if excluded else None))
 write(OUT/'originals-for-claude.json',dict(task='MAIN381',scope='Actual isolated Shipping; synthetic save and fixed observer, not production installation',builds=builds,images=images))
 widths=read(OUT/'screen-width-samples.json');assert widths['maxSampleIncrease']<=0
 native=read(OUT/'native-buffer-review.json');assert native['passed']
 receipt=dict(task='MAIN381',resource='OPT-02 C-prime',resourceAccepted=True,isolatedNativeVerified=True,
  isolatedGpuVerified=True,installed=False,authorFrozenFlagsUnchanged=True,source=str(pkg),sourceSumsSHA256=frozen['sha256'],
  scope='Only four old triangles replaced by forty closed-section triangles; original 102 retained; part_02460 untouched',
  native=native,builds=builds,evidence=dict(originals=str(OUT/'originals-for-claude.json'),widthSamples=str(OUT/'screen-width-samples.json')),
  observations=['两档正视、左右转头、上下接头和外视对照未见新增露缝或穿插；C′侧面和倒角使窗柱具有厚度。',
   '实拍每侧五行、两档共20处亮带宽度采样均不大于原件；该有限采样包含未改亮边，不作为连续数学证明。',
   '原full-length机位被椅背遮挡，四张图不计通过；另用驾驶座左右转头/抬头补拍可见全长与上接头。',
   '下端新增封口位于遮光罩之后；判断正常可见接头无新增露出，不声称透视看到了遮挡后的全部表面。',
   '组件材质、碰撞、投影、其它网格与合成会话受保护；替换前后即时变换相同，结束恢复原件。'],
  limitations=['脚本固定观察者实拍，不是人工驾驶全流程；没有安装到正式Content或桌面。',
   'NullRHI下旧cook不保留RenderData，本方CPU图形探针不适用；不计通过，资产CPU与真实GPU结论分别记录。'],
  integration=dict(owner='Codex',authorNewFilesRequired=[],existingFiles=['fbx/batch_010_part_01838.fbx','manifest.json','SHA256SUMS.txt'],
   preserve=['原102面','mat_0202 / MI_mat_0202','两UV层','原坐标和组件变换','NoCollision与原投影','part_02460与玻璃密封件'],
   rollback=dict(path=str(rollback),sha256=sha(rollback)),productionTarget=str(original)),
  authorRepairItems=[],nextAuthor='无需返修、重渲或重包。既有FBX与清单足够定向接入；等待工程正式安装。')
 write(LAB/'Docs/ArtContracts/ART-OPT-02-struts-main381-review.json',receipt)
 mapping=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-REPLACE-MAP-20261106/replacement-map.json'
 initial=read(OUT/'replacement-map-review.json');assert sha(mapping)==initial['sha256']
 allowed={'Starship-Unreal-Lab/Docs/ArtRequests.md','Starship-Unreal-Lab/Docs/美术资源与优化清单.md'}
 changes=[]
 for n,h in initial['references'].items():
  actual=sha(ROOT/n)
  if actual!=h:assert n in allowed;changes.append(dict(path=n,before=h,after=actual,reason='本轮按用户要求更新验收状态'))
 write(OUT/'closeout-protection.json',dict(passed=True,mapSHA256=sha(mapping),references=len(initial['references']),authorizedBasisUpdates=changes,
   originalAssetSHA256=sha(original),rollbackSHA256=sha(rollback),productionSourceUnchanged=True,authorPackageUnchanged=True,
   originalFrames=len(images),excludedSeatOccludedFrames=sum(not x['acceptedVisualEvidence'] for x in images),installed=False))
 print(json.dumps(dict(accepted=True,images=len(images),authorRepairItems=[],installed=False)))

if __name__=='__main__':main()

from pathlib import Path
import json,math,hashlib
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/MiningTrial277-20261031'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,r):p.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=read(OUT/'run.json');assert s['passed'] and s['inputsUnchanged'] and s['productionUnchanged'] and s['trialMeshesUnchanged']
e=Path(s['evidence']);reports=e/'trial/reports';native=read(OUT/'native-run.json');assert native['passed'] and native['productionUnchanged']
basis=read(Path(native['evidence'])/'basis-comparison.json')
def checks(n):return {c['check']:c for c in read(reports/n)['checks']}
baseline=checks('trialcheck.json');negatives=[]
for mutation,key in [('border','borderIdentity'),('height','heightVsLod0'),('pitface','pitFaceAngle')]:
 c=checks('trialcheck-neg-'+mutation+'.json');assert not c[key]['ok']
 if mutation=='height':
  old=baseline[key]['detail']['LOD2']['natural']['maxM'];new=c[key]['detail']['LOD2']['natural']['maxM'];assert old<=1.2<new
  detail=dict(baselineNearLod2MaxM=old,mutatedNearLod2MaxM=new,limitM=1.2,independentOfExistingFarFailure=True)
 else:
  assert baseline[key]['ok'];detail=dict(baselinePassed=True,mutationFailed=True)
 negatives.append(dict(mutation=mutation,check=key,passed=True,detail=detail))
budgets=read(reports/'budget-proposal.json');bad=[m for m in basis['meshes'] if not m['passed']]
assert [m['name'] for m in bad]==['SM_W03_Near_NE_LOD0','SM_W03_Near_NE_LOD1']
focal=1920/(2*math.tan(math.radians(52/2)))
screen=[]
for lod,d in ((1,30000),(2,100000)):
 err=baseline['heightVsLod0']['detail']['LOD'+str(lod)]['far']['maxM']
 screen.append(dict(lod=lod,referenceMinDistanceM=d,measuredRasterErrorM=err,centralProjectionEstimatePx=focal*err/d,targetPixelError=1.0))
repair=dict(id='E277-01',blockingFor='formal P1 terrain/tangent-space materials',
 files=[dict(file='fbx/'+m['name']+'.fbx',sourceSha256=sha(e/'trial/fbx'/(m['name']+'.fbx')),badVertices=m['badBasisFirst']) for m in bad],
 observed='源FBX和原生缓冲各有一个零长度切线，UE报近零切线/副法线；不是90度旋转问题，零向量的角度未定义。',
 source='source-p1terrain/w03p1_terrain.py: uv_box/export_fbx；只在新版本目录修正导出切线与局部UV分支处理，保留原作法线。',
 target=dict(zeroTangentCount=0,finite=True,tangentLength=[.9999,1.0001],normalTangentAbsDotMax=.0001,nativeBasisAngularErrorMaxDeg=.02,noNewGeometryOrNormalChanges=True),
 restrictions=['不得改冻结包/run-09。','不得通过UE全局重算法线/切线、关闭法线贴图或屏蔽警告掩盖源数据。','保持位置、拓扑、材质、共享法线、边界和其余22件不变；如必须改局部UV，逐角列差异和理由。'])
contract=dict(id='ART-WORLD-03-terrain-trial-main277',task='MAIN277',status='trial-reproduced; formal terrain held for E277-01 and later GPU',
 basedOnCommit='08ad1e3',sourceReadmeSha256=sha(ART/'source-p1terrain/TRIAL-RESULTS.md'),
 frozen={folder:sha(ART/folder/'SHA256SUMS') for folder in ('staging-p0','prep-p1','staging-p1-material-sample')},
 decisions=dict(
  nearBudget=dict(accepted=True,LOD1=dict(SW=4500,SE=4550,NW=11150,NE=4650),LOD2=dict(SW=1850,SE=2250,NW=7000,NE=2450),totals=[24850,13550],totalCaps=[27674,13837],scope='下一版准备/候选预算；不改冻结prep。'),
  farLod=dict(choice='screen-error-and-distance',raiseBudget=False,acceptUnconditionally=False,
   budgetCaps=[17896,8948],reference=dict(viewportWidthPx=1920,horizontalFovDeg=52),switches=screen,
   distanceMeasure='相机到每块包围盒的最近距离，包含全部高度；不是站点/网格中心距离。',
   scaling='scale=max(1,widthPx/1920)*max(1,tan(26deg)/tan(hfovDeg/2)); 门槛乘scale；窄视野/4K只推远，不因720p/宽视角提前。',
   hysteresis='向低精度切换需超过1.10×门槛；回到高精度在低于门槛时立即切回。',
   fallback='港坪、步行、进近机位保持LOD0；视口/距离未知时保持LOD0；离开当地场景仍遵守原加载生命周期，不为展示LOD延长加载。',
   validation='30/100km为下一版CPU候选最早切换门槛，不是已安装的运行设置。1px要求同时检查实际投影及天际线，含42/52/76度与1080p/720p、边缘视角和门槛前后；8m栅格最大高度误差不是连续Hausdorff上界。超限时推远切换或保留高档，不能以本表估算冒充实测。',
   note='run-07 25256/10792面依然有10.3/13.8m最大误差，因此不选择只加面；当前不要求为极远处盲目加面。'),
  ramp=dict(candidateFadeM=10,acceptedForNextCandidate=True,installed=False,formalGeometryHeld=True,
   scope='只在坡道顶s>L+5m外侧渐出，s<=L+5保持P0；与正式P1一起审阅放行，现装不改。',
   target='无高度不连续，改动区坡度<=55度，平地保护区/坑位/港坪/接缝/太阳/碰撞不变；按当前局部候选只更新下一版prep的dumpTier3_toe一个参考点，记录0.351m变化。',
   caution='0.52m为有限采样间隔内的坡面高差，不能当作0.52m残余断崖或把数值直接写成零。'),
  importBasis=dict(settingsVerified=True,nativeReloadVerified=True,allNormalsMatch=True,allValidTangentsMatch=True,
   zeroTangentsAccepted=False,authorFix=repair['id'],precision='use_high_precision_tangent_basis=true; import normals AND tangents; recompute_normals=false/recompute_tangents=false',
   maxNormalAngularErrorDeg=max(m['maxNormalAngleDeg'] for m in basis['meshes']),maxValidTangentAngularErrorDeg=max(m['maxValidTangentAngleDeg'] for m in basis['meshes']),
   scope='独立24资产/重开，NoCollision，实际缓冲比对；未覆盖正式地形。无平滑组的24条提示另记，法线已实测保留，不因此重做全部网格。')),
 authorRepair=[repair],nonblockingImprovements=[dict(id='E277-N01',file='source-p1terrain/w03p1_trial_run.py negatives',
  change='高度反例除了exit=1和heightVsLod0，还应断言LOD2 natural由0.973m上升到1.997m且超过1.2m；避免原本远区超限掩盖反例未生效。本次独立差分已确认反例真实生效。')],
 allowedNext='小返修后立即继续矿港P1主任务的候选工具链：接预算、屏幕误差/切换验证和10m局部渐出，复用已交材质。只在新版本目录工作；正式LOD冻结/地形替换仍暂缓，不重出旧包。',
 unrealVerified=False,gpuVerified=False,installed=False,evidence=str(e))
review=dict(task='MAIN277',reproductionPassed=True,arrayComparison='24 meshes identical to run-09, including position/topology/normals/UV/material arrays',
 proposedBudgetChecks=[sum(c['ok'] for c in checks(f'lodcheck-proposed-LOD{lod}.json').values() if c.get('enforced',True)) for lod in range(3)],
 frozenBudget='LOD0 13/13; LOD1/2 12/13, only NW budget',baseline=baseline,negativeControls=negatives,
 nativeImportedAndReopened=24,nativeValidBasisMeshes=22,authorBlockers=[repair],gpuVerified=False,installed=False,terrainAccepted=False,
 productionUnchanged=True,personalSaveAccessed=False,unityChanged=False,authorFrozenPackagesUnchanged=True,
 concurrentChanges=read(e/'concurrent-author-changes.json'),gpuObservation=read(OUT/'gpu-observation.json'),
 testIncident='旧保护器误跟踪复用PID并尝试终止adb；实际用户影响未确认。已改为保留句柄/创建时间，4项无真实进程终止回归通过，余下检查已完成。',
 cleanup='MAIN276已清2.925GiB再生缓存；MAIN277保留用于定向返修对照的网格/原生资产/失败成功证据，无新编译缓存清理必要。')
write(OUT/'review.json',review);write(LAB/'Docs/ArtContracts/ART-WORLD-03-terrain-trial-main277.json',contract)
print(json.dumps(dict(reproduced=True,proposedBudgetChecks=review['proposedBudgetChecks'],native=24,basisValid=22,blocker='E277-01'),ensure_ascii=False))

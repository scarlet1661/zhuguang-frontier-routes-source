"""Record the fixed MAIN244 CPU review and the next bounded art task."""
from pathlib import Path
import hashlib,json
L=Path(__file__).resolve().parents[1];ROOT=L.parent
O=L/'Automation/Evidence/EncounterUI244-20261030'
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-v1/staging-p1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def section(p,title,body):
    old=p.read_text('utf-8-sig');assert title not in old,'Already recorded'
    head,rest=old.split('\n',1)
    assert p.read_text('utf-8-sig')==old,'Concurrent document update'
    p.write_text(head+'\n\n'+body.strip()+'\n\n'+rest.lstrip('\n'),encoding='utf-8')
baseline=read(O/'package-before.json')
assert {p.relative_to(PKG).as_posix():sha(p) for p in PKG.rglob('*') if p.is_file()}==baseline
review=read(O/'independent-review.json');assert len(review['checks'])==14
assert sum(not c['passed'] for c in review['checks'])==8 and review['packageUnchanged']
assert read(O/'author-process.json')['exitCode']==0
contract=L/'Docs/ArtContracts/ART-UI-04-encounter-guidance-main241.json'
assert sha(contract)=='4647d4bc6920d501f6d2d91f5bd56769de165ca2d60ccdff42b701c901fb96b1'
groups=[
 {'id':'E244-01','priority':'blocking-reference-behavior','files':['source/enc_model.py::consume','source/enc_check.py','fixtures/events'],
  'observed':['active=false/ended=true plus pause, terminal, save_failed or read_only still emits ended journal and success toast.',
              'snapshot E2 with watermark E2:10 accepts an old E1:100 ended event.',
              'targetFired containing only eventId produces GP008 muzzle/tracer without source/position/direction/effect.'],
  'required':['Use the same availability/known/hold gate as MAIN242 regardless of active or ended; advance the current committed watermark while held, emit nothing and do not replay after release.',
              'Only current source/snapshot epoch events are eligible. Switching/loading must explicitly baseline, not replay old history. Keep sequence monotonic within an epoch.',
              'Require nonempty sourceActorId/effectId, finite positionCm xyz, directionUE for targetFired and normalUE for ownHit. Missing/malformed payload produces no cue; keep Enabled=false.'],
  'acceptance':['Replay the four ended+hold cases and then release against their consumed watermarks: zero journal, toast or short effects.',
                'Feed E1 event to E2 snapshot: no ended presentation and no current epoch rollback.',
                'Missing each required FX field independently, unknown epoch and duplicate events all produce zero cues; one valid new event produces one eligible cue only.']},
 {'id':'E244-02','priority':'blocking-reference-crash','files':['source/enc_model.py::place_target','source/enc_check.py','fixtures/counter'],
  'observed':'behind target projectedCentre=(950,400), field=(416,96,1484,704) gives dx=dy=0; min(ts) raises ValueError.',
  'required':'When direction cannot be determined, omit the arrow and its distance label. Do not invent a direction or reuse an unvalidated bearing.',
  'acceptance':['Exact centre and finite near-zero direction return safely with no arrow.',
                'Ordinary offscreen/behind directions still remain in the safe field; no change to layout dimensions.']},
 {'id':'E244-03','priority':'blocking-runtime-alignment','files':['source/enc_model.py::derive_holds','source/enc_model.py::failure_context','fixtures/states','source/enc_check.py'],
  'observed':'flight+engineer+exit save failures choose travel, unlike WFEncounterUI::Context which chooses quit.',
  'required':'Prefer authoritative IF-32 holdReason/retryCommandId. The fixture context adapter must match MAIN242: readOnly has no retry; otherwise exit -> quit, engineer -> crew:retry, flight -> travel. Hold priority read_only > save_failed > pause > modal > terminal > none (unknown input stays unknown).',
  'acceptance':['Test combinations, including all three failures, readOnly plus failure and pause/terminal plus failure; retry and holds match Context/Read.',
                'Existing single-failure captions and the original six corrected examples remain correct.']}
]
receipt={
 'id':'ART-UI-04-P1-MAIN244-review','date':'2026-10-30','status':'structure-and-design-accepted-reference-repair-required',
 'package':str(PKG),'packageSha256':review['packageSha'],'files':206,'hashEntries':205,
 'sharedLogRead':'Claude 2026-10-30 MAIN241 / 242 ART-UI-04-P1 staging-p1 已交并冻结',
 'authorChecks':{'passed':21,'total':21,'report':'Automation/Evidence/EncounterUI244-20261030/author-check.json'},
 'independent':{'passed':6,'total':14,'failedProbes':8,'groups':3,'report':'Automation/Evidence/EncounterUI244-20261030/independent-review.json'},
 'accepted':['Frozen package integrity and 45 planned/null-source bindings.', 'Original six MAIN241 counterexamples corrected.',
             'Short copy, no new intent key, cold-chain card remains independent below encounter, player C resumes freight.',
             'Eight CPU boards reviewed; existing geometry/typography/icon layout is a usable implementation base, not proof of real Slate pixels.'],
 'repairs':groups,'newDelivery':'Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-v1/staging-p1-fix',
 'scopeOfRepair':'Only model/checker/fixtures and necessary documentation. Reuse unchanged SVG/PNG/copy/layout by unique path+SHA. Do not redraw or repack frozen P1.',
 'contract':{'path':str(contract),'sha256':sha(contract),'changed':False},
 'engineBoundary':'MAIN242 source has nullable/hold/epoch/payload checks; live Read(Game) remains unavailable. This review does not enable combat or install candidate UI.',
 'unrealVerified':False,'gpuVerified':False,'installed':False,'combatEnabled':False,'desktopChanged':False,
 'frozenPackageUnchanged':True,'personalSaveAccessed':False,'unityChanged':False,
 'pendingGPU':['Shipping 1080p/720p actual Slate text heights and cockpit visible band.', 'Moving targets, clipping/arrow transitions and layout during stacked alerts.', 'Real backend/save/load/hold events, intent panel and independent cold-chain coexistence.'],
 'nonBlocking':['After real screenshots only: held-state colors, empty-slot opacity and any proven need for 32px icon.'],
 'nextMajorTask':'ART-GP-010-K01-defense-grey-v1 P0 under the separate MAIN244 prototype contract; no final mount or gameplay values.'}
write(O/'review.json',receipt);write(L/'Docs/ArtContracts/ART-UI-04-encounter-guidance-main244-review.json',receipt)

paths=[
 ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-concept/staging/data/gp007-spec.json',
 ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-concept-r3/staging/SHA256SUMS.txt',
 ROOT/'Starship-Interior/artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept-r4/staging/SHA256SUMS.txt',
 L/'Automation/Evidence/TransitR3-20261026/reference-membership.json',
 L/'Automation/Evidence/TransitR3-20261026/engineering-data.json']
assert all(p.is_file() for p in paths)
art={
 'id':'ART-GP-010-K01-defense-grey-v1','task':'MAIN244','date':'2026-10-30','milestone':'P0 mechanically reviewable prototype',
 'basis':'Overall plan stage 4 K-01 defensive turret; user priority: major required gameplay assets after blocking small repairs.',
 'prototypeOnly':True,'finalGameplayDimensions':False,'unrealVerified':False,'gpuVerified':False,'installed':False,
 'deliverTo':'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0',
 'referencesBySha':{p.relative_to(ROOT).as_posix():sha(p) for p in paths},
 'referencesPolicy':'Use currentImportMatched ship membership; exclude retired/reference-only parts. T1/T2 and C2/A2/A2f are measured candidates, not approved mounts or firing arcs. Describe explicit coordinate conversions; never apply historical Blender coordinates directly as UE centimetres.',
 'scope':['One articulated turret prototype, compared at T1 and T2; do not make two finished art variants.',
          'Separate stationary adapter base, yaw body, pitch carrier/barrels and any proposed stow cover; appropriate pivot at each joint.',
          'Prefer an external stow envelope if hull/internal accommodation is unknown. Do not carve hull, lower cabin, move existing antenna/radiator/door or hide an interference.',
          'Check closed/deployed/intermediate/reversed motion against active hull, cockpit/cabin, mechanisms and C2/A2/A2f candidates; record actual minimum distances and failing pairs.',
          'Propose simplified following collision and muzzle markers. No runtime installation, destructive geometry, physical asset, final angles or combat rules.'],
 'coordinates':{'unit':'cm','forward':'+X','right':'+Y','up':'+Z','origin':'mount base centre on proposed mounting plane','importScale':1,'FBXUnitScaleFactor':1},
 'interfaces':{'assembly':'stable partId / parent / local translationCm, rotationDegrees, scale; state explicit local vs ship coordinates; one root.',
               'joints':'jointId,parent,child,pivotCm,axis unit vector, signed positive-angle illustration, proposed min/max/ready/stowed transforms; angle limits are prototype, not final aiming limits.',
               'stow':'single S in [0,1], 0=deployed and 1=stowed; reversible transforms, no jump on pause/reverse; no proposed duration becomes gameplay timing.',
               'markers':'muzzle ids on moving barrel part, local positionCm and forward +X in barrel frame; derive world placement after full hierarchy.',
               'collision':'proposal only with owner partId, local shape transform; closed bounds are not full-motion bounds; report opening/sweep extrema.'},
 'budgets':{'prototypeTrianglesMax':6000,'materialSlotsMax':2,'materials':'plain neutral opaque single-sided grey, no textures/PBR/extra LOD at P0'},
 'deliverables':['README with unresolved D5 thermal / D7 structural and maintenance conditions, limits and recommended next engineering measurement.',
                 'Editable blend, deterministic build/check scripts, separated FBX, assembly.json, joints.json, markers.json, collision-proposal.json.',
                 'Current reference manifest and coordinate transform; dimensions and tri/manifold/normals/degenerate checks; native unit/pivot FBX roundtrip.',
                 'CPU motion sampling of full S and yaw/pitch candidate limits, stopped and reversed paths, interference pairs, envelope; distinguish sampled proof from continuous sweep.',
                 '4–6 CPU boards showing normal play viewpoints, stowed/deployed and cutaway paths; mark not Unreal/GPU.',
                 'Read-only failure-stopping checker with negative examples, manifest/FILELIST/SHA256SUMS and package flags false.'],
 'deferred':['Fine PBR, final LOD, new effects/sound, precise heat/strength approval, fire rate/damage/ammunition/range, changing K-01 silhouette or mechanisms.'],
 'stopConditions':['Cannot make geometry valid without modifying protected ship: document alternative external structure; do not edit ship.', 'Unknown thermal/internal data: deliver bounded concept and measurements, not a claimed final pass.']}
write(L/'Docs/ArtContracts/ART-GP-010-K01-defense-grey-main244.json',art)

prompt='''先读本节、MAIN244 UI回执及 ART-GP-010-K01-defense-grey-main244.json。原 UI-04-P1、机器人P1、GP007/008/009、TRANSIT及其它包全部冻结。

先将 E244-01～03 一次修在新 staging-p1-fix：结束状态 active=false 也必须受 hold 门禁约束，旧epoch和缺空间载荷的特效事件不能播放；零方向箭头安全隐藏；组合保存失败的重试/hold优先级对齐MAIN242。独立输入与观察在 Automation/Evidence/EncounterUI244-20261030/independent-review.json；箭头的 placementInput 已列全。旧六个反例保持通过，新增反例证明旧版失败、新版正确。只改模型/检查器/夹具及必要说明，未变图文按SHA引用，不重画整套拼板。planned、installedSource=null及三个false不变。

小修后立刻开展主要项目 ART-GP-010：K-01自卫炮塔机构灰模，不等第二次派工。按新契约复用GP007 T1/T2和TRANSIT r4，做一套可转向/俯仰/收纳的分件原型，比较两处安装位置，重点交座圈承接、收纳空间、炮口方向和全行程干涉证据。使用currentImportMatched参考范围并明确坐标转换；不改船壳/内饰/门梯/天线/散热，不挪既有部件制造空间。C2/A2/A2f都做空间比较，热区/承力/检修未知写待核，不冒称最终射界。

厘米制+X前/+Y右/+Z上，稳定分件、关节轴与带符号行程、单一可逆收纳S、随动炮口与碰撞建议；交可编辑blend、FBX、装配/挂点/机构数据、CPU停止反向和干涉报告、4–6张CPU图、只读检查器及完整清单到新 staging-p0。先灰模≤6000三角、≤2灰材质，不做精细PBR/多套LOD/特效/战斗数值，不覆盖Unreal/Unity或存档。美术审美由Claude负责，Codex验接口与工程边界。持续写共享日志，非阻断精修后排，只清本轮已结束的再生产物。'''
section(L/'Docs/ArtRequests.md','## MAIN244：',f'''## MAIN244：UI-04-P1三组定向返修后，立即做K-01自卫炮塔机构原型（2026-10-30）

[UI验收回执](ArtContracts/ART-UI-04-encounter-guidance-main244-review.json) · [主要资源契约](ArtContracts/ART-GP-010-K01-defense-grey-main244.json)。206文件/205哈希及作者21/21通过，旧六反例关闭；14项独立探针中8项失败合并为三组。版式与图文可作接入基础，参考逻辑尚未整体通过，不安装/启用战斗。MAIN241原契约不改。

**直接给Claude的连续提示词：**

{prompt}
''')
section(ROOT/'Starship-Interior/docs/并行开发.md','## MAIN244 ·','''## MAIN244 · UI-04-P1收件与CPU审阅完成，三组定向返修（2026-10-30）

已读Claude当日MAIN241/242冻结记录。实际staging-p1有206文件/205哈希，清单d209bb3f…7bee4全量一致，包前后未变；只读作者enc_check 21/21，旧六反例通过。审阅全部8张CPU拼板及图标，文案/职责/布局可以保留；没有新增实机图或GPU结论。

独立14探针中8失败合并E244-01～03：结束active=false时四类hold仍漏播结束日志/通知、跨epoch误播、FX缺空间载荷仍出提示；零方向箭头min(empty)崩溃；组合保存失败retry与MAIN242优先级不一致。具体输入/placementInput和观察留在Automation/Evidence/EncounterUI244-20261030；回执Docs/ArtContracts/ART-UI-04-encounter-guidance-main244-review.json。只要求新staging-p1-fix修模型/检查器/夹具与说明，未变图文按SHA复用，原包和MAIN241契约不动。

尚未接入遭遇权威后端/命令/持久化/目标投影/正式HUD。planned/null与三个false保持，GP008不开启。GPU仍因Discovery高负载暂缓；正式DLL MAIN238、桌面MAIN233-r2不改，个人档不访问、Unity备用/Claude源不动。没有提交或额外大型临时包。

ArtRequests顶部已接连续主任务：小修后立即ART-GP-010 K-01自卫炮塔机构灰模，独立MAIN244契约明确厘米分件/关节/收纳/挂点/参考范围和干涉证据。只做阶段4所需工程原型，不批准最终挂点、射界或战斗数值，不改现船。MAIN243机器人完整协作仍在隔离CPU复测，单独记录，不把UI审阅替代其验收。
''')
section(L/'README.md','## MAIN244：','''## MAIN244：首次遭遇界面CPU审阅完成，等待三组定向返修

206文件哈希与作者21/21通过，旧六个反例关闭；独立检查发现事件门禁、零方向箭头与组合重试优先级问题，已给出精确返修。图文布局保留，不启用战斗或替换桌面。GPU待空闲与实际后端接入，CPU拼板不作实机证据。

[验收回执](Docs/ArtContracts/ART-UI-04-encounter-guidance-main244-review.json) · [Claude小修后主任务提示词](Docs/ArtRequests.md)。正式模块仍MAIN238、桌面MAIN233-r2。以下为历史记录。
''')
print(json.dumps({'recorded':'MAIN244','author':'21/21','independent':'6/14','repairGroups':3,'nextMajor':'ART-GP-010-P0','installed':False},ensure_ascii=False))

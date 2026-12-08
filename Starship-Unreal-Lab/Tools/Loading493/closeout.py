"""Record directly inspected P15 results; prepare integration without publishing."""
import sys,copy,json
from pathlib import Path
sys.dont_write_bytecode=True
from capture import load,E,L
sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import replace_section,atomic_write,crlf
def main():
    c=load();images=[];references=[];measurements=[]
    compiled=c.read(c.OUT/'shipping/build.json')
    for height in (720,1080):
        result=c.OUT/f'shipping/{height}';assert c.accepted(result,compiled['sha'],height)
        report=c.read(result/'phase-108.json');sample=report['presentationMetrics']['samples'][0]
        image=result/'lift-deck-lit.png'
        images.append(dict(path=str(image),sha256=c.sha(image),height=height,sourceReceipt=str(result/'phase-108.json'),
                           sourceReceiptSHA256=c.sha(result/'phase-108.json'),state='deck P14 with P15 work lights',testOnly=True))
        base=c.ROOT/f'visual/shipping/{height}/lift-deck-after.png'
        references.append(dict(path=str(base),sha256=c.sha(base),height=height,kind='previous identical camera P14 without P15'))
        lights=[x for x in sample['lights'] if x['id'] in ('loading_lift','loading_aisle')]
        assert len(lights)==2
        measurements.append(dict(height=height,camera=sample['camera'],rotation=sample['rotation'],fov=sample['fov'],
                                 exposure=sample['exposure'],lights=lights,fullLightCount=len(sample['lights'])))
    assets=c.read(c.ROOT/'native/assets.json');host=L/'Automation/Work/Release382Assets'
    approved=c.read(E/'bindings-candidate.json');before=copy.deepcopy(approved)
    replacements=[]
    names=['Carriage','Platform','RampFore','RampAft','RampGround']
    for name in names:
        stem='SM_C03_CargoLift_'+name;rows=[r for r in approved['scene']['meshes'] if r['path'].rsplit('/',1)[-1].split('.')[0]==stem]
        assert len(rows)==1
        row=rows[0];old=row['path'];row['path']='/Game/Wayfarer/Inspection484/'+stem
        replacements.append(dict(id=row['id'],before=old,after=row['path']))
    c.write(E/'bindings-integration-ready.json',approved)
    assetplan=[]
    for rel,h in assets['assets'].items():
        src=host/rel;assert c.sha(src)==h
        assetplan.append(dict(source=str(src),target=str(L/rel),sha256=h))
    c.write(E/'integration.json',dict(ready=True,applied=False,desktopInstalled=False,
        sourceBindingSHA256=c.read(E/'cpu.json')['sourceBindingSHA256'],bindingCandidate=str(E/'bindings-integration-ready.json'),
        bindingSHA256=c.sha(E/'bindings-integration-ready.json'),appendLights=['loading_lift','loading_aisle'],meshReplacements=replacements,
        assets=assetplan,existingLightsChanged=0,sourceIntensity=2.5756,
        ordinaryReleaseRequired=True,releaseHold='MAIN492 visual-blockers.json: fix unrelated interstellar presentation before combined desktop release',
        rollback='Restore original binding bytes, keep current MAIN483 program rollback; no personal save or Unity changes.'))
    review=dict(task='MAIN493',subject='MAIN484 P15 and previously held P14 deck view',candidateManifestSHA256=c.read(E/'cpu.json')['sha256sums'],
        authorPackageFrozen=True,cpuPassed=True,nativeScenePassed=True,isolatedGpuPassed=True,directlyInspected=True,
        authorReworkRequired=False,sourceIntensity=2.5756,intensityAdjusted=False,existingTenLightsUnchanged=True,exposureUnchanged=True,
        authorFlagsUnchanged=True,installed=False,desktopVersion=483,ordinaryReleasePassed=False,
        conclusion='PASS isolated 720/1080 deck: carrying face, light edging and grey carriage distinct; new fixtures offscreen; no visible glare. P14 ground proof reused. E484-01 resolved for this work view.',
        scope='Fixed observer and existing cargo rig pose in actual packaged renderer; not manual walking or whole cargo replay.',
        images=images,baselineReferences=references,measurements=measurements,
        reusedGroundReceipt=dict(path=str(c.ROOT/'isolated-visual-review.json'),sha256=c.sha(c.ROOT/'isolated-visual-review.json')),
        nullRHI='Not passed: cooked mesh RenderData is discarded; retained limitation, no retry or relaxed assertions. Real renderer completed instead.',
        integration=str(E/'integration.json'),personalSaveAccessed=False,osInput=False,nativeWindows=0,
        nextAuthorContract=str(L/'Docs/ArtContracts/ART-MODULE-02-jump-core-main493.json'))
    c.write(E/'review.json',review)
    c.write(L/'Docs/ArtContracts/ART-SHIP-C03-loading-light-main493-review.json',review)
    c.write(E/'originals-for-claude.json',dict(task='MAIN493',testOnly=True,clientSHA256=compiled['sha'],images=images,baselineReferences=references,review=str(E/'review.json')))
    block='''## MAIN493 · P15装卸照明验收通过，正式发布待合并（Codex，2026-11-12）

P15 2fa7247e/提交57b01aa1的20文件身份、绑定源及两实例矩阵/目标方向独立CPU通过。实际隔离Shipping两档各一张甲板原图已直接审阅：承载面、浅色包边、灰色滑架可分，灯具不入镜、无可见眩光。沿作者起始强度2.5756，不改曝光、旧十灯或P14贴图。P14原生与落地证据复用，不重导入/烘焙或重拍。E484-01在此作业视角关闭，无作者返修/重包。原图及SHA在Loading493/originals-for-claude.json，回执loading-light-main493-review.json；三个作者标记保持false。

首次GPU门禁未过，未启动；后续空闲通过后两档完成，无窗口/键鼠/个人档访问。Shipping NullRHI备选两次未能越过旧外缘场景检查：已由本机引擎源码确认无头熟化网格丢弃RenderData，GetNumLODs返回0；保留失败和limitation.json，不再重复或削弱断言。同一隔离二进制复用，源码对应MAIN492底包；不把CPU或编译成功当画面通过。临时客户端副本已自动移除，候选/原图/唯一失败留存。

已准备P14十资产/五网格绑定及P15两灯的integration.json和bindings-integration-ready.json，未改正式Content或安装桌面。桌面/编辑器仍MAIN483。MAIN492普通720p三进程往返通过（13032余额/1175售货损益），但跨星系重进源港与0m/s/不可用X、工业港默认不可达启明、食品报价旧小字三项显示问题阻止普通发布；原图和visual-blockers.json保留，旧版1080不重拍。下一步只修这些工程问题再合并发布。

给Claude（已先发完整提示词并落契约）：P15通过，不重包。主阶段为ART-MODULE-02跃迁核心制造预览模型，≤4000三角/3现装槽/零纹理/一个网格，≤160×100×100cm预览包络；保护框/核心腔/电源接口清晰，不做船内安装、碰撞、动画或LOD。备用同包初始取景/复用/回退，最多两次/两张640图。依ART-MODULE-02-jump-core-main493.json，源与冻结包/Unity/存档保护，清重复试渲。N374-01仍随实际UI11。

'''
    for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(path,'## MAIN493 ·','## MAIN492 ·',block)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();old='MAIN493：P15已冻结交付并CPU复核，工程隔离补甲板两档实拍；不重包。'
    new='MAIN493：P15已完成CPU与两档隔离甲板实拍，E484-01关闭、无作者返修；接入清单已备，待跨星系显示修复后合并普通发布，桌面仍483。'
    assert raw.count(old.encode('utf8'))==1;atomic_write(p,raw.replace(old.encode('utf8'),new.encode('utf8')),expected=raw)
    print(json.dumps(dict(isolatedPassed=True,pictures=2,authorRework=False,installed=False,review=str(E/'review.json')),ensure_ascii=False))
if __name__=='__main__':main()

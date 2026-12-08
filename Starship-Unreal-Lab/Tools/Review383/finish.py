"""Record reviewed MAIN383 native captures without installing diagnostic binaries."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Review383'
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from handoff import verify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2),'utf-8')
def ref(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p))
def main():
    package=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-OPT-01-cargo-surfaces-v1/candidate-p0'
    digest='d5790f6ccf79a9ac9a157de62cf89f38c9bc7805ee6da994ef7ed455f252efca'
    assert len(verify(package,digest))==34
    build=read(OUT/'cargo-shipping/build.json');assert build['testOnly'] and build['hostRestored'] and not build['installed']
    source=LAB/'Plugins/WayfarerRuntime/Source'
    assert all(sha(source/name)==h for name,h in build['productionSources'].items())
    parts=read(LAB/'SourceData/RuntimeCargo/import-manifest.json')['parts']
    ids=[f'cpart_{n:05d}' for n in range(470,476)]
    targets=[x for x in parts if x['id'] in ids]
    assert len(targets)==6 and all(x['slots']==['cmat_0004'] and 'CasePrototypes/supplies_S1_secured/' in x['sourcePath'] for x in targets)
    shared=[x['id'] for x in parts if 'cmat_0004' in x['slots']];assert len(shared)==132
    rows=[];runs=[]
    for height in (720,1080):
        folder=OUT/'cargo-shipping'/str(height);status=read(folder/'status.json');phase=read(folder/'phase-110.json')
        assert status['passed'] and status['pid'] is None and status['sha256']==build['sha'] and status['height']==height
        assert phase['passed'] and phase['actualPackagedClient'] and not phase['nativeWindow'] and not phase['personalSaveAccessed'] and not phase['osInput']
        metric=phase['presentationMetrics'];assert metric['testOnly'] and metric['normalSessionUnchanged']
        names=['ore-parts-baseline','ore-parts-strap','water-food-baseline','water-food-strap']
        assert [s['file'] for s in metric['samples']]==[n+'.png' for n in names]
        straps=[x for x in metric['checks382'] if 'candidate' in x]
        assert len(straps)==4 and all(x['uniqueStrapAssets']==6 and x['strapComponents']==144 and x['untouchedOtherComponents']==422 and x['sharedMaterialUnchanged'] and x['unchangedScalarsAndTextures'] for x in straps)
        for s in metric['samples']:
            assert s['sameF12'] and s['fov']==76 and s['labels']['count']==104
            p=folder/s['file'];assert sha(p)==read(folder/'originals.json')[s['file']]
            rows.append(dict(**ref(p),height=height,variant=s['file'],cameraLocal=s['cameraLocal'],fov=76))
        runs.append(dict(height=height,phase=ref(folder/'phase-110.json'),status=ref(folder/'status.json'),gate=ref(folder/'gate.json'),strapMetrics=straps))
    write(OUT/'cargo-originals-for-claude.json',dict(task='MAIN383',testOnly=True,clientSHA=build['sha'],baseCook=382,
        scope='真实GPU玩家视口，F12合成货物排列与固定机位；仅瞬态私有MID，不是正式安装或人工操作。',images=rows))
    visual=dict(passed=True,reviewedImages=rows,reviewer='Codex逐张审阅八张原图',
        findings=['两档黄色绑带保持可辨，候选更偏黄色，改善幅度有限，不声称箱壳质感已改善。','矿料/配件、净水/食品货签保持可辨，未见新增遮挡、穿插或非目标材质变化。','候选只改变固定1U通用箱的六类绑带，不推广其它货箱。'],
        limitations=['静止F12实拍不等于全场景辨认率或运动稳定性测试。','原图通知条随实际时间消退，不以整图像素全等判材质隔离。','装卸生命周期回归来自原生合成货物模型；候选材质切换在固定布局后，正式运行接入及普通客户端发布仍待执行。'])
    write(OUT/'cargo-visual-review.json',visual)
    cargo=dict(task='MAIN383',package=ref(package/'SHA256SUMS.txt'),cpuAccepted=True,isolatedNativeAccepted=True,isolatedGPUAccepted=True,installed=False,
        authorFlagsUnchanged=True,authorRepairs=[],primaryDecision='箱壳/护边两次正常视距无收益，按约停止，不安装两次试探参数。不放开粗糙度下限、照明、尺度贴图或倒角。',
        strapDecision='六段绑带通过隔离验收，可进入下一次工程定向接入；本轮不覆盖正式工程或桌面。',
        changedParts=ids,sharedMaterialUsers=132,unchangedSharedUsers=126,sourcePathEvidence=[dict(id=x['id'],path=x['sourcePath']) for x in targets],
        actualAdapter='试验用私有瞬态MID继承原MI_cmat_0004，沿用M_Industrial链、全部标量/纹理，只覆写Tint/Broad；未生成或保存uasset。正式MI可直接以M_Industrial为母材质并完整拷贝原参数。',
        parameters=read(package/'source/cg_params.json')['candidates']['STRAP'],runs=runs,
        images=ref(OUT/'cargo-originals-for-claude.json'),visualReview=ref(OUT/'cargo-visual-review.json'),
        checkerNote='cg_check.py实际写data/checks.json，故仅在35文件副本执行并独立读取pass；下次自然修改工具时改为默认只输出/包外报告且失败非零退出，本次不重出包。',
        engineeringAttempts=['首次测试夹具auto*无法推导TObjectPtr，改为UStaticMesh*后编译通过，失败源/日志保留。','NullRHI试跑停在依赖渲染数据的窗柱组合断言，不计通过；随后的GPU两档同断言均通过，未删减断言。'],
        nextIntegration=['仅在Visual构建六种secured模型时绑定一个共用私有材质实例，禁止直接改共享MI或StaticMesh材质槽。','清理/装卸重建后仍须重新绑定并验证，无额外纹理/几何/碰撞。','正式接入后用普通同版客户端验证装卸、跨进程存档和两档画面，再更新桌面。','作者不补文件、不重渲、不重包；N374-01下次实际UI-11合并。'])
    write(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main383-review.json',cargo)
    patrol=dict(task='MAIN383',sourcePackageSha='7443bb4bf051a4d8630799da637a3b2fddb99ca0df10b7d40cf2850618fef851',
        testOnly=True,installed=False,authorRepairs=[],nativeImageIndex=ref(OUT/'originals-for-claude.json'),photometry=ref(OUT/'comparison/photometry.json'),
        lightSubsetAccepted='720p/1080p指定座舱与追尾视角，约2–3km三灯可见，最小6px卡和亮斑未造成整屏发白；已采近界和进入瞬间。',
        incomplete=['接近/到达时左灯被现有HUD遮挡，完整呈现不通过。','现装斜侧外视不能持续看向接应区；诊断追尾机位不能代替正式相机实现。','指定座舱机位借用合成航次静态仪表，仍显示已停靠，不作为抢修仪表验收。','未验正常时间连续闪烁/正式运行接入及普通客户端发布。'],
        fixtureFix='退出演练并恢复合成航次后，真实Slate保存退出原断言通过；未改玩法、个人存档或放宽检查。',
        nextAuthorContract=ref(LAB/'Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json'))
    write(LAB/'Docs/ArtContracts/ART-COMBAT-08-patrol-main383-review.json',patrol)
    installed=read(OUT.parent/'Review382/asset-install.json')
    assert all(sha(LAB/p)==h for p,h in installed['files'].items())
    desktop=read(OUT.parent/'Review382/desktop-installation.json')
    assert sha(Path(desktop['executable']))==desktop['executableSha256']
    module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert sha(module)==read(OUT.parent/'runtime-candidate.json')['dllHash'].lower()
    assert all(read(OUT/'cargo-shipping'/str(h)/'status.json')['pid'] is None for h in (720,1080))
    frozen=verify(package,digest)
    write(OUT/'review.json',dict(task='MAIN383',completed=True,desktop=382,editor=382,distribution=300,
        productionSourceAndInstalledAssetsUnchanged=True,desktopSHA=desktop['executableSha256'],
        cargoReceipt=ref(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main383-review.json'),patrolReceipt=ref(LAB/'Docs/ArtContracts/ART-COMBAT-08-patrol-main383-review.json'),
        frozenFiles=35,allOwnedClientsExited=True,personalSaveAccessed=False,unityModified=False,cleanup=read(OUT/'cleanup-result.json'),
        queue=dict(passed=[97,98,99,100],superseded=[28],failedPreserved=[27]),
        remaining=['六绑带正式工程定向接入与普通客户端发布尚未执行。','接应区需工程相机与仪表修正、Claude紧凑HUD后再验完整呈现。']))
    plan=read(OUT/'plan.json');plan.update(scope='MAIN383巡逻接应隔离实拍及OPT-01候选只读/六绑带隔离对比',pendingQueue=[],completedQueue=[97,98,99,100],desktopUnchanged='MAIN382',testOnly=True,release=False)
    write(OUT/'plan.json',plan)
    close='''\n**MAIN383 验收收口**：OPT-01候选35文件SHA保持d5790f6c…，箱壳/护边按无收益停止。六段绑带仅在MAIN382 cook的隔离Shipping（5023b46a…）使用私有瞬态MID，F12 720p/1080p两组货类前后共8张逐张审阅通过：黄色更明确、改善有限，货签/箱壳/护边无新增问题。原生断言6种资产/144个可见绑带组件被定向处理，其余422个组件不改；共享MI的132种用户中其余126种不改，标量/贴图/碰撞/变换保持。原图与SHA见Review383/cargo-originals-for-claude.json，独立回执ART-OPT-01-cargo-surfaces-main383-review.json。作者无返修、重渲或重包；正式接入尚未执行，桌面/编辑器仍MAIN382、分发MAIN300。\n\n巡逻三灯48张与货箱8张是不同testOnly身份，不混称正常客户端。接应灯远距子项通过，HUD挡灯和正式机位/仪表仍待工程；回执ART-COMBAT-08-patrol-main383-review.json。队列97–100完成，旧27失败保留、28取代；回执复用现在拒绝缺图、空图、错误版本/分辨率、重复样本及保存退出失败。货箱夹具首次编译类型错误已修，NullRHI渲染资源断言未过不计通过，两档GPU同断言通过；不是作者问题。\n\n所有自有客户端已退出，零OS窗口/输入/端点/UAC，个人档/Unity/冻结包未动。已清理12.394MiB检查器临时副本，隔离程序运行目录随退出清理，必要失败证据和原图保留。继续下方已就绪UI-12主阶段及暂停/结果页备用；不等待再次提醒、不重复旧模型或样板。\n\n'''
    for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
        s=p.read_text('utf-8-sig');a=s.index('## MAIN383 ');b=s.index('\n## MAIN382 ',a)
        s=s[:a]+s[a:b].replace('仅六段绑带私有材质进入隔离F12两档对比，尚不视为已安装。','仅六段绑带私有材质已完成隔离F12两档对比，尚未正式安装。')+s[b:]
        if '**MAIN383 验收收口**' not in s[a:b]:
            at=s.index('**给Claude（先行完整阶段＋备用）**',a);s=s[:at]+close+s[at:]
        p.write_text(s,'utf-8')
    p=LAB/'Docs/美术资源与优化清单.md';s=p.read_text('utf-8-sig');lines=s.splitlines()
    for i,line in enumerate(lines):
        if '| 5 · NEED-05 ' in line:lines[i]='| 5 · NEED-05 遭遇与接应识别 | 看见接应区并完成必要操作；高收益 | MAIN383三灯两档48张隔离实拍，2–3km可见；近界左灯被现HUD挡，默认斜侧相机缺持续朝向 | 不重做灯；作者按UI-12-main383做紧凑演练HUD，备用暂停/结果页；工程修相机/仪表后复验 | 灯远距子项通过；界面主要阶段已就绪 |'
        if '| 9 · OPT-01 ' in line:lines[i]='| 9 · OPT-01 统一表面质感 | 保留清晰工业层次 | 诊断台已发布MAIN378；货箱candidate-p0在MAIN383验收，箱壳/护边两次无收益停止，六绑带私有MID两档8图通过 | 不放开全局灯光/材质；六绑带可由工程定向接入，作者原包冻结，无返修或重包 | 货箱主项停止；绑带隔离通过、未安装 |'
    if '## MAIN383 作者就绪阶段' not in s:lines+=['','## MAIN383 作者就绪阶段','','主任务与独立备用均见 [UI-12契约](ArtContracts/ART-UI-12-patrol-practice-main383.json)：推进舱抢修紧凑HUD → 同演练暂停/结果页。复用现装主题/命令和Review383原图，6–8组两档关键状态一次交付；不占GPU、不重做浮标、不产长片。原图索引已经给齐，无需等下一轮补拍才开工。']
    p.write_text('\n'.join(lines)+'\n','utf-8')
    print(json.dumps(dict(completed=True,cargoGPU=True,installed=False,desktop=382,images=8,authorRepairs=[])))
if __name__=='__main__':main()

"""Read-only CPU review of the frozen transit concept; no artist code execution."""
from pathlib import Path
import datetime, hashlib, importlib.util, json, re
import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[1]
ART = LAB.parent/'Starship-Interior/artifacts/gameplay-art'
SOURCE = ART/'ART-FUT-TRANSIT-01-concept/staging'
OUT = LAB/'Automation/Evidence/TransitConcept-20261026'
RUNTIME = LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    loader=importlib.util.spec_from_file_location('delivery',LAB/'Tools/Verify-StellarCollision.py')
    delivery=importlib.util.module_from_spec(loader);loader.loader.exec_module(delivery)
    before={p.relative_to(SOURCE).as_posix():sha(p) for p in SOURCE.rglob('*') if p.is_file()}
    source_files=['WayfarerGameplayStellar.cpp','WayfarerStellarTransit.cpp','WayfarerQuantum.cpp','WayfarerClientHUD.cpp']
    code={n:(RUNTIME/n).read_text(encoding='utf-8-sig') for n in source_files}
    code_hashes={n:sha(RUNTIME/n) for n in source_files}
    package=delivery.verify_package(SOURCE)
    nav=[delivery.verify_package(ART/n/'staging') for n in ('ART-FUT-NAV-01-concept','ART-FUT-NAV-01-concept-r2')]
    rows=[]
    def check(n,b,**details): rows.append(dict(name=n,passed=bool(b),**details))
    check('exact source delivery hashes and file list',True,hashedFiles=package['count'])
    check('concept only, no installable meshes/materials/binaries',all(Path(n).suffix.lower() in {'.png','.json','.py','.md','.txt'} for n in before))
    spec=read(SOURCE/'effect-spec.json');frames=read(SOURCE/'frames.json');hardware=read(SOURCE/'hardware.json')
    phase_body=code['WayfarerStellarTransit.cpp'].split('FString WFTransit::Phase(',1)[1].split('FString WFTransit::Context(',1)[0]
    quantum_body=code['WayfarerQuantum.cpp'].split('FString WFQuantum::Phase(',1)[1].split('FVector3d WFQuantum::Position(',1)[0]
    phase_tokens=set(re.findall(r'TEXT\("([a-z_]+)"\)',phase_body+quantum_body))
    declared=spec['quantum']['runtimeKeys']
    check('eight public concept phase names exist in actual Phase functions',len(declared)==len(set(declared))==8 and set(declared)<=phase_tokens)
    check('jump explicitly remains unimplemented', 'not implemented' in spec['laneJump']['status'])
    check('ten frames with unique files and phase separation',len(frames)==10 and len({r['file'] for r in frames})==10 and all(r['runtimePhase'] in declared for r in frames if r['kind']=='quantum'))
    frame_metadata=[]
    for r in frames:
        p=SOURCE/r['file']
        with Image.open(p) as im:
            size=im.size;im.verify()
        check(p.name+' decodes at intended size',size==(1280,720))
        frame_metadata.append(dict(file=r['file'],size=size,sha256=sha(p)))
        if r['icon']:
            matches=[ART/n/'staging/icons/64'/f"{r['icon']}.png" for n in ('ART-FUT-NAV-01-concept-r2','ART-FUT-NAV-01-concept')]
            check(p.name+' referenced icon exists',any(p.exists() for p in matches))
    boards=[]
    for p in sorted((SOURCE/'boards').glob('*.png')):
        with Image.open(p) as im: size=im.size;im.verify()
        boards.append(dict(file=p.relative_to(SOURCE).as_posix(),size=size,sha256=sha(p)))
    check('four readable concept boards',len(boards)==4)
    blend=LAB.parent/'Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend'
    expected='ba70ac22276c52faf5e816d9a5e4ba223abf82dbef56dcf8e917746bab9e19d1'
    check('silhouette source identity (read-only hash, no Blender launch)',sha(blend)==expected)
    bounds=hardware['k01BoundsM'];pods=hardware['pods'];extensions={}
    for name,p in pods.items():
        sizes=[p[k][1]-p[k][0] for k in ('x','y','z')]
        check(name+' declared schematic dimensions',np.allclose(sizes,[1.8,4.,1.1],atol=1e-7))
        extensions[name]=dict(aboveOverallMaxZ=max(0,p['z'][1]-bounds[1][2]),belowOverallMinZ=max(0,bounds[0][2]-p['z'][0]),behindOverallMinY=max(0,bounds[0][1]-p['y'][0]))

    # Rectangles measured from the already captured MAIN173 1280x720 HUD.
    # These are static reference rectangles, never runtime mask coordinates.
    screenshot=LAB/'Automation/Evidence/ShippingAcceptance/20261026-160235-7b448f62/stellar-10-03.png'
    with Image.open(screenshot) as im: assert im.size==(1280,720)
    ellipse=spec['global']['safeEllipse'];y,x=np.mgrid[:720,:1280]
    radius=np.sqrt(((x/1280-ellipse['centre'][0])/ellipse['semiAxesOfScreen'][0])**2+((y/720-ellipse['centre'][1])/ellipse['semiAxesOfScreen'][1])**2)
    mask=np.clip((radius-1)/.35,0,1)
    hud={}
    for name,rect in {'status':[21,21,261,209],'operations':[1006,21,1259,296],'footer':[329,673,951,699],'toast':[481,631,798,664]}.items():
        l,t,r,b=rect;pixels=mask[t:b,l:r]
        hud[name]=dict(referenceRect=rect,outsideEllipseFraction=float((pixels>0).mean()),fullyPermittedEffectFraction=float((pixels>=1).mean()))
    check('HUD layout anchors still match reference code',all(t in code['WayfarerClientHUD.cpp'] for t in ('WidthOverride(360)','WidthOverride(440)','Padding(32)[Left]','FooterBox','StatusCard')))

    findings=[
        dict(id='TRANSIT-182-01',priority='before-implementation',owner='Claude concept + Codex runtime',
             issue='中央椭圆不保护当前左上状态卡、右侧操作页、底部提示和快捷键；概念把HUD放在中下方，不能直接套用。',
             required='采用实际HUD参考补两种布局；运行时由Slate几何动态提供遮罩，含DPI/详情展开/提示条/离座；特效只影响舱外，不叠座舱/字牌。静态坐标仅作参考。'),
        dict(id='TRANSIT-182-02',priority='before-implementation',owner='Codex state contract + Claude storyboard',
             issue='manual不仅是量子中断；C在零偏移时可直接恢复原阶段，不一定经过rejoin。保存失败、初始化和读档不能重放中断/退出特效。',
             required='只在同一会话观察到charge/cruise/exit到manual的真实用户接管事件时播一次中断；零偏移C直接恢复、非零偏移rejoin，时间来自权威状态；保存保护/无效状态清空，暂停冻结，初始读档不触发一次性事件。'),
        dict(id='TRANSIT-182-03',priority='before-implementation',owner='Claude concept',
             issue='J5 runtimePhase写成“orbital_arrive (existing)”；阶段6没有运行时绑定，装饰说明混入机器键。',
             required='jump全部runtimePhase=null，另设reusesPresentation=nav_approach和note；将未来复用与已存在接口分开。'),
        dict(id='TRANSIT-182-04',priority='before-implementation',owner='Claude concept + Codex rendering',
             issue='全局20%/0.5s、阶段addLuminanceMax与绘制gain没有统一测量定义；静态分镜也不能证明频率/渐隐时长。J1/J2入口光圈位于安全椭圆中央，需明确世界导航对象例外。',
             required='区分全屏装饰特效与世界目标；给无文字的基础层/效果层/保护遮罩、线性亮度统计口径和时间曲线。提供低强度/关闭方案，不把<=3Hz或静态截图当安全/动画验收。阶段6中央入口只作未批准候选。'),
        dict(id='TRANSIT-182-05',priority='documentation',owner='Claude concept',
             issue='JC-B标注净空减少约0.9m，但相对所交全船最低Z边界只延伸约0.555m；局部截面/实际起落架状态没有依据。',
             required='注明参考基准；全局外形增量与地面净空分开。没有带机构姿态的精确截面时保留待核，不据此定挂点、改起落架或宣称尾部不影响内舱。'),
        dict(id='TRANSIT-182-06',priority='handoff',owner='Claude packaging',
             issue='概念清单完整但无机器依赖描述，仅README写NAV包哈希前后缀；无法自动锁定所用NAV版本。',
             required='r2增加manifest/schema与两份NAV SHA256SUMS完整哈希，明确concept-only与不可安装；保留r1字节。')
    ]
    contract=dict(task='MAIN182',status='reviewed-engineering-requirements-not-runtime-implementation',
        publicPhaseSource='WFTransit::Phase (only with valid stellar transfer)',
        continuousEffects={'charge':'progress from elapsed minus EscapeSeconds / ChargeSeconds','cruise':'existing route state and progress','exit':'existing exit progress'},
        neutralPhases=['orbital_depart','orbital_arrive','local_approach_ready','manual','rejoin'],
        noEffectPriorities=['invalid/unrestorable state','save protection/read-only failure','unsupported view or interior walk'],
        masks=dict(centreEllipse='concept candidate, not frozen FOV fit',hud='current arranged Slate rectangles at actual DPI',cockpit='outside-view-only; no interior tint',worldDestination='preserve visibility independently'),
        transitionCases=[
            dict(case='initial load in cruise',result='derive continuous cruise progress; no charge/exit/interrupt burst'),
            dict(case='cruise to manual by actual user brake',result='single interrupt fade; keep authoritative position'),
            dict(case='manual without previous quantum phase',result='no quantum interrupted cue'),
            dict(case='C with zero offset',result='may resume phase directly; do not require rejoin'),
            dict(case='C with nonzero offset',result='neutral rejoin then resume current phase'),
            dict(case='save failed or source invalid',result='clear motion effects; retain real save-error HUD, no false normal interrupt'),
            dict(case='menu pause then continue',result='freeze authoritative progress; no new transition on same snapshot'),
            dict(case='leave pilot during auto navigation',result='preserve navigation; suppress screen-space cockpit effects inside cabin'),
            dict(case='exit to approach',result='finish once; neutral approach, original landing still owns completion'),
        ],phase6RuntimeBinding=None,newSaveFields=False,gameplayChanges=False,remaining='No effect asset, compiled adapter or GPU/animation verification.')
    write(OUT/'presentation-contract.json',contract)
    after={p.relative_to(SOURCE).as_posix():sha(p) for p in SOURCE.rglob('*') if p.is_file()}
    check('Claude delivery and reviewed runtime source unchanged',before==after and code_hashes=={n:sha(RUNTIME/n) for n in source_files})
    result=dict(task='MAIN182',time=datetime.datetime.now().astimezone().isoformat(),
        sourceChecksPassed=all(r['passed'] for r in rows),checks=rows,package=package,navDependencies=nav,
        runtimeSourceHashes=code_hashes,phaseTokens=sorted(phase_tokens),frames=frame_metadata,boards=boards,
        hudReference=dict(file=str(screenshot),sha256=sha(screenshot),scope='historical MAIN173 reference; not a current game capture',regions=hud),
        hardwareGlobalEnvelopeDeltasM=extensions,findings=findings,
        verdict='Concept direction retained; implementation handoff needs corrections. No VFX/model/gameplay installation.',
        visualReview='Cold radial quantum and warm longitudinal lane-jump distinguishable; current HUD differs; dense quantum streaks and ring-like lane entry remain candidates, not approved final art.',
        sourceScriptsExecuted=False,gpuUsed=False,engineStarted=False,gameplayChanged=False,personalSaveAccessed=False,desktopChanged=False,unityWritten=False,sourceArtWritten=False)
    write(OUT/'review.json',result)
    print(json.dumps(dict(checks=len(rows),passed=result['sourceChecksPassed'],findings=len(findings),hud=hud,hardware=extensions),ensure_ascii=False))
    return 0 if result['sourceChecksPassed'] else 1

if __name__=='__main__': raise SystemExit(main())

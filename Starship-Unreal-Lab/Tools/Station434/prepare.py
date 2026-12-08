import ast,os,sys,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Station434'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown
from Workflow.resource_budget import reserve
import native as guard

def prepare():
    baseline='Automation/Evidence/Sun431/normal-r1/static.json'
    current=plan.source_hashes();before=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n,h in current.items() if before.get(n)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl')]
    p=plan.create(paths,task='MAIN434',publish=False,impacts=['core','navigation','transaction','visual'],surfaces=2,baseline=baseline,
        scope_review='First walkable Beichen service hall. Reuse accepted P0 mesh geometry; private glass/grey material bindings and window shell delta. Actual capsule locomotion, services via existing F2 session APIs, aim/reach/occlusion, no departure ashore, atomic refusal/retry and reopen at ship safe point. No save-format or economy/routing rule changes. Native checks first; user game currently prevents GPU. No current desktop/editor replacement.')
    write(E/'acceptance-plan.json',p)
    write(E/'pending-captures.json',[dict(height=h,state=s) for h in (720,1080) for s in ('station-entry','station-services','station-return')])
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf8'))
    block='''## MAIN434 · 北辰服务区通行与服务接入（Codex，2026-11-10，进行中）

用户已将长期目标设为可持续探索、经营和成长的船长生涯。顺序保持：北辰站内完整通行与服务 → 寂静中继站持久恢复任务 → 船舶专长/第二轻型船 → 生产造船 → 第二星系。当前先完成前两项，不以一组代码或灰盒验收代替整体目标。

本轮接 WORLD05 已验 P0 与观察窗：独立 Station434 资产，只验原生新增绑定/碰撞与角色真实步行、柜台看向/可达、共用 F2 交易/委托/补给、拒写重试、离船禁启航及重进船内安全点。普通船上快捷服务保留，不存步行位姿、不改经济规则。桌面/编辑器 MAIN431 保持，只有普通客户端实拍通过后发布；玩家游戏正在运行、GPU 约93%，先CPU/NullRHI，无窗口输入。作者冻结包/个人存档/Unity不动。验收计划和待拍范围见 Station434。

**给Claude**：MAIN432服务区结构细化主任务与长椅备用范围不变，未发现新的作者阻断。不要重复检查或重包；工程补物理通行与现有服务入口。现有P1材质与作者进一步细化另按实际身份增量合入，不以工程灰盒代替正式美术验收。

'''
    for file,marker in ((LAB/'Docs/ArtRequests.md','## MAIN433 ·'),(LAB.parent/'Starship-Interior/docs/并行开发.md','## MAIN433 ·')):
        shared_markdown.insert_before(file,marker,block,identity='## MAIN434 · 北辰服务区通行与服务接入')
    print('MAIN434 plan and current checkpoint recorded.')

def assets():
    host=LAB/'Automation/Work/Exterior427Assets';out=E/'assets';out.mkdir(parents=True,exist_ok=True);guard.idle(host)
    if (out/'reload.json').exists():
        r=read(out/'reload.json');assert r['passed'] and all(sha(host/n)==h for n,h in r['assets'].items());return
    reused={}
    base_rel=Path('Content/Wayfarer/Materials/M_Industrial.uasset')
    source_base=guard.HOST/base_rel
    target_base=host/base_rel
    if target_base.exists():assert sha(source_base)==sha(target_base)
    else:
        target_base.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source_base,target_base)
    reused[base_rel.as_posix()]=sha(source_base)
    for slot in ('MI_W04_GreyStructure','MI_W04_GreyDark','MI_W04_GreyGlass'):
        rel=Path('Content/World428/Materials')/(slot+'.uasset')
        src,dst=LAB/rel,host/rel
        if dst.exists():assert sha(src)==sha(dst),'Private host has a different material: '+slot
        else:
            dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
        reused[rel.as_posix()]=sha(src)
    write(out/'reused-exterior-materials.json',reused)
    args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('assets.py')),*guard.FLAGS]
    for phase in ('create','reload'):
        for previous in out.glob(phase+'*.log'):
            if previous.name==phase+'.log':previous.rename(out/(phase+'-failed-'+str(previous.stat().st_mtime_ns)+'.log'))
        with reserve('texture',timeout=60):
            code=guard.hidden(args,host,dict(os.environ,WF434_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'),phase,out)
        assert code==0 and read(out/(phase+'.json'))['passed']
    assert read(out/'create.json')['assets']==read(out/'reload.json')['assets']
    print('Private native assets created and reopened; installed client unchanged.')

if __name__=='__main__':{'prepare':prepare,'assets':assets}[sys.argv[1]]()

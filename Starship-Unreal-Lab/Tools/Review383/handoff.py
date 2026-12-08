"""Write this run's native evidence index and bounded author work contract."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Review383'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2),'utf-8')
def main():
    rows=[]
    for height in (720,1080):
        folder=OUT/'comparison'/str(height);phase=read(folder/'phase-80.json');m=read(folder/'measured.json')
        assert phase['passed'] and phase['presentationMetrics']['campaignRestored']
        for s in phase['presentationMetrics']['samples']:
            p=folder/s['file'];rows.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),height=height,sample=s))
    index=dict(task='MAIN383',scope='隔离Shipping玩家视口，合成演练及指定机位；不是桌面MAIN382、人工驾驶或完整正常时长录屏',
        testOnly=True,baseCook=333,clientSha=read(OUT/'comparison/build.json')['sha'],originals=rows)
    write(OUT/'originals-for-claude.json',index)
    public=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    paths=[public/'Private/WayfarerClientHUD.cpp',public/'Private/WayfarerGameRuntime.cpp',public/'Private/WayfarerPursuit.cpp',public/'Public/WayfarerPursuit.h',public/'Private/WayfarerInterceptor317.inl',LAB/'Docs/文案评审/玩家界面文案必读.md']
    contract=dict(id='ART-UI-12-patrol-practice-main383',status='author-ready',purpose='推进舱抢修演练界面整理，让玩家在操作抢修时仍看得见接应区',
        sourceSnapshot={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
        evidence=dict(index=(OUT/'originals-for-claude.json').relative_to(ROOT).as_posix(),sha256=sha(OUT/'originals-for-claude.json'),
            observations=['三灯在2–3km两档可见，模型/图集无作者阻断，不重做灯。','接近和进入时左灯被现有左上大面板遮挡。','默认斜侧外视机位不能持续看见接应区；由工程处理相机。','指定座舱机位仅验证窗外灯，仪表仍显示原停靠航次，不可照抄为演练读数。'],
            arrivalLeftLampPixels={'1080':[214,461],'720':[142,307]},
            currentArrivalPanelApprox={'1080':[24,24,534,510],'720':[16,16,352,340]}),
        main=dict(goal='完整紧凑演练HUD及必要动作，移除常驻重试/切换/返回菜单的大块遮挡',
            scope=['仅P.Patch有效的推进舱抢修演练；先保留其它演练现装','保留当前状态、左右推进可用度、航速和当下可执行动作；同一事实只显示一次','把重新演练、其他演练、返回开始界面放到暂停/结果入口；不中断当前必要抢修控制','紧急动作不靠悬停才能发现，不用缩小到720p不可读来容纳'],
            states=['受击未配平','已配平/待派工','前往/受阻','到岗待授权','隔离中/已隔离','旁路中','临修完成接近接应区','进入/错过接应区'],
            runtimeReadOnly=['P.Elapsed','P.Paused','P.Run.Result','P.Run.Hauler.Velocity.Size()','P.Run.TwinDrive.Port/Starboard/Balanced/FirstShot','P.Patch.Stage/CrewBlocked/OperatorAtConsole/RepairKits/LockerView/ConsoleView'],
            commands={'practice:balance':'配平','practice:fullthrust':'恢复双机全推','patch:dispatch':'派工','patch:authorize':'领用/授权抢修包','patch:bypass':'接通旁路','patch:take':'接手检修台','patch:locker':'切换备件柜视图','patch:view':'切换检修台/船外','practice:pause':'暂停/继续','practice:patch':'重新抢修演练','practice:light':'其他演练','practice:back':'返回开始界面'},
            guardAuthority='以FPractice::PatchCommand及GameRuntime::Execute为最终依据，HUD可见性不能放宽真实条件。引用原guard，不新增键位/命令/保存字段/价格/伤害/判定。遇到无字段则列缺口，不填假读数。',
            geometry='用原图及samples.lights中的屏幕投影评估17.60/25.10/46.70/47.72秒各机位；不要把单一帧的左灯坐标当永久安全区。不可移动灯或飞船来躲UI。',
            minimum=['一个可点击HTML，切换720p/1080p和现有状态','6–8组代表状态无标注玩家样板及独立状态/命令映射','一份Slate可实现的锚点/尺寸/字体/收起方式参数；全部新文遵守文案必读','点选/重复输入/暂停/返回/状态切换检查，避免双击落到下一动作；不要重跑无关历史会话数百项'],
            stop=['若取消常驻控件需要新增操作或键位，先列出最小缺口，不自行改规则','正常视距不再遮灯且操作可辨后停止，不反复做颜色变体','不做3D重渲、数千帧长片、全游戏UI重构']),
        backup=dict(goal='同演练的暂停与结果页，能独立于新HUD先完成',scope=['只用practice:pause/patch/light/back','暂停不推进演练；结果只显示真实Result，不新增得分、奖励、付费或修船结论','结果页“已进入巡逻区”不能写为船已修复；临修和彻修分开'],minimum=['两档暂停、接应成功、错过接应共三组静帧','同一HTML的返回/重新演练/其他演练流程与命令映射'],stop='与主任务同一次完整交付；不单独连续出微型回填包'),
        reuse=['现有三工作台主题/字体/按钮与GP009图标，找不到明确现装用途的图标留空而非新造','原图按路径/SHA引用；新布局若没有干净底图，使用明确标注的示意底，不擦原图冒称原生截图'],
        output='Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/（新目录）',
        restrictions=['冻结包/Unreal/Unity/存档只读；候选三标记false','新增模型/纹理/字体下载均不需要','N374-01仅合并下一次实际UI-11交付，不夹进本项目'],
        cargoDecision='OPT-01箱壳两次无收益停止；不放开粗糙度下限、灯光、贴图或倒角。六段绑带本方隔离验证中，无作者返修或重包。')
    path=LAB/'Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json';write(path,contract)
    note='''## MAIN383 · 巡逻接应实拍与货箱候选验收（Codex，2026-11-06）

巡逻接应隔离Shipping两档各24张已完成，客户端486941b8…、旧MAIN333 cook；指定合成演练和机位，不冒称桌面382或完整人工游玩。三灯2–3km可辨；进入前后左灯被大面板挡住，默认斜侧相机不持续朝向接应区。模型无作者返修，UI与正常相机待改。旧夹具最后未退出演练导致保存退出失败，已修夹具并按原断言复验，未放宽门禁；队列97/98通过，27失败/28已取代。原图与SHA见Review383/originals-for-claude.json。

OPT-01货箱candidate-p0（d5790f6c…）35文件工作区SHA和CPU独立复核通过；作者检查器会写data/checks.json，仅在可清理副本运行，冻结包未写。箱壳两次尝试无收益就停止，不放开全局着色器/照明；仅六段绑带私有材质进入隔离F12两档对比，尚不视为已安装。桌面/编辑器保持MAIN382，分发MAIN300，个人档和Unity不访问。

**给Claude（先行完整阶段＋备用）**：先读《玩家界面文案必读》和 `Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json`。本轮无模型阻断返修，货箱/窗柱/货签/三灯原包保持冻结。主任务做推进舱抢修演练的紧凑HUD与当下动作：保留状态、左右推进、航速，重试/其他演练/返回移到暂停或结果页；用Review383真实灯投影检查遮挡，不缩字硬塞、不重复解释规则。完成720p/1080p可点样板、6–8组关键状态与Slate参数/现有命令映射。独立备用为同演练暂停、接应成功/错过的结果页，只用现有命令、不新增奖励或玩法；与主任务合并一次交付。模型/世界/相机问题由工程处理，作者不挪灯、不重渲长片。找不到字段先列缺口转备用，不重复已收口样板；N374-01留下一次实际UI-11。

'''
    for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
        s=p.read_text('utf-8-sig');a=s.index('## MAIN383 ');b=s.index('\n## MAIN382 ',a)
        p.write_text(s[:a]+note+s[b+1:],'utf-8')
    print('Author contract and both handoff logs updated; 48 native originals indexed.')
if __name__=='__main__':main()

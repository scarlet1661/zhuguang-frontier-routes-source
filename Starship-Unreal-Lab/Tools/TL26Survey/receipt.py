"""Assemble the human handoff and raw-frame hashes after inspecting both Shipping resolutions."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from common import OUT,PACKAGE,EXPECTED,read,write,sha

LABELS={"pilot-starboard":"驾驶员坐姿，右舷采样区","pass-prep":"准备间侧，托盘在准备间",
        "pass-lab":"分析台侧，托盘已移向分析台","service-stowed":"检修平台，探头收回"}
ROUTES={"R1_prep_operator":"R1 准备间操作员","R1_analyst":"R1 分析员","R2_pilot":"R2 登船门槛至驾驶位",
        "R3_rest_to_watch":"R3 休息区至值班位置","R4_probe_service":"R4 检修平台"}

def finish(variant):
    root=OUT/"shipping";frames={}
    run=read(root/"720/tl26-run.json");g=read(OUT/"geometry.json");fork=read(OUT/"fork-clearance.json")
    sight=read(OUT/"sight.json");wrist=read(OUT/"wrist.json")
    assert sha(PACKAGE/"SHA256SUMS.txt")==EXPECTED
    assert read(OUT/"import.json")==read(OUT/"reopen.json") and len(run["meshes"])==31
    assert run["drivenMechanisms"]==18 and run["matrixReadbackMaxError"]<.0001
    assert all(v["walked"] and v["grounded"] and v["waypoints"]==v["reachedWaypoints"] for v in run["routes"])
    assert [h["submittedHit"] for h in run["samplePassages"]]==["bulkhead_prep","prep_forward_wall"] and not any(h["isolatedHit"] for h in run["samplePassages"])
    plan=read(OUT/"inspection-plan.json")
    corrections=[]
    for item in plan["openings"]:
        match=next(b for b in plan["boxes"] if b["name"]==item["name"] and b["min"]==item["oldMin"])
        corrections.append(dict(remove=match,insert=item["pieces"],sweepCentreLine=item["trace"]))
    write(OUT/"collision-repair.json",dict(sourceSHA256=sha(PACKAGE/"data/collision-proposal.json"),
        units="ship-local Unreal centimetres",submitted=run["submittedBoxCount"],isolated=run["shipCollisionBoxes"],
        replacements=corrections,shippingSphereRadiusCm=1,hits=run["samplePassages"]))
    for h in [720,1080]:
        folder=root/variant/str(h) if variant else root/str(h)
        cap=read(folder/"capture.json");record=read(folder/"tl26-run.json")
        assert [j["file"] for j in record["images"]]==[k+".png" for k in LABELS]
        assert all(j["eye"]==v["eye"] and j["target"]==v["target"] for j,v in zip(run["images"],record["images"],strict=True))
        for stem,label in LABELS.items():
            f=folder/(stem+".png")
            with Image.open(f) as im:
                assert im.size==(h*16//9,h)
                rgb=np.asarray(im.convert("RGB"));white=float(np.mean(np.min(rgb,axis=2)>=248)*100)
            digest=sha(f);assert digest==cap["images"][f.name]["sha256"]
            frames.setdefault(stem,{})[str(h)]=dict(path=f.relative_to(OUT).as_posix(),sha256=digest,nearWhitePercent=white,label=label)
    write(OUT/"originals.json",dict(source="ordinary Shipping renderer, isolated save and assembly",pack=EXPECTED,frames=frames))
    links="\n".join(f"| {label} | [720p]({frames[k]['720']['path']}) | [1080p]({frames[k]['1080']['path']}) |" for k,label in LABELS.items())
    walks="\n".join(f"| {ROUTES[r['route']]} | {r['reachedWaypoints']} / {r['waypoints']} | "+", ".join(f"{n:.2f}" for n in r["endFoot"])+" |" for r in run["routes"])
    contact=next(x for x in wrist if x["pose"]=="stowed")
    crossing=max(contact["contacts"],key=lambda v:v["maxDistanceFromWristCm"])
    state=read((root/variant/"720" if variant else root/"720")/"tl26-run.json")
    scale=state.get("inspectionLightScale",1)
    text=f"""# 汐原「听澜」TL-26 P0 隔离验收

冻结输入提交 `17b844aa`，SHA256SUMS 为 `{EXPECTED}`。归档状态为隔离导入、碰撞联验和实拍完成，前臂与采样头退修。正式桌面版未安装。

## 普通客户端实拍

| 机位 | 1280 × 720 | 1920 × 1080 |
| --- | --- | --- |
{links}

四机位来自同一隔离工程、同一材料和同一游戏曝光，水平视场角 76°。原包没有舱灯配置。最终检视灯为 5 盏中性点光源，强度分别为 {', '.join(f'{cd*scale:g}' for cd in [160,165,165,280,300])} cd。窗外灰台是验收地面。首轮较亮的四机位仍在 `shipping/720`、`shipping/1080`。两档原始 PNG 路径和 SHA 见 [originals.json](originals.json)。

## 装配与动作

31 件共 10,760 三角，全部挂船体根、单位变换，显示件均无碰撞。原生重开后保留双 UV 和单槽。三张私有色块贴图关闭 mip，船体绑定 `MI_TL26_Surface`，玻璃绑定 `M_Glass_TwoSided`。共享输入校验见 [shared-inputs.json](shared-inputs.json)。

实测船首 X {g['witnesses']['nose'][0]:.3f} cm，右舷采样舱轴心 Y {g['witnesses']['sampleAxis'][1]:g} cm，顶置传感器 Z {g['witnesses']['roofTop'][2]:g} cm。全部分件顶点位置集合与源数据的最大双向误差 {max(g['vertexSetMaxErrorCm'].values()):.6f} cm。18 组机构在 Shipping 中经过 {run['mechanismFrames']} 个姿态，读回组件位置和三个方向基向量。

## 通行与传递

现装角色胶囊半径 {run['radius']:g} cm、半高 {run['halfHeight']:g} cm，最大台阶 {run['stepHeight']:g} cm，最大步行坡度 {run['walkableSlope']:g}°。每条人物路线只在起点放置一次，随后靠角色移动组件行走，终点均站稳。下表为船体坐标，单位 cm。

| 路线 | 到达点位 | 终点脚底 X, Y, Z |
| --- | --- | --- |
{walks}

R1 两名角色分别行走，样本另验两个开口。R3 的四片连接颈门和准备间门设为关闭。R2 从交付表的舱门门槛起步。提案对活动件没有碰撞盒，地面沿展开坡道走上船及关门阻人尚无可用的活动碰撞。

在提交的 76 个静态碰撞盒中，球半径 1 cm 的样本探针分别命中 `bulkhead_prep` 与 `prep_forward_wall`。隔离配置保留原墙范围，将两只实盒分别拆成四只周边盒，共 82 只，两孔复测均畅通。要求作者在 `data/collision-proposal.json` 的新版本拆分这两项。传递窗净区 Y 125–185、Z 95–140；接收口中心 Y 297.3、Z 125，半径 28 cm。隔离盒按接收口外接矩形让开，冻包原件保持原状。

## 探头、坡脚和视线

* 交接段前臂到开启的外盖最近 {g['delivery']['minCm']:.3f} cm，出现在交接终点。按相邻采样之间的最大顶点位移，连续净距下界为 {g['delivery']['continuousLowerBoundCm']:.3f} cm。作者报告 9.9 cm 来自近似包络。参见 [geometry.json](geometry.json)。
* 回转叉架与上臂最紧处约 0.10 cm。覆盖全部动作段、两向复用同一路径，已按叉架底座、两侧颊板分别校核上臂、前臂和探头。横向分离或刚体运动位移下界均能证明无接触。证据见 [fork-clearance.json](fork-clearance.json)。
* **TL26-01**　`fbx/SM_TL26_Probe_Fore.fbx` 的臂身与 `fbx/SM_TL26_Probe_Head.fbx` 的采样段有真实表面交线。收回时还与筒体相交，最远交线离腕轴 {crossing['maxDistanceFromWristCm']:.2f} cm。该距离度量交线位置，不是穿透深度。请只在腕部改变臂身避让或采样头安装剖面，全段功能件与臂身交线应为 0；销轴设计接触单列。保留取样末端、接收口对中、开盖间隙和现有位置表。各关键姿态与交线点见 [wrist.json](wrist.json)。
* 登船坡道全展，`SM_TL26_BoardingRampLower` 最低 Z {g['ramp']['bottomZ']:.3f} cm，地面 Z {g['ramp']['groundZ']:g} cm，间隙 {g['ramp']['clearanceCm']:.3f} cm。
* 原生网格按坐姿眼点对采样区逐点投射，{sight['zoneVisible']} / {sight['zoneSamples']} 可见，被挡的 4 点落在采样头后方。驾驶位可见采样端；接收口本身由驾驶舱内衬遮住。[视线记录](sight.json)

原生资产位于独立 HostProject 的 `/Game/Wayfarer/InspectionTL26/`。逐件重开见 [reopen.json](reopen.json)，原始路线足迹、孔口命中及角色参数见 [Shipping 运行记录](shipping/720/tl26-run.json)。
"""
    (OUT/"review.md").write_text(text,encoding="utf-8")
    author=f"""请在 ART-SHIP-TL26-survey-v1 下另开一个腕部与样本碰撞增量目录。冻结 staging-p0。先读 Starship-Unreal-Lab/Automation/Evidence/TL26SurveyP0/review.md、wrist.json 和 shipping/720/tl26-run.json。

1. 只处理 SM_TL26_Probe_Fore.fbx 的 link/wrist_hub 与 SM_TL26_Probe_Head.fbx 的 sampler/canister 接口。收回时臂身和筒体存在真实交线，最远处距腕轴 {crossing['maxDistanceFromWristCm']:.1f} cm。请优先在前臂给采样筒留出避让，保住采样点、接收口轴线、叉架、各关键姿态和现有材质槽。期望收回及全部动作插值中，活动采样筒/采样杆与臂身和腕轴套的非铰接表面交线为 0。明确列出实际允许接触的销轴配合面，并交代最紧的姿态和位置。
2. 修订 data/collision-proposal.json 的 bulkhead_prep（仅覆盖 Y 89–360 的那只盒）和 prep_forward_wall。在现有墙包络内绕开传递窗 Y 125–185、Z 95–140，以及接收口中心 Y 297.3、Z 125、半径 28 cm。期望两次原位半径 1 cm 的样本扫掠都无命中，门框和窗台仍能挡住角色。隔离版拆盒的数据在 inspection-plan.json 的 openings。

只交实际改件、局部碰撞差异、全行程最小距离或交线表及同角度收回细节灰模。已通过的走路路线、现有舱体材质和四组机位沿用工程证据。坡脚 {g['ramp']['clearanceCm']:.2f} cm 已得到确认，本轮保持现有坡道约定。"""
    (OUT/"for-claude.txt").write_text(author,encoding="utf-8")
    print("verified",sum(len(d) for d in frames.values()),"originals",str(OUT/"review.md"))
if __name__=="__main__":finish(sys.argv[1] if len(sys.argv)>1 else "")

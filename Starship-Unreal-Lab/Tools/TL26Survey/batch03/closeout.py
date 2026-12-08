"""Cross-check the reports and write a concise engineering receipt with original-image links."""
from collections import Counter
from pathlib import Path
import numpy as np
from scope import OUT,B2,read,write,sha
from poses import FOLLOW,HEAD,packed,IDENTITY

def end():
    sel=read(OUT/"selection.json"); reimport=read(OUT/"native-reopen.json")
    originals=read(OUT/"originals.json"); metric=read(OUT/"fit-measurements.json")
    sweeps=read(OUT/"mechanism-sweeps.json");wrist=read(OUT/"native-wrist.json")
    sight=read(OUT/"pilot-sight.json");door=read(OUT/"receiving-door.json")
    b3=read(OUT/"after/inspection-plan.json");run=read(OUT/"shipping/after/720/tl26-run.json")
    assert len(reimport)==19 and len(run["meshes"])==47 and run["shipCollisionBoxes"]==86
    assert run["mechanismFrames"]==len(b3["cycle"]) and run["matrixReadbackMaxError"]<.003
    assert len(run["routes"])==5 and all(x["walked"] for x in run["routes"]),run["routes"]
    labels=Counter(f["label"] for f in b3["cycle"])
    def matrix(label,t,name):
        f=next(x for x in b3["cycle"] if x["label"]==label and x["t"]==t)
        return np.array(f["transforms"]["SM_TL26_"+name]).reshape(3,4)
    def displacement(label,name):
        return float(np.linalg.norm(matrix(label,1,name)[:,3]-matrix(label,0,name)[:,3]))
    travel={}
    for label,part,target in (("cradle-unlock-1","CradleKnob",1.2),("carrier-draw-1","CoreCarrier",12),
                              ("archive-travel-1","ArchiveCassette",16),("archive-travel-2","ArchiveCassette",12),
                              ("archive-travel-1","ArchiveSlide",8),("archive-travel-2","ArchiveSlide",6),
                              ("glovebox-1","GloveboxLatch",2),("glovebox-2","GloveboxDoor",22.5),("glovebox-3","GloveboxTray",24)):
        travel[label+"/"+part]=displacement(label,part)
        assert abs(travel[label+"/"+part]-target)<.002,(label,part,target,travel)
    for segment in (1,2):
        label=f"archive-travel-{segment}"
        for k in ("SampleMain","SampleControl","CassetteBarMain","CassetteBarControl"):
            assert abs(displacement(label,k)-displacement(label,"ArchiveCassette"))<.002
            assert np.allclose(matrix(label,1,k)[:,:3],matrix(label,0,k)[:,:3],atol=2e-6)
    assert displacement("archive-travel-3","ArchiveCassette")==0
    arm=[f for f in b3["cycle"] if np.linalg.norm(np.array(f["transforms"].get(HEAD,packed(IDENTITY)))-packed(IDENTITY))>.01]
    assert arm and all(all(f["transforms"][k]==f["transforms"][HEAD] for k in FOLLOW) for f in arm)
    assert all(np.allclose(f["transforms"]["SM_TL26_PortInnerDoor"],packed(IDENTITY)) for f in b3["cycle"] if f["label"].startswith("glovebox-"))
    assert all(v["continuousLowerBoundCm"]>0 for v in wrist["pairs"].values())
    deviations={k:v["witnesses"] for k,v in sweeps.items() if v["strictCrossings"]}
    for k,v in {"tubeToFourPadsCm":.03,"innerBoreRadialClearanceCm":.3,"runnerToSlideCm":.1,"slideToFixedRailCm":.1,"stopFixedToSlideCm":.1,"stopSlideToRunnerCm":.1,
                "gloveDoorReturnToSealCm":.05,"gloveDoorToGuideCm":.2,"latchToKeeperCm":.3,"trayToGlovesMinCm":.6,
                "sampleCupOutletMinCm":1.25,"archiveOverStaticBoxCm":11}.items():
        if abs(metric[k]-v)>.03:deviations[k]=dict(measured=metric[k],reference=v)
    assert all(v["continuousLowerBoundCm"]>0 for v in door.values())
    assert abs(door["glovebox"]["minimumCm"]-5.9)<.02 and abs(door["landingShelf"]["minimumCm"]-3.0)<.02
    assert len(metric["gloveAxisFirstHitFromCentreCm"])==2 and min(metric["gloveAxisFirstHitFromCentreCm"])>=19
    assert sight["visible"]==77 and sight["blocked"]==sight["baselineBlocked"]==[50,51,52,53]
    photos={}
    for v in ("before","after"):
        photos[v]={}
        for h in (720,1080):
            folder=OUT/"shipping"/v/str(h);cap=read(folder/"capture.json")
            photos[v][h]=len(cap["images"])
            assert cap["ordinaryShipping"] and all(cap["safety"][n]==0 for n in ("exitCode","windows","endpoints"))
    result=dict(scope="isolated ordinary Shipping only",accepted=not deviations,triangles=sum(v["triangles"] for v in sel["after"].values()),
                actorMatrixMaxError=run["matrixReadbackMaxError"],probeFramesWithMotion=len(arm),wrist=wrist["pinRadialClearanceCm"],sight=sight,
                door=door,sweeps=sweeps,travelCm=travel,metrics=metric,photos=photos,views=len(originals),deviations=deviations,
                baseline=sha(B2/"selection.json"),nativeVerification=sha(OUT/"native-reopen.json"),captureIndexSHA256=sha(OUT/"originals.json"))
    write(OUT/"acceptance.json",result)
    lines=["# 听澜 TL-26 · BATCH-03 隔离验收","",
      ("通过本轮隔离验收。" if not deviations else "存在需复核的差异，逐项记录在 acceptance.json 的 deviations。"),
      "普通 Shipping 使用 BATCH-02 同一观察程序、灯光和相机。冻结作者包只读，交付范围为 12 项建模与机构展示。","","## 装配与活动件","",
      f"按 g1 → g3 → g2 叠加。最终 {len(run['meshes'])} 件、{result['triangles']:,} 三角。导入并重开 19 个私有网格。各件 2 层 UV、船体根单位变换，玻璃及其余网格的槽均核对。",
      f"沿用 B2 的 85 个碰撞盒，本轮增加 prep_core_cradle。{len(run['routes'])} 段胶囊行走记录均走完。普通客户端驱动 {run['mechanismFrames']} 帧，相对位置和基轴读回最大差 {run['matrixReadbackMaxError']:.7f}。",
      f"腕部夹角 {wrist['relativeRangeDeg'][0]:.2f}° 至 {wrist['relativeRangeDeg'][1]:.2f}°。样筒与托芯随采样头，前臂与采样头组分离，腕销径向余量 {wrist['pinRadialClearanceCm']:.3f} cm。坐姿 77/81，四个遮挡采样点与 B2 相同。",
      "","| 实测位置 | 最小间隙或行程（cm） |","|---|---:|",
      f"| 样筒至卧座支承垫 | {metric['tubeToFourPadsCm']:.3f} |",
      f"| 托芯外圆至筒内孔，径向 | {metric['innerBoreRadialClearanceCm']:.3f} |",
      f"| 样筒与托芯最近实际表面 | {metric['tubeToCarrierMinCm']:.3f} |",
      f"| 接收口内门扫过箱体 / 落盘板 | {door['glovebox']['minimumCm']:.3f} / {door['landingShelf']['minimumCm']:.3f} |",
      f"| 手套箱门折边至密封框 / 门边至导向 / 锁舌至扣座 | {metric['gloveDoorReturnToSealCm']:.3f} / {metric['gloveDoorToGuideCm']:.3f} / {metric['latchToKeeperCm']:.3f} |",
      f"| 抽盘至手套 / 样杯经过进样口 | {metric['trayToGlovesMinCm']:.3f} / {metric['sampleCupOutletMinCm']:.3f} |",
      f"| 左右手套口沿轴线至首个表面 | {metric['gloveAxisFirstHitFromCentreCm'][0]:.2f} / {metric['gloveAxisFirstHitFromCentreCm'][1]:.2f} |",
      f"| 档案匣滑座两级 / 到头两级 | {metric['runnerToSlideCm']:.3f} / {metric['slideToFixedRailCm']:.3f}；{metric['stopFixedToSlideCm']:.3f} / {metric['stopSlideToRunnerCm']:.3f} |",
      "","卧座按松钮、摆扣、翻臂的顺序驱动。采样筒落座后可抽芯 12 cm。档案匣在架、半抽、全抽为 0、16、28 cm，中间滑轨走一半，压条在全抽后翻开。手套箱锁舌退 2 cm、门升 22.5 cm、工作盘拉出 24 cm，抽盘时接收口内门闭合。",
      f"有限步长按直线 ≤0.5 cm、转角约 1° 逐对检测，构件间实测穿面交线 {metric['strictCrossings']}。接收口内门与探腕另附全程保守余量。设计接触和机构销孔分开计量。",
      "",f"留样匣全抽时前沿越过 B2 静态碰撞盒 {metric['archiveOverStaticBoxCm']:.2f} cm。原碰撞方案用于本次验收。手套为静态下垂姿态，样本沿用占位色。",
      "","## 原图","",f"共 {len(originals)} 个独立机位/姿态组合。两档共新拍 {sum(sum(v.values()) for v in photos.values())} 张，重复基线按机位、状态和 SHA 引用。[逐机位对照](原图对照.md) · [原图路径与 SHA256](originals.json) · [完整测量](acceptance.json)。"]
    (OUT/"验收简报.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    print("Engineering receipt",result["accepted"],"differences",deviations,flush=True)

if __name__=="__main__":end()

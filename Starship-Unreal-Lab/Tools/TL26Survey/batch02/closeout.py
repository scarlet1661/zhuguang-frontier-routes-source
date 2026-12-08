"""Human receipt derived from the isolated client and its original PNG index."""
from pathlib import Path
from scope import OUT, read, write
import sys

def finish():
    rep=read(OUT/"acceptance.json");w=rep["wrist"];p=rep["probeAndR4"];d=rep["doorsAndTray"];s=rep["sight"];g=rep["ordinary"]
    gate=d["oppositeGate"];limits=w["pairs"];diagrams=OUT/"对照原图.md"
    assert all(v["continuousLowerBoundCm"]>0 for v in limits.values())
    assert all(r["continuousLowerBoundCm"]>0 for rows in p["forwardSegments"].values() for r in rows)
    assert all(v["continuousLowerBoundCm"]>0 for k,v in d.items() if k!="oppositeGate")
    assert s["blocked"]==s["baselineBlocked"]==[50,51,52,53]
    assert all(abs(gate["ends"][k]["widthCm"]-48.4)<.01 and abs(gate["ends"][k]["heightCm"]-4.4)<.01 for k in ("lab","prep"))
    routes=g["routes"];failed=[r for r in routes if not r["walked"]]
    lines=["# 听澜 TL26-BATCH-02 隔离验收","",
      "三组增量的 17 条替换记录合并为 15 个最终网格。采样舱内饰取第二组，外壳取第三组。改前使用 P0 加 P1 分析仪器，改后保留全船 31 个分件，三角形从 12,297 增至 17,563。",
      "","## 机构和通行","",
      "| 项目 | 工程实测 |","|---|---|",
      f"| 探腕与采样头 | 相对角覆盖 {w['relativeRangeDeg'][0]:.1f}° 至 {w['relativeRangeDeg'][1]:.2f}°，非铰接表面交线为零。腕销与套孔径向最小余量 {w['pinRadialClearanceCm']:.3f} cm，轴向啮合 {w['axialEngagementCm']:.2f} cm。 |",
      f"| 接近到交接 | 前臂与开启的外盖最小实测 {p['forearmToOpenCover']['minimumCm']:.3f} cm，出现在交接终点。 |",
      f"| 准备间内门与传递窗 | 内门全开最近 {d['port_inner_door']['minimumCm']:.3f} cm。两侧窗盖开合 100°，关闭到密封面 {gate['ends']['prep']['closedLidToSealCm']:.3f} / {gate['ends']['lab']['closedLidToSealCm']:.3f} cm。梭盘全行程 66 cm，距导轨最近 {d['pass_tray']['minimumCm']:.3f} cm。 |",
      f"| 颈部门 | 四片各滑 51 cm，最低到密封轨 {min(v['minimumCm'] for k,v in d.items() if k.startswith('door_neck_')):.3f} cm。 |",
      f"| 检修平台 | 探臂来回全序列最近 {p['platformMinCm']:.3f} cm。R4 脚线至止脚板扣除 32 cm 胶囊半径，净余 {p['r4MarginCm']:.3f} cm。 |",
      f"| 坐姿看采样区 | {s['visible']} / 81，改前改后逐点相同。零起始的 {', '.join(map(str,s['blocked']))} 被采样头遮挡。 |",
      f"| 隔离客户端 | {g['boxes']} 个碰撞盒。两条原路径的半径 1 cm 球探针穿过，两条下移到实体的对照均命中。{g['mechanisms']} 组机构，共 {g['frames']} 个驱动帧。 |",
      "","### 普通客户端步行","",
      "| 路线 | 已到路径点 | 终点 |","|---|---|---|"]
    for r in routes:
        lines.append(f"| {r['route']} | {r['reachedWaypoints']} / {r['waypoints']} | "+("走通" if r['walked'] else "受阻 "+str(r.get('forwardBlocker','')))+" |")
    lines+=["",f"梭盘停在一侧时，对侧关盖下方的闸口实测 {gate['widthCm']:.1f} × {gate['heightCm']:.1f} cm。需要两端同时隔离时，这项设计仍有开口。",
      "","## 画面对照","",f"普通 Shipping，共 {g['distinctEyes']} 组机位与姿态，720p、1080p 各拍改前与改后，共 {g['images']} 张。24 组为玩家视线或整船机位，另 45 组按作者部件眼点在完整装配中拍摄。",
      "","[逐张查看两档改前、改后图](对照原图.md) · [原图 SHA-256](originals.json) · [工程测量数据](acceptance.json)",
      "","[玩家机位总览一](player-views-1.jpg) · [总览二](player-views-2.jpg) · [总览三](player-views-3.jpg)",
      "","采用 P0 的中性验收灯位与灯光系数 0.065，各对照共用同一镜头与光照。准备间传递窗能辨认梭盘凹座和导轨，归档柜走近可见抽匣和止挡，船尾斜视能看到散热片。值班位的显示器与桌下仍在暗部。",
      "","### 一处画面留项","","颈门内侧在两版都很暗，原大只能辨出门侧的几条亮边。四扇门的行程与净距已有独立证据；该机位的门槛、门槽外观暂留待正式舱灯。复核文件为 shipping/after/720/B2_09_neck_inside_mat.png 和同名 1080p 图，目标是在原机位区分门扇、门槽与门槛。",
      "","三组作者包保持冻结。工程数据来自隔离导入后重开的 UE 网格和普通客户端，正式装配沿用现有版本。"]
    (OUT/"验收简报.md").write_text('\n'.join(lines)+'\n',encoding='utf8')
    print("walk failures",failed,"pictures",g["images"])
if __name__=="__main__":finish()


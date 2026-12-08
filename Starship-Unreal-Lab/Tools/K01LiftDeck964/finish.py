"""Publish the isolated build only after the passage and stow checks pass."""
from pathlib import Path
import shutil
from client import art, game, obs, out, mount, prior
from Workflow.shared_markdown import insert_before

b=game.read(obs/"build.json")
root=out/"shipping"/b["sha256"][:12]
clear=game.read(out/"clearance.json")
assert clear["clientPoses"]==2649 and not clear["triangleIntersections"] and min(clear["floorUnderfaceMarginCm"].values())>0
for camera in ("exterior","door"):
    proof=game.read(root/camera/"phase-110.json")
    assert proof["passed"] and proof["actualPackagedClient"] and not proof["personalSaveAccessed"]
    assert proof["presentationMetrics"]["normalSessionUnchanged"]
    assert game.read(root/camera/"capture_summary.json")["binarySha256"]==b["sha256"]
proof=game.read(root/"exterior/phase-110.json")
trip=next(x for x in proof["presentationMetrics"]["checks382"] if x.get("wideMs")==23000)
assert trip["bayUnits"]==8 and not trip["busy"] and not trip["carrier"] and trip["minGateClearCm"]>0
assert abs(trip["leftCm"]-2.5)<.02 and abs(trip["rightCm"]-2.5)<.02
art.prepare_playable(obs/b["binary"],output=out,build_name="K01-LiftDeck964-"+b["sha256"][:12],
    release_manifest=art.NORMAL/"static.json",overlay=mount,
    shipping_symbols=prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
info=game.read(out/"playable.json")
launcher=Path(info["workingDirectory"])/"逐光.exe"
if not launcher.is_file():shutil.copy2(game.read(prior.out/"playable.json")["launcher"],launcher)
game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
note=f"""## MAIN964 · 红隼满台宽货入舱与空台回收（隔离）

- 沿用 MAIN963 外侧支座。空台在横移穿过内门导轨前降低 7 cm。内门门叶和导框绕货道中线同步展宽，实测净宽 195 cm。
- 普通 Shipping 用 190 × 164 × 122.9 cm 的实体测试货走实际装载路线，门杆左右各余 {trip['leftCm']:.2f} / {trip['rightCm']:.2f} cm。货位 {trip['bayIndex']+1} 收到 8 U，搬运车返回，随后收空台。试货与独立测试存档仅用于验收。
- 空台原生运动取样 2,649 姿态，使用装配网格复核板身、两支座及两销耳与折叠内门、导轨和货舱底板的交线；原穿模处已清。证据 Automation/Evidence/K01LiftDeck964，桌面版保留原状。"""
log=art.LAB.parent/"Starship-Interior/docs/并行开发.md"
insert_before(log,"## MAIN963 ·",note,identity="## MAIN964 ·")

"""Expose the verified isolated build and record the review."""
import shutil
from pathlib import Path
from client import art, baseline, game, obs, out
from Workflow.shared_markdown import insert_before

sel=Path(game.read(out/"selected-assets.json")["directory"])
sweep=game.read(out/"full-leaf-sweep.json")
assert len(sweep["before"])==len(sweep["after"])==201
assert all(set(b)<=set(a) for a,b in zip(sweep["before"],sweep["after"]))
assert not any("00695" in p or "00710" in p for pose in sweep["after"] for p in pose)
for mode in ("open","close","detail"):
    summary=game.read(out/"shipping"/sel.name/mode/"capture_summary.json")
    assert summary["mountFilesSha256"]==game.digest(sel/"mounted/files.json")
for name in ("cover-cycle.mp4","cover-cycle.webp","half-before-after.jpg","grey-pair.jpg"):
    assert (out/"review"/name).stat().st_size>10000
b=game.read(obs/"build.json")
art.prepare_playable(obs/b["binary"],output=out,build_name="K01-Belly966-"+sel.name,
                     release_manifest=art.NORMAL/"static.json",overlay=sel/"mounted",
                     shipping_symbols=baseline.prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
info=game.read(out/"playable.json");launcher=Path(info["workingDirectory"])/"逐光.exe"
if not launcher.is_file():shutil.copy2(game.read(baseline.out/"playable.json")["launcher"],launcher)
game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
note="""## MAIN966 · 红隼船腹双盖浅压筋与左端折边（隔离）

- 每扇两道压筋，模面最高 2.1 cm；外缘回折，分缝前收平。左端活动方耳缩入板边，固定压座的方形端框收短。合计 13 个同名显示分件原生导入、重开；沿用 MAIN965 程序、机构和装货台。
- 两扇完整装配与固定压座按 201 个行程位置比较，未出现新增相交部件对，两块成形面没有相互或与固定座穿面。普通 Shipping 从船腹近机位分别驱动开启和关闭。720p 连续录像在半开处定格，另附 1080p 原帧、同机位改前改后及两视角灰模。文件位于 Automation/Evidence/K01Belly966/review，试玩入口见同级 playable.json。"""
insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN965 ·",note,identity="## MAIN966 ·")

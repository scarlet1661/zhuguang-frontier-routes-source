"""Stage the verified stow animation in the isolated playable build."""
import shutil
from pathlib import Path
from client import art, game, obs, out, prev
from Workflow.shared_markdown import insert_before

build = game.read(obs / "build.json")
digest = build["sha256"]
for view in ("belly", "hatch"):
    path = out / "shipping" / digest[:12] / view / "capture_summary.json"
    assert game.read(path)["binarySha256"] == digest
motion = game.read(out / "review/motion.json")
assert motion["frames"] == 121
art.prepare_playable(obs / build["binary"], output=out, build_name="K01-LiftDeck965-" + digest[:12],
                     release_manifest=art.NORMAL / "static.json", overlay=prev.mount,
                     shipping_symbols=prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
info = game.read(out / "playable.json")
launcher = Path(info["workingDirectory"]) / "逐光.exe"
if not launcher.is_file():
    shutil.copy2(game.read(prev.out / "playable.json")["launcher"], launcher)
game.write(out / "playable.json", dict(info, launcher=str(launcher), installedOnDesktop=False))
note = """## MAIN965 · 红隼空货台连续收回（隔离）

- MAIN964 的末两张图从剩余 17.2% 跳到收妥。空台和舷梯入腹后，两扇盖板的原生回程合盖段从 0.31 s 调到 1.20 s。复用 MAIN964 货运通道、模型和空间轨迹。
- 在相同船腹机位和盖板近景各取 121 个普通 Shipping 原生画面。每帧间隔两次 60 Hz 机构更新，记录板身、两处支座、舷梯及前后盖板的资产、可见性与变换。原速全程和半速合盖见 Automation/Evidence/K01LiftDeck965/review。"""
insert_before(art.LAB.parent / "Starship-Interior/docs/并行开发.md", "## MAIN964 ·", note, identity="## MAIN965 ·")

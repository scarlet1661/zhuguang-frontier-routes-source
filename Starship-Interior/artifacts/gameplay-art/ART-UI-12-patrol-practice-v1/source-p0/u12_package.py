# ART-UI-12 (Claude): freezes work-p0 into staging-p0 (refuses to overwrite). Checks first: ArtRequests top is still MAIN385, the contract,
# the copy rules and the Review385 originals index are the versions this build read, every base comes from a listed original with the
# listed SHA, and every check passed. Ships the page, the derived bases (originals stay in Review385 and are referenced by path + SHA), the
# 26 player images, the map, the Slate parameters, the check data, the board and the source; flags stay false.
# Usage: python u12_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, shutil, hashlib
ROOT, K = sys.argv[1:3]
SRC, W, OUT = os.path.join(K, "source-p0"), os.path.join(K, "work-p0"), os.path.join(K, "staging-p0")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-practice-main383.json"); IDX = os.path.join(UL, "Automation", "Evidence", "Review385", "originals-for-claude.json")
heads = [l for l in open(AR, encoding="utf-8").read().splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN386") and heads[1].startswith("## MAIN385"), ("ArtRequests has a newer top section - read it first", heads[0])
assert sha(CON) == "262492a1e8e9244dd04e87ab11ede577a785f780c9d3176d82973b3de1704cea", "contract changed"
assert sha(RULES).startswith("9b9e7d27"), "copy rules changed"
assert sha(IDX).startswith("8808bae5"), "Review385 originals index changed"
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in J(IDX)["images"]}
B = J(W, "bases", "bases.json"); used = []
for r in B:
    p = os.path.join(ROOT, r["source"]); assert listed[os.path.normcase(os.path.normpath(p))] == r["sourceSha256"] == sha(p), r["source"]
    assert sha(os.path.join(W, "bases", r["out"])) == r["outSha256"], r["out"]; used.append({"file": r["source"], "sha256": r["sourceSha256"], "base": r["out"], "paneTreatment": r["paneTreatment"]})
CK = J(W, "data", "checks.json"); OC = J(W, "data", "hud-occlusion.json"); ME = J(W, "data", "keep-measured.json"); SH = J(W, "shots", "shots.json")
assert CK["passed"] and not CK["failures"] and OC["passed"] and ME["passed"] and not SH["errors"], "checks failed"
assert not any(e["overflow"] for v in SH["rects"].values() for e in v), "overflow"
assert len(SH["shots"]) == 26 and sorted(CK["counts"]) and CK["counts"]["dblclick"] > 0 and CK["counts"]["flows"] == 8, "check coverage"
assert not os.path.exists(OUT), "staging-p0 exists (frozen)"
for d in ("bases", "shots/720", "shots/1080", "data", "source-p0"): os.makedirs(os.path.join(OUT, d))
BOARD = "ui12-p0-紧凑演练HUD.png"
for f in ("session.html", "command-map.md", BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
for f in sorted(os.listdir(os.path.join(W, "bases"))): shutil.copy2(os.path.join(W, "bases", f), os.path.join(OUT, "bases", f))
for t in ("720", "1080"):
    for f in sorted(os.listdir(os.path.join(W, "shots", t))): shutil.copy2(os.path.join(W, "shots", t, f), os.path.join(OUT, "shots", t, f))
for f in ("session-data.json", "slate-layout.json", "keep-measured.json", "hud-occlusion.json", "checks.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
shutil.copy2(os.path.join(W, "shots", "shots.json"), os.path.join(OUT, "data", "shots.json"))
for f in sorted(os.listdir(SRC)):
    if f.endswith((".py", ".js", ".html", ".json")): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-p0", f))
P = os.path.join(UL, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private")
inst = {f: sha(os.path.join(P, f)) for f in ("WayfarerClientHUD.cpp", "WayfarerGameRuntime.cpp", "WayfarerPursuit.cpp", "WayfarerWorkbench298.inl", "WayfarerPatch323Audit.inl")}
json.dump({"id": "ART-UI-12-P0", "task": "MAIN383 contract; MAIN384 / MAIN385 给Claude", "candidateOnly": True, "unrealVerified": False, "gpuVerified": False, "installed": False,
           "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)}, "copyRules": sha(RULES), "artRequests": {"sha256": sha(AR), "top": heads[:3]},
           "originals": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "client": "ordinary Shipping 2ba44b08b8df474cb875541c17b50f414273bcd7fd416f7c9cb65cc4a2066ca9",
                         "used": used, "notUsed": ["terminal-r2/shipping/720|1080/practice-return.png: same moment and camera as practice-arrived"], "copied": 0},
           "installedSourceRead": inst,
           "checks": {"interaction": {"checks": CK["checks"], "failures": len(CK["failures"]), "counts": CK["counts"]}, "hudOcclusion": {"comparisons": OC["checked"], "overlaps": len(OC["overlaps"])},
                      "lampRemeasure": ME["passed"], "playerImages": len(SH["shots"]), "pageErrors": len(SH["errors"]), "overflow": 0},
           "notIncluded": ["N374-01 (next actual UI-11 delivery)", "other drills keep the installed pane"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 推进舱抢修演练 · 紧凑 HUD 与暂停／结果页（P0 候选）\n\n"
    "- `session.html`：可点样板，可切 720p／1080p。含契约 8 组状态（外加出发），以及备用的暂停、进入接应区、错过接应区。审阅栏显示底图出处、字段和命令记录；加 `?card=1` 只看玩家画面。字体引用 `../../../freight-art-v132/fonts/HarmonyOS_Sans_SC/`。\n"
    "- `shots/720/`、`shots/1080/`：13 个状态两档的无标注玩家图，共 26 张。\n"
    "- `command-map.md`：状态与画面对照、12 个现有命令的映射、文案改动、Slate 要点、遮挡、检查和缺口。\n"
    "- `data/slate-layout.json`：Slate 参数，包括锚点、尺寸、字体、出现与可点条件、琥珀顺序、StructureKey 和输入规则。\n"
    "- `bases/`：Review385 terminal-r2 原图派生的底图，8 种两档。`bases.json` 记录原图路径、SHA 和处理方式。本包不复制原图。\n"
    "- `data/`：灯位复测、HUD 遮挡比对（%d 次，重叠 %d）、交互检查（%d 项，失败 %d）、玩家图记录。\n"
    "- `%s`：总览板，标注写在图外。\n"
    "- `source-p0/`：可复现脚本。\n"
    "- 标记：候选，未接入 Unreal、未做 GPU 验证、未安装。N374-01 不在本包。\n" % (OC["checked"], len(OC["overlaps"]), CK["checks"], len(CK["failures"]), BOARD))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")))

# ART-UI-12 motion stage (Claude): freezes work-motion into staging-motion (refuses to overwrite). Checks first: ArtRequests top, the motion
# contract, the copy rules, the Review386 index, P0 unchanged file by file, every check passed. Ships the increment page (P0 bases by
# relative path, nothing of P0 copied), the parameter and access tables, the two short samples with their frame strips, the key frames,
# the Review386 occlusion evidence, the data and the source. Flags stay false.
# Usage: python u12m_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT, P0 = (os.path.join(K, d) for d in ("work-motion", "source-motion", "staging-motion", "staging-p0"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-motion-main386.json"); IDX = os.path.join(UL, "Automation", "Evidence", "Review386", "originals-for-claude.json")
heads = [l for l in open(AR, encoding="utf-8").read().splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN387") and heads[1].startswith("## MAIN386"), ("ArtRequests has a newer top section - read it first", heads[0])
assert sha(CON).startswith("b362d4e8"), "motion contract changed"
assert sha(RULES).startswith("9b9e7d27"), "copy rules changed"
assert sha(IDX).startswith("863f12be"), "Review386 index changed"
assert sha(os.path.join(P0, "SHA256SUMS.txt")) == "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "P0 SHA256SUMS changed"
for l in open(os.path.join(P0, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(P0, l[66:])) == l[:64], ("P0 file changed", l)
CK = J(W, "checks", "motion-checks.json"); CMP = J(W, "checks", "endstate-compare.json"); OCC = J(W, "occlusion386.json"); CAP = J(W, "capture", "capture.json")
assert CK["passed"] and not CK["failures"] and CMP["passed"] and OCC["passed"] and not CAP["pageErrors"], "checks failed"
assert len(CMP["presets"]) == 26 and len(CMP["events"]) == 6 and len(CAP["samples"]) == 2 and all(3 <= s["seconds"] <= 6 for s in CAP["samples"].values())
assert not os.path.exists(OUT), "staging-motion exists (frozen)"
for d in ("keys", "occlusion386", "bases386", "data", "source-motion"): os.makedirs(os.path.join(OUT, d))
TOP = ["motion.html", "motion-params.md", "access-table.md", "motion-a-抢修阶段连续切换-720p.gif", "motion-b-暂停恢复结果-720p.gif", "motion-a-抢修阶段连续切换-逐帧.png",
       "motion-b-暂停恢复结果-逐帧.png", "motion-00-关键帧总览.png", "occlusion386-三灯对照.png"]
for f in TOP: shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
for d in ("keys", "occlusion386", "bases386"):
    for f in sorted(os.listdir(os.path.join(W, d))): shutil.copy2(os.path.join(W, d, f), os.path.join(OUT, d, f))
for src, dst in ((("occlusion386.json",), "occlusion386.json"), (("checks", "motion-checks.json"), "motion-checks.json"), (("checks", "endstate-compare.json"), "endstate-compare.json"),
                 (("capture", "capture.json"), "capture.json"), (("data", "motion-slate.json"), "motion-slate.json")):
    shutil.copy2(os.path.join(W, *src), os.path.join(OUT, "data", dst))
for f in sorted(os.listdir(SRC)):
    if f.endswith((".py", ".js")): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-motion", f))
assert len(os.listdir(os.path.join(OUT, "keys"))) == 8 and len(os.listdir(os.path.join(OUT, "occlusion386"))) == 4 and len(os.listdir(os.path.join(OUT, "bases386"))) == 4
html = open(os.path.join(OUT, "motion.html"), encoding="utf-8").read(); assert html.count('"../staging-p0/bases/') == 16 and '"bases/' not in html
json.dump({"id": "ART-UI-12-motion", "task": "MAIN386 contract ART-UI-12-patrol-motion-main386", "candidateOnly": True, "unrealVerified": False, "gpuVerified": False, "installed": False,
           "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)}, "copyRules": sha(RULES), "artRequests": {"sha256": sha(AR), "top": heads[:2]},
           "p0": {"path": "Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-p0", "sha256sums": sha(os.path.join(P0, "SHA256SUMS.txt")), "unchanged": True,
                  "used": ["session.html (built into motion.html with the motion layer; bases by ../staging-p0/bases/)", "data/shots.json", "data/keep-measured.json", "shots/ (end-state compare)"]},
           "review386": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "client": OCC["client"], "frames": [f for t in OCC["tiers"].values() for f in t["frames"]], "copied": 0},
           "checks": {"motion": {"checks": CK["checks"], "failures": 0, "counts": CK["counts"]}, "endState": {"presets": len(CMP["presets"]), "events": len(CMP["events"]), "maxDiff": 0},
                      "occlusion386": {t: {"comparisons": v["hud"]["comparisons"], "overlaps": len(v["hud"]["overlaps"])} for t, v in OCC["tiers"].items()},
                      "samples": {k: {"seconds": s["seconds"], "frames": s["frames"], "events": len(s["events"])} for k, s in CAP["samples"].items()}},
           "notIncluded": ["N374-01 (next actual UI-11 delivery)", "Blender renders / long clips", "new keys, commands, fields, settings"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 紧凑 HUD 动效增量（候选）\n\n"
    "- `motion.html`：可点增量，即 P0 样板加两条装饰提示；审阅栏多一个「减少动态效果」开关。须与 `staging-p0` 放在同一目录，底图按相对路径引用 P0，不复制。加 `?card=1` 只看玩家画面。\n"
    "- `motion-params.md`：Slate 参数表（真实状态与装饰分开）、删掉的装饰、接入要点、检查结果，以及 Review386 三灯遮挡复核。\n"
    "- `access-table.md`：备用的减少动态效果与输入可达性核对表。\n"
    "- `motion-a-抢修阶段连续切换-720p.gif`、`motion-b-暂停恢复结果-720p.gif`：两段 5 s 浏览器短样；对应的逐帧图为 `*-逐帧.png`。\n"
    "- `keys/`：两档各 4 张关键帧（提示首帧、终态、暂停首帧）；总览为 `motion-00-关键帧总览.png`。\n"
    "- `occlusion386-三灯对照.png`、`occlusion386/`：P0 HUD 叠在 Review386 白灯原图上（接近、进入两帧，两档）；`bases386/` 是这几张用到的去旧面板底图。\n"
    "- `data/`：遮挡复核（比对 %d 次，重叠 0）、动效检查（%d 项，失败 0）、终态逐像素比对（%d 张，最大差 0）、短样时间线、Slate 参数 JSON。\n"
    "- `source-motion/`：可复现脚本。\n"
    "- 标记：候选，未接入 Unreal、未做 GPU 验证、未安装。P0 包冻结未动。N374-01 不在本包。\n"
    % (sum(v["hud"]["comparisons"] for v in OCC["tiers"].values()), CK["checks"], len(CMP["presets"]) + len(CMP["events"])))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")))

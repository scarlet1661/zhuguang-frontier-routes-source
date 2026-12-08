# ART-UI-12 MAIN388/389 close-out (Claude): freezes work-main389 into staging-main389 (refuses to overwrite). A record only: no page,
# screenshot or render. Checks first: ArtRequests top (MAIN389 over MAIN388), copy rules, motion contract, Review388 index, the three frozen
# packages unchanged file by file, the data results, and that the written record carries the measured numbers.
# Usage: python u12r_package389.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-main389", "source-main389", "staging-main389"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-motion-main386.json"); IDX = os.path.join(UL, "Automation", "Evidence", "Review388", "originals-for-claude.json")
heads = [l for l in open(AR, encoding="utf-8").read().splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN389") and heads[1].startswith("## MAIN388"), ("ArtRequests has a newer top section - read it first", heads[:2])
assert sha(RULES).startswith("9b9e7d27") and sha(CON).startswith("b362d4e8") and sha(IDX).startswith("572c3309"), "rules / contract / Review388 index changed"
FROZEN = {"staging-p0": "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "staging-motion": "e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b",
          "staging-main388": "afa4bc8ad3c7cac6b9735f95df4a892954148540540ff8c1aa11ef34253e9c81"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums) == s, (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
MAP, BK, FO = J(W, "data", "map388.json"), J(W, "data", "backup388.json"), J(W, "data", "focus389.json")
MD = open(os.path.join(W, "record-main389.md"), encoding="utf-8").read()
assert MAP["originalsVerified"] == 64 and len(MAP["rows"]) == 28 and not MAP["duplicateTextsPerFrame"]
assert all(v["bandStripMax"] == 0 and v["readyStripMax"] == 0 and v["statusCardInteriorPixels"] <= 1 and v["statusCardMax"] <= 1 for v in BK["reducedEndState"].values())
assert len(FO["constructions"]) == 10 and FO["conclusion"]["otherDrillEntries"] == 0 and FO["drillBranchCmdCalls"] == 25
hit = BK["probeFirstFrames"]["720/motion-hit"]; rap = BK["probeFirstFrames"]["720/motion-rapid"]
for token in ("572c3309", "1b7a4a19", "25 处", "10 处", "9/5", "5/4", "%.3f" % rap["bandAlpha"], "%.3f" % hit["bandAlpha"], "%.3f" % hit["liftAlpha"], "1357.9", "5 · NEED-05", "F388-01"):
    assert token in MD, ("record misses a measured value", token)
assert not os.path.exists(OUT), "staging-main389 exists (frozen)"
for d in ("data", "source-main389"): os.makedirs(os.path.join(OUT, d))
shutil.copy2(os.path.join(W, "record-main389.md"), os.path.join(OUT, "record-main389.md"))
for f in ("map388.json", "backup388.json", "focus389.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(".py"): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-main389", f))
json.dump({"id": "ART-UI-12-main389", "task": "MAIN388 给Claude（更新）连续状态映射 + MAIN389 给Claude（先行）同类按钮焦点与退出路径", "recordOnly": True, "listItem": "5 · NEED-05",
           "unrealVerified": False, "gpuVerified": False, "installed": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:2]}, "copyRules": sha(RULES), "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)},
           "review388": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "client": MAP["client"], "framesVerified": 64, "copied": 0},
           "frozenUnchanged": FROZEN, "map": {"rows": len(MAP["rows"]), "duplicateTexts": 0, "wrongExits": 0, "gaps": 3},
           "focus": {"constructions": len(FO["constructions"]), "drillEntries": 2, "newAffectedEntries": 0, "sourceState": FO["sourceState"]},
           "reducedEndState": "no residue (difference only on the card border)", "probeNote": "motion-hit is ~70 ms after cue start, not the first frame",
           "notIncluded": ["pages, screenshots or renders", "N374-01 (next actual UI-11 delivery)", "new commands, keys, fields or text"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 收口记录（MAIN388／389）\n\n"
    "- `record-main389.md`：本次正文，包括：\n"
    "  - 同版原图上的连续状态映射，标出 3 个缺口；\n"
    "  - 问题清单：重复说明 0，错误出口 0；\n"
    "  - 同类按钮的键盘焦点：没有新的受影响入口；\n"
    "  - 暂停卡和结果卡的退出路径；\n"
    "  - 减少动态与暂停恢复。\n"
    "- `data/map388.json`：映射，每帧的原图路径、SHA、控件和动效计数。\n"
    "- `data/backup388.json`：减少动态终态和探针首帧的实测数据。\n"
    "- `data/focus389.json`：按钮构造清单和当前的焦点设置。\n"
    "- `source-main389/`：可复现脚本。\n"
    "- 原图按 `Review388/originals-for-claude.json` 的路径和 SHA 引用，没有复制。\n"
    "- 本包只是记录：没有页面、截图或渲染，也没有运行客户端。`staging-p0`、`staging-motion`、`staging-main388` 保持冻结。\n")
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")))

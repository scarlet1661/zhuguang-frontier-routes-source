# ART-UI-12 MAIN388 (Claude): freezes work-main388 into staging-main388 (refuses to overwrite). An incremental record only: no page,
# no layout, no render. Checks first: ArtRequests top (MAIN388), copy rules, motion contract, Review387 index, P0 and staging-motion
# unchanged file by file, the occlusion record passed, the flow record's numbers and citations appear in the written record.
# Usage: python u12r_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-main388", "source-main388", "staging-main388"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-patrol-motion-main386.json"); IDX = os.path.join(UL, "Automation", "Evidence", "Review387", "originals-for-claude.json")
heads = [l for l in open(AR, encoding="utf-8").read().splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN388"), ("ArtRequests has a newer top section - read it first", heads[0])
assert sha(RULES).startswith("9b9e7d27"), "copy rules changed"
assert sha(CON).startswith("b362d4e8"), "motion contract changed"
assert sha(IDX).startswith("68756dc2"), "Review387 index changed"
FROZEN = {"staging-p0": "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "staging-motion": "e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums) == s, (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
OCC = J(W, "occlusion387.json"); FLOW = J(W, "data", "flow388.json"); MD = open(os.path.join(W, "record-main388.md"), encoding="utf-8").read()
assert OCC["passed"] and all(not t["check"]["overlaps"] for t in OCC["tiers"].values())
assert FLOW["summary"] == {"duplicateExplanations": 0, "exitProblems": 0, "focusProblems": 1} and FLOW["findings"][0]["id"] == "F388-01"
for t, T in OCC["tiers"].items():
    assert ("%d 次" % T["check"]["comparisons"]) in MD and ("%g" % T["check"]["gapPx"]) in MD, ("record numbers", t)
    for l in T["lamps"]:
        if l["file"] in ("hud-near.png", "hud-arrived.png"): assert "[%s]" % ",".join(str(v) for v in l["keep"]) in MD, ("lamp keep missing from the record", t, l["file"], l["lamp"])
for ref in FLOW["findings"][0]["evidence"]:
    f, n = ref.split(":"); assert f in MD and n in MD, ("citation missing from the record", ref)
assert not os.path.exists(OUT), "staging-main388 exists (frozen)"
for d in ("data", "source-main388"): os.makedirs(os.path.join(OUT, d))
for f in ("record-main388.md", "occlusion387-三灯.png"): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
shutil.copy2(os.path.join(W, "occlusion387.json"), os.path.join(OUT, "data", "occlusion387.json"))
shutil.copy2(os.path.join(W, "data", "flow388.json"), os.path.join(OUT, "data", "flow388.json"))
for f in sorted(os.listdir(SRC)):
    if f.endswith(".py"): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-main388", f))
json.dump({"id": "ART-UI-12-main388", "task": "MAIN388 给Claude（先行）：同版原图三灯遮挡、连续操作核对、减少动态与键盘终态", "recordOnly": True,
           "unrealVerified": False, "gpuVerified": False, "installed": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:2]}, "copyRules": sha(RULES), "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)},
           "review387": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "client": OCC["client"], "framesVerified": 36, "copied": 0},
           "frozenUnchanged": FROZEN,
           "occlusion": {t: {"comparisons": v["check"]["comparisons"], "overlaps": len(v["check"]["overlaps"]), "hudTopPx": v["check"]["hudTopPx"],
                             "lowestZonePx": v["check"]["lowestZoneBottomPx"], "gapPx": v["check"]["gapPx"], "arrivedTopInferredY": v.get("arrivedTopInferredY")} for t, v in OCC["tiers"].items()},
           "flow": FLOW["summary"], "findings": [{"id": x["id"], "kind": x["kind"], "title": x["title"]} for x in FLOW["findings"]],
           "notIncluded": ["pages, layouts or renders (P0 and staging-motion stay frozen)", "N374-01 (next actual UI-11 delivery)", "new keys, settings, icons or narration"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 MAIN388 增量记录\n\n"
    "- `record-main388.md`：本次正文，包括三部分：\n"
    "  - 同版原图三灯遮挡：取消镜像估计，两档各比对 %d 次，重叠 0；\n"
    "  - 进入演练 → 暂停 → 重新演练 → 返回开始界面 的连续核对：发现 1 处焦点问题（F388-01），附复现步骤和最小改法；\n"
    "  - 备用：同一路径上的减少动态效果与键盘终态。\n"
    "- `occlusion387-三灯.png`：对照板，是标注图，不是玩家图。\n"
    "- `data/occlusion387.json`：三灯测量数据。\n"
    "- `data/flow388.json`：流程核对数据，记录每处引用的“文件:行”和文件 SHA。\n"
    "- `source-main388/`：可复现脚本。\n"
    "- 原图按 `Review387/originals-for-claude.json` 的路径和 SHA 引用，没有复制。\n"
    "- 本包只是记录：没有页面，没有运行客户端，未接入 Unreal、未做 GPU 验证、未安装。`staging-p0` 和 `staging-motion` 保持冻结。\n"
    % OCC["tiers"]["720"]["check"]["comparisons"])
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")))

# ART-UI-12 legacy panes (Claude): freezes work-legacy-panes into candidate-legacy-p0 (refuses to overwrite). CPU design candidate: the three
# verification flags stay false. Checks first: ArtRequests top (MAIN392 先行 -> continue MAIN391), copy rules, MAIN391 contract, Review390
# index, the five frozen UI-12 packages unchanged file by file, the source files against the contract snapshot (re-finding every cited needle
# within +-2 lines either way), every file:line in the record is a citation, checks passed, one player image per state per tier.
# Usage: python lp_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, re, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-legacy-panes", "source-legacy-p0", "candidate-legacy-p0"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-legacy-panes-main391.json"); IDX = os.path.join(UL, "Automation", "Evidence", "Review390", "originals-for-claude.json")
text = open(AR, encoding="utf-8").read(); heads = [l for l in text.splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN392") and heads[1].startswith("## MAIN391"), ("ArtRequests has a newer top section - read it first", heads[:2])
top = text[text.index(heads[0]):text.index(heads[1])]
assert "给Claude（先行）" in top and "继续MAIN391三种紧凑界面完整阶段" in top and "Run.Hauler.Velocity" in top, "MAIN392 brief changed - read it first"
assert sha(RULES).startswith("9b9e7d27") and sha(IDX).startswith("4268ea6b"), "rules / Review390 index changed"
contract = json.load(open(CON, encoding="utf-8")); assert contract["task"] == "MAIN391" and contract["authorCandidate"].endswith("candidate-legacy-p0"), "contract changed"
FROZEN = {"staging-p0": "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "staging-motion": "e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b",
          "staging-main388": "afa4bc8ad3c7cac6b9735f95df4a892954148540540ff8c1aa11ef34253e9c81", "staging-main389": "bc537be876fcceef795ab69136546b67024e82f4f3334985924d768ab9657b70",
          "staging-main389r1": "2f63e9eab280fe1f0a894c47777434996bcab849c671b112302fd1a9e5f85920"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums) == s, (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
# source identity: the contract snapshot, else the current file (recorded); every citation is re-found where the record says
snap = {k: v["sha256"] for k, v in contract["sourceSnapshot"].items()}; source = {}
CITE = J(W, "data", "citations.json"); files = sorted({c["file"] for c in CITE})
for f in files:
    p = os.path.join(ROOT, f); h = sha(p); name = f.split("/")[-1]
    source[name] = {"path": f, "sha256": h, "contractSnapshot": snap.get(name), "sameAsContract": snap.get(name) == h if name in snap else None}
for c in CITE:
    ls = open(os.path.join(ROOT, c["file"]), encoding="utf-8-sig").read().splitlines()
    assert any(c["needle"] in ls[i] for i in range(max(0, c["line"] - 3), min(len(ls), c["line"] + 2))), ("citation not re-found", c)
assert all(s["sameAsContract"] in (True, None) for s in source.values()), ("source moved since the MAIN391 snapshot - re-check the record", source)
MD = open(os.path.join(W, "record-legacy-p0.md"), encoding="utf-8").read()
cited = {}
for c in CITE: cited.setdefault(c["file"].split("/")[-1], set()).add(c["line"])
SPv = J(SRC, "lp_spec.json"); spec_text = json.dumps(SPv, ensure_ascii=False)
refs = re.findall(r"([A-Za-z0-9_]+\.(?:cpp|inl|h)):([0-9、]+)", MD + spec_text)
assert len(refs) >= 60, len(refs)
for f, nums in refs:
    for n in [q for q in nums.split("、") if q]: assert f in cited and int(n) in cited[f], ("record cites a line that was not re-found", f, n)
CK, SH, OC, BA = J(W, "data", "checks.json"), J(W, "shots", "shots.json"), J(W, "data", "occlusion.json"), J(W, "data", "bases.json")
assert CK["passed"] and not CK["failures"] and CK["checks"] > 5000, "checks failed"
assert not SH["errors"] and len(SH["shots"]) == 18 and sorted(s.split("/")[0] for s in SH["shots"]) == ["1080"] * 9 + ["720"] * 9
assert [s for s in SH["shots"] if "derived" in s] == ["720/light-result-derived.png", "1080/light-result-derived.png"]
assert BA["copied"] == 0 and BA["indexSha256"] == sha(IDX)
for b in BA["bases"]: assert sha(os.path.join(ROOT, b["path"])) == b["sha256"], ("base changed", b["path"])
for token in ("4268ea6b", "5 · NEED-05", "MAIN392 勘误", "-derived", "otherProfileRule", "testAdaptation", "PatchNarrow387", "7 个演练", "低电量重试", "推进舱抢修", "带盾对照"):
    assert token in MD, ("record misses", token)
assert not os.path.exists(OUT), "candidate-legacy-p0 exists (frozen)"
for d in ("data", "shots/720", "shots/1080", "source-legacy-p0"): os.makedirs(os.path.join(OUT, d))
for f in ("legacy.html", "record-legacy-p0.md"): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
for f in ("bases.json", "legacy-data.json", "checks.json", "occlusion.json", "slate-params.json", "citations.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
shutil.copy2(os.path.join(W, "shots", "shots.json"), os.path.join(OUT, "shots", "shots.json"))
for s in SH["shots"]: shutil.copy2(os.path.join(W, "shots", s), os.path.join(OUT, "shots", s))
for f in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, f)): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-legacy-p0", f))
json.dump({"id": "ART-UI-12-legacy-p0", "task": "MAIN390/391（MAIN392 先行）轻载、艉盾、带伤脱离统一紧凑界面候选 + 备用窄屏／减少动态／键盘与取消点击预期表",
           "kind": "CPU design candidate", "listItem": "5 · NEED-05", "installed": False, "unrealVerified": False, "gpuVerified": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:2]}, "copyRules": sha(RULES), "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)},
           "originals": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "used": sorted({b["path"] for b in BA["bases"]}), "copied": 0},
           "source": source, "frozenUnchanged": FROZEN, "checks": {"count": CK["checks"], "failures": 0, "counts": CK["counts"]},
           "playerImages": {s: sha(os.path.join(OUT, "shots", s)) for s in SH["shots"]},
           "derived": {"light-result": "源码推导，无同版实拍", "light-paused": "间距与拉开速度未记录，留空", "limp-paused": "状态行由起始航速推导"},
           "notIncluded": ["Unreal 接入、客户端运行、GPU 渲染", "长片或动效", "N374-01（下一次实际 UI-11）", "新命令、键位、字段、读数或文案以外的说明段落"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 三种旧演练紧凑界面候选（candidate-legacy-p0）\n\n"
    "CPU 设计候选，没有接 Unreal，三项验证标记为 false。\n\n"
    "- `legacy.html`：浏览器样板，可切轻载／艉盾／带伤脱离、进行中／暂停／结束、720p／1080p 和 16:9／16:10／4:3；"
    "按钮可点，Esc／C／X 可用，另有「窗口失去焦点」和「对照：现装抢修演练原图」。原图按 Review390 原路径读取，需放在原目录结构里打开。\n"
    "- `shots/720`、`shots/1080`：18 张无标注玩家设计图，每态每档一张；`light-result-derived.png` 为源码推导，非实拍。\n"
    "- `record-legacy-p0.md`：结论、三态版式、命令／字段／守卫／出处表、Slate 区域与字号、原图与推导、备用（窄屏、减少动态、键盘与取消点击）、缺口。\n"
    "- `data/slate-params.json`：Slate 区域、字号、按钮状态与结构键；`data/citations.json`：记录引用的源码行；其余 json 为底图、检查、遮挡和几何数据。\n"
    "- `source-legacy-p0/`：可复现脚本。\n"
    "- 冻结包 staging-p0、staging-motion、staging-main388、staging-main389、staging-main389r1 未改动。\n")
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")), "refs", len(refs), "source", {k: v["sameAsContract"] for k, v in source.items()})

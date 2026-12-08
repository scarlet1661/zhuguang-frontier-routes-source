# ART-UI-12 remaining variants (Claude): freezes work-legacy-variants into candidate-variants-p0 (refuses to overwrite). CPU design candidate:
# the three verification flags stay false. Checks first: ArtRequests top (MAIN394 -> MAIN393), copy rules, the MAIN393 contract and its source
# snapshot, Review393 index, the six frozen UI-12 packages unchanged file by file, every citation re-found within +-2 lines, every file:line in
# the record / spec is a citation, checks passed, the planned images only (<= 12 per tier).
# Usage: python vp_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, re, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-legacy-variants", "source-variants-p0", "candidate-variants-p0"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
LEAN = os.path.join(UL, "Docs", "开发与验收精简方案.md"); CON = os.path.join(UL, "Docs", "ArtContracts", "ART-UI-12-remaining-variants-main393.json")
IDX = os.path.join(UL, "Automation", "Evidence", "Review393", "originals-for-claude.json")
text = open(AR, encoding="utf-8").read(); heads = [l for l in text.splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN395") and heads[1].startswith("## MAIN394"), ("ArtRequests has a newer top section - read it first", heads[:2])
top = text[text.index(heads[0]):text.index(heads[1])]
assert "full/defend/incoming/damaged/patrol/reserve/escort" in top and "candidate-variants-p0" in top and "每族每档三张代表图" in top, "MAIN395 brief changed - read it first"
lean = text[text.index(heads[1]):text.index([l for l in text.splitlines() if l.startswith("## MAIN393")][0])]
assert "每档最多12图" in lean and "不改冻结 candidate-legacy-p0" in lean, "MAIN394 brief changed - read it first"
assert sha(RULES).startswith("9b9e7d27") and sha(IDX).startswith("4d86cf91"), "rules / Review393 index changed"
contract = json.load(open(CON, encoding="utf-8")); assert contract["task"] == "MAIN393" and contract["candidate"].endswith("candidate-variants-p0"), "contract changed"
FROZEN = {"staging-p0": "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "staging-motion": "e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b",
          "staging-main388": "afa4bc8ad3c7cac6b9735f95df4a892954148540540ff8c1aa11ef34253e9c81", "staging-main389": "bc537be876fcceef795ab69136546b67024e82f4f3334985924d768ab9657b70",
          "staging-main389r1": "2f63e9eab280fe1f0a894c47777434996bcab849c671b112302fd1a9e5f85920", "candidate-legacy-p0": "0b44669d8e87df5b0c2d91fe591a7cfac36737fb68a3b66aab5204ee6bc49195"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums) == s, (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
snap = {os.path.normcase(os.path.normpath(s["path"])): s["sha256"] for s in contract["sourceSnapshot"]}
for p, h in snap.items(): assert sha(p) == h, ("source moved since the MAIN393 snapshot - re-check the record", p)
CITE = J(W, "data", "citations.json"); source = {}
for c in CITE:
    p = os.path.join(ROOT, c["file"]); ls = open(p, encoding="utf-8-sig").read().splitlines()
    assert any(c["needle"] in ls[i] for i in range(max(0, c["line"] - 3), min(len(ls), c["line"] + 2))), ("citation not re-found", c)
    source[c["file"].split("/")[-1]] = {"path": c["file"], "sha256": sha(p), "inContractSnapshot": os.path.normcase(os.path.normpath(p)) in snap}
MD = open(os.path.join(W, "record-variants-p0.md"), encoding="utf-8").read(); SPv = J(SRC, "vp_spec.json")
cited = {}
for c in CITE: cited.setdefault(c["file"].split("/")[-1], set()).add(c["line"])
refs = re.findall(r"([A-Za-z0-9_]+\.(?:cpp|inl|h)):([0-9、]+)", MD + json.dumps(SPv, ensure_ascii=False))
assert len(refs) >= 40, len(refs)
for f, nums in refs:
    for n in [q for q in nums.split("、") if q]: assert f in cited and int(n) in cited[f], ("record cites a line that was not re-found", f, n)
CK, SH, DA = J(W, "data", "checks.json"), J(W, "shots", "shots.json"), J(W, "data", "variants-data.json")
assert CK["passed"] and not CK["failures"] and CK["checks"] > 5000, "checks failed"
want = sorted("%d/%s.png" % (t, s) for t in (720, 1080) for s in SPv["images"])
assert not SH["errors"] and sorted(SH["shots"]) == want and len(SPv["images"]) <= 12, (SH["shots"], want)
perFamily = {}
for s in SPv["images"]: f = SPv["drills"][SPv["state"][s]["drill"]]["family"]; perFamily[f] = perFamily.get(f, 0) + 1
assert len(SPv["families"]) <= 4 and all(n <= 3 for n in perFamily.values()), ("MAIN395: at most 3 images per family per tier", perFamily)
for r, tiers in DA["installed"].items():
    for t, v in tiers.items(): assert sha(os.path.join(ROOT, v["path"])) == v["sha256"], ("installed original changed", v["path"])
for token in ("4d86cf91", "5 · NEED-05", "candidate-legacy-p0", "中性底板", "距接应区", "切换开火许可", "侧推规避", "满电重试", "无盾重试", "ZoneDistanceM", "StrafeRemaining", "N374-01"):
    assert token in MD, ("record misses", token)
assert not os.path.exists(OUT), "candidate-variants-p0 exists (frozen)"
for d in ("data", "shots/720", "shots/1080", "source-variants-p0"): os.makedirs(os.path.join(OUT, d))
for f in ("variants.html", "record-variants-p0.md"): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
for f in ("variants-data.json", "checks.json", "slate-params.json", "citations.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
shutil.copy2(os.path.join(W, "shots", "shots.json"), os.path.join(OUT, "shots", "shots.json"))
for s in SH["shots"]: shutil.copy2(os.path.join(W, "shots", s), os.path.join(OUT, "shots", s))
for f in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, f)): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-variants-p0", f))
json.dump({"id": "ART-UI-12-variants-p0", "task": "MAIN393（MAIN394 精简、MAIN395 交付检查）其余七种演练紧凑界面差异候选 + 同包备用核对", "kind": "CPU design candidate", "listItem": "5 · NEED-05",
           "imagesPerFamilyPerTier": perFamily,
           "installed": False, "unrealVerified": False, "gpuVerified": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:2]}, "copyRules": sha(RULES), "leanPlan": sha(LEAN), "contract": {"path": os.path.relpath(CON, ROOT).replace("\\", "/"), "sha256": sha(CON)},
           "installedReferences": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "copied": 0}, "source": source, "frozenUnchanged": FROZEN,
           "families": {k: v["drills"] for k, v in SPv["families"].items()}, "playerImages": {s: sha(os.path.join(OUT, "shots", s)) for s in SH["shots"]},
           "imageBase": "neutral CPU plate (no same-version capture of the seven variants)", "checks": {"count": CK["checks"], "failures": 0, "counts": CK["counts"]},
           "notIncluded": ["Unreal 接入、客户端运行、GPU 渲染", "已接受的 light／shield／limp／patch 页面重做", "长片、动效", "N374-01（下一次实际 UI-11）"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 其余七种演练紧凑界面候选（candidate-variants-p0）\n\n"
    "CPU 设计候选，只做与已装 light／shield／limp／patch 不同的绑定，三项验证标记为 false。\n\n"
    "- `variants.html`：浏览器样板，可切七种演练与各自状态、720p／1080p、16:9／16:10／4:3；按钮可点，Esc／C／X 可用；「对照」开关显示同族已装原图（Review393 原路径）。\n"
    "- `shots/720`、`shots/1080`：%d 张代表图，画在 CPU 中性底板上，不是游戏画面。\n"
    "- `record-variants-p0.md`：结论、版式族与代表状态、字段／命令／守卫差异、适配器缺口、Slate 参数变化、备用核对、其余状态依据。\n"
    "- `data/slate-params.json`：布局变化；`data/citations.json`：记录引用的源码行；`data/checks.json`：数据与输入断言结果。\n"
    "- `source-variants-p0/`：可复现脚本。\n"
    "- 冻结包（staging-p0、staging-motion、staging-main388、staging-main389、staging-main389r1、candidate-legacy-p0）未改动。\n" % len(SH["shots"]))
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")), "refs", len(refs))

# ART-UI-12 MAIN389 给Claude（更新）(Claude): freezes work-main389r1 into staging-main389r1 (refuses to overwrite). A record only: no page,
# screenshot or render. Checks first: ArtRequests top (MAIN389 更新 with the UI-12 close-out stage), copy rules, Review389 / Review385 indices,
# the four frozen packages unchanged file by file, the data results, every file:line in the record is a re-found citation, and the record
# carries the measured values.
# Usage: python u12r_package389r1.py <游戏 root> <ART-UI-12 dir>
import sys, os, re, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-main389r1", "source-main389r1", "staging-main389r1"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
I389 = os.path.join(UL, "Automation", "Evidence", "Review389", "originals-for-claude.json"); I385 = os.path.join(UL, "Automation", "Evidence", "Review385", "originals-for-claude.json")
text = open(AR, encoding="utf-8").read(); heads = [l for l in text.splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN389") and heads[1].startswith("## MAIN388"), ("ArtRequests has a newer top section - read it first", heads[:2])
top = text[text.index(heads[0]):text.index(heads[1])]
assert "主要阶段（UI-12收口）" in top and "Review389/originals-for-claude.json" in top, "MAIN389 brief changed - read it first"
assert sha(RULES).startswith("9b9e7d27") and sha(I389).startswith("a1fd10ff") and sha(I385).startswith("8808bae5"), "rules / indices changed"
FROZEN = {"staging-p0": "26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462", "staging-motion": "e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b",
          "staging-main388": "afa4bc8ad3c7cac6b9735f95df4a892954148540540ff8c1aa11ef34253e9c81", "staging-main389": "bc537be876fcceef795ab69136546b67024e82f4f3334985924d768ab9657b70"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums) == s, (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
IN, BK = J(W, "data", "input389.json"), J(W, "data", "backup389.json")
MD = open(os.path.join(W, "record-main389r1.md"), encoding="utf-8").read()
HARM = [["light", "艉盾演练"], ["light", "带伤脱离"], ["light", "暂停／继续"], ["light", "返回开始界面"], ["limp", "其他演练"], ["limp", "暂停／继续"], ["limp", "返回开始界面"],
        ["shield", "其他演练"], ["shield", "暂停／继续"], ["shield", "返回开始界面"], ["title", "减少动态效果"]]
assert IN["harmful720"] == HARM and not IN["clientRun"] and IN["client"].startswith("d3c86528"), IN["harmful720"]
assert all(all(s["candidate389"] for s in IN["source"].values()) for _ in [0]) and IN["oldPaneUnchangedSincePreMAIN387"]
for t in ("720", "1080"): assert [x["item"] for x in BK["titleOutline"][t] if x["outlined"]] == ["继续航程"]
assert all(v["bandStripMax"] == 0 and v["readyStripMax"] == 0 and v["statusCardMax"] <= 1 and v["statusCardInteriorPixels"] <= 1 for v in BK["reducedEndState"].values())
cited = {}
for c in IN["citations"].values(): cited.setdefault(c["file"].split("/")[-1], set()).add(c["line"])
refs = re.findall(r"([A-Za-z0-9_]+\.(?:cpp|inl|h)):([0-9、–]+)", MD)
assert len(refs) >= 40, len(refs)
for f, nums in refs:
    for n in [q for q in re.split(r"[、–]", nums) if q]:   # "63、String.cpp:43" leaves a trailing separator on the first match
        assert f in cited and int(n) in cited[f], ("record cites a line that was not re-found", f, n)
g7 = IN["geometry"]["pane720"]
for token in ("a1fd10ff", "d3c86528", "5 · NEED-05", "F389-01", "F389-02", "F389-03", "待工程", "%d SU" % g7["pitch"], "1357.9", "Review385", "staging-main389"):
    assert token in MD, ("record misses", token)
assert not os.path.exists(OUT), "staging-main389r1 exists (frozen)"
for d in ("data", "source-main389r1"): os.makedirs(os.path.join(OUT, d))
shutil.copy2(os.path.join(W, "record-main389r1.md"), os.path.join(OUT, "record-main389r1.md"))
for f in ("input389.json", "backup389.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(".py"): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-main389r1", f))
json.dump({"id": "ART-UI-12-main389r1", "task": "MAIN389 给Claude（更新）四种演练与开始界面输入/退出一致性 + 备用开始界面键盘选择、暂停/结果/减少动态终态",
           "recordOnly": True, "listItem": "5 · NEED-05", "unrealVerified": False, "gpuVerified": False, "installed": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:2]}, "copyRules": sha(RULES), "client": IN["client"],
           "originals": {"index": os.path.relpath(I389, ROOT).replace("\\", "/"), "sha256": sha(I389), "copied": 0},
           "oldPaneReference": {"index": os.path.relpath(I385, ROOT).replace("\\", "/"), "sha256": sha(I385), "role": "older MAIN385 original, row pitch only"},
           "frozenUnchanged": FROZEN, "findings": {"F389-01": "medium, title cancelled click: focus and outline split", "F389-02": "medium, no double-click guard on old drill panes and title items (11 outcomes)",
           "F389-03": "low, old panes: pause hides result; action buttons stay clickable but inert"}, "pendingEngineering": ["limp / shield / light have no same-version capture", "F389-01..03 are code-derived"],
           "notIncluded": ["pages, screenshots or renders", "N374-01 (next actual UI-11 delivery)", "new commands, keys, fields or text"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 输入与退出一致性（MAIN389 更新）\n\n"
    "- `record-main389r1.md`：本次正文，包括：\n"
    "  - 增量表：四种演练与开始界面的取消点击、完整点击、双击、Esc／失焦、重开、其他演练、返回开始界面；\n"
    "  - 三项问题 F389-01～03，各附复现和最小修法；\n"
    "  - 备用检查：开始界面键盘选择，暂停、结果与减少动态的终态。\n"
    "- `data/input389.json`：源码身份、代码行号、按钮顺序、位置测量和双击落点。\n"
    "- `data/backup389.json`：开始界面描边、暂停与结果出口、减少动态终态的实测数据。\n"
    "- `source-main389r1/`：可复现脚本。\n"
    "- 原图按 `Review389/originals-for-claude.json` 的路径和 SHA 引用，没有复制。旧窗格的行距取自 Review385 旧版原图，只作参考。\n"
    "- 本包只是记录：没有页面、截图或渲染，也没有运行客户端。`staging-p0`、`staging-motion`、`staging-main388`、`staging-main389` 保持冻结。\n")
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")), "refs", len(refs))

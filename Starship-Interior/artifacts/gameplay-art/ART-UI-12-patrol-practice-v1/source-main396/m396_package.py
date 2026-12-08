# ART-UI-12 MAIN396 close-out (Claude): writes record-main396.md from work-main396/data (m396_map.py) and freezes it with the data and
# scripts into record-main396 (refuses to overwrite). A record only: no page, screenshot or render. Checks first: ArtRequests top (MAIN396),
# copy rules, Review396 index, the seven frozen UI-12 packages unchanged file by file, zero differences, every citation re-found.
# Usage: python m396_package.py <游戏 root> <ART-UI-12 dir>
import sys, os, json, shutil, hashlib
ROOT, K = sys.argv[1:3]; W, SRC, OUT = (os.path.join(K, d) for d in ("work-main396", "source-main396", "record-main396"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(UL, "Docs", "ArtRequests.md"); RULES = os.path.join(UL, "Docs", "文案评审", "玩家界面文案必读.md")
LEAN = os.path.join(UL, "Docs", "开发与验收精简方案.md"); IDX = os.path.join(UL, "Automation", "Evidence", "Review396", "originals-for-claude.json")
text = open(AR, encoding="utf-8").read(); heads = [l for l in text.splitlines() if l.startswith("## ")]
assert heads[0].startswith("## MAIN397") and heads[1].startswith("## MAIN396") and heads[2].startswith("## MAIN395"), ("ArtRequests has a newer top section - read it first", heads[:3])
s397 = text[text.index(heads[0]):text.index(heads[1])]; top = text[text.index(heads[1]):text.index(heads[2])]
assert "record-main396" in s397 and "继续原收口阶段与暂停页键位只读备用" in s397, "MAIN397 note changed - read it first"
assert "给Claude（收口与备用）" in top and "record-main396" in top and "Space/Ctrl" in top, "MAIN396 brief changed - read it first"
assert sha(RULES).startswith("9b9e7d27") and sha(IDX).startswith("e753cac7"), "rules / Review396 index changed"
FROZEN = {"staging-p0": "26c531fa", "staging-motion": "e076defc", "staging-main388": "afa4bc8a", "staging-main389": "bc537be8", "staging-main389r1": "2f63e9ea",
          "candidate-legacy-p0": "0b44669d", "candidate-variants-p0": "d18bdd74"}
for d, s in FROZEN.items():
    sums = os.path.join(K, d, "SHA256SUMS.txt"); assert sha(sums).startswith(s), (d, "SHA256SUMS changed")
    for l in open(sums, encoding="utf-8").read().splitlines(): assert sha(os.path.join(K, d, l[66:])) == l[:64], (d, "file changed", l)
M, KY = J(W, "data", "map396.json"), J(W, "data", "keys396.json")
assert M["index"]["sha256"] == sha(IDX) and M["copied"] == 0 and len(M["rows"]) == 18 and not M["differences"] and all(not r["differences"] for r in M["rows"])
assert all(c["found"] for c in KY["citations"]) and not KY["necessaryFixes"]
for r in M["rows"]: assert sha(os.path.join(UL, r["path"])) == r["sha256"], r["path"]
FAM = {"patrol": "A 轻载式", "full": "A 轻载式", "damaged": "A 轻载式", "reserve": "B 艉盾式", "escort": "C 双推进式", "defend": "D 列表式＋动作", "incoming": "D 列表式＋动作"}
lines = []; w = lines.append
w("# ART-UI-12 七种演练界面映射收口与暂停页键位核对（MAIN396）\n")
w("只读记录：没有页面、截图或渲染，也没有运行客户端。清单 5 · NEED-05。原图唯一入口 `Review396/originals-for-claude.json`（%s，普通 Shipping %s），按路径和 SHA 引用，复制 0 张。七个 UI-12 冻结包（含 candidate-legacy-p0、candidate-variants-p0）未动。\n" % (M["index"]["sha256"][:8], M["index"]["exe"][:8]))
w("## 一、结论\n")
tight = {t: min((r["tightestText"]["slack"] for r in M["rows"] if r["tier"] == t)) for t in ("720", "1080")}
w("- **主项**：18 张原图（9 个状态 × 两档）与 candidate-variants-p0 的映射逐项一致：状态行、读数、结果卡、其它演练区、出口、当前动作及其可用／琥珀／置灰。没有缺读数、错入口或裁切；定宽文字最小余量 720p %.1f px、1080p %.1f px。本项记为一次完成。" % (tight["720"], tight["1080"]))
w("- **备用**：暂停页键位说明与真实绑定一致，无必要修正。演练里没有独立升降：空格／左 Ctrl 与 ↑↓ 相加作俯仰（正常航行中同两键是升降）。来弹规避的侧推只有按钮，没有键位。")
w("- 这 18 张之外的状态，本轮没有实拍，结论未验证。\n")
w("## 二、映射表\n")
w("| 状态 | 族 | 原图 720／1080 | 状态行 | 读数 | 卡片 | 动作 | 结论 |\n|---|---|---|---|---|---|---|---|")
by = {}
for r in M["rows"]: by.setdefault(r["state"], {})[r["tier"]] = r
for st, t in by.items():
    a, b = t["720"], t["1080"]; acts = [c for c in b["controls"] if c[0] in ("practice:permit", "practice:evade", "practice:turnside", "practice:turnaft", "practice:balance", "practice:fullthrust")]
    act = "、".join("%s（%s）" % (c[0].split(":")[1], "可用" if c[1] else "置灰") for c in acts) or "—"
    w("| %s | %s | %s／%s | %s | %s | %s | %s | 一致 |" % (st, FAM[b["profile"]], a["sha256"][:8], b["sha256"][:8], b["stage"] or "（空）", "／".join(b["readouts"]), "／".join(b["card"]) or "—", act))
w("\n「incoming-aimed」侧推规避为琥珀、「incoming-strafe」为置灰，均由原图动作列像素确认；其它字段取自同一客户端的 phase-115 记录。\n")
w("## 三、暂停页键位（现装短文案—真实绑定—必要修正）\n")
w("现装文案「%s」，在 1080p 520 SU 框内宽 %.0f px。\n" % (KY["installedHint"], KY["fit"]["1080"]["installed"]))
w("| 现装短文案 | 真实绑定 | 必要修正 | 出处 |\n|---|---|---|---|")
for k in KY["keys"]: w("| %s | %s | %s | %s |" % (k["hint"], k["binding"], "无" + ("：" + k["note"] if k.get("note") else ""), "、".join(k["source"])))
w("\n若仍要写明空格／Ctrl，最短单行「%s」在 1080p 需 %.0f px、720p 需 %.0f px，超出框宽（520／346 px），只能另起一行；不建议为同一功能的第二组键改版。\n" % (KY["shortestOneLineWithSpaceCtrl"], KY["fit"]["1080"]["shortestWithSpaceCtrl"], KY["fit"]["720"]["shortestWithSpaceCtrl"]))
w("## 四、源码出处\n")
w("| 文件:行 | SHA |\n|---|---|")
for c in KY["citations"]: w("| %s:%d | %s |" % (c["file"].split("/")[-1], c["line"], c["sha256"][:8]))
w("\nN374-01 仍随下一次实际 UI-11 交付。\n")
MD = "\n".join(lines) + "\n"
for token in ("e753cac7", "5 · NEED-05", "一次完成", "无必要修正", "未验证", "N374-01"): assert token in MD, token
assert not os.path.exists(OUT), "record-main396 exists (frozen)"
for d in ("data", "source-main396"): os.makedirs(os.path.join(OUT, d))
open(os.path.join(OUT, "record-main396.md"), "w", encoding="utf-8", newline="\n").write(MD)
for f in ("map396.json", "keys396.json"): shutil.copy2(os.path.join(W, "data", f), os.path.join(OUT, "data", f))
for f in sorted(os.listdir(SRC)):
    if f.endswith(".py"): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, "source-main396", f))
json.dump({"id": "ART-UI-12-main396", "task": "MAIN396 七种演练界面映射收口 + 备用暂停页键位核对", "recordOnly": True, "listItem": "5 · NEED-05",
           "installed": False, "unrealVerified": False, "gpuVerified": False, "clientRun": False,
           "artRequests": {"sha256": sha(AR), "top": heads[:3]}, "copyRules": sha(RULES), "leanPlan": sha(LEAN),
           "originals": {"index": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX), "copied": 0, "captures": 18},
           "frozenUnchanged": FROZEN, "differences": [], "necessaryKeyFixes": [], "notIncluded": ["pages, screenshots or renders", "N374-01 (next actual UI-11)"]},
          open(os.path.join(OUT, "inputs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n").write(
    "# ART-UI-12 MAIN396 收口记录\n\n- `record-main396.md`：结论、18 张原图映射表、暂停页键位表、源码出处。\n"
    "- `data/map396.json`：逐图比对结果；`data/keys396.json`：键位与绑定。\n- `source-main396/`：可复现脚本。\n"
    "- 只是记录：没有页面、截图或渲染；原图按 Review396 路径和 SHA 引用。冻结包未改动。\n")
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace("\\", "/") for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(OUT, f)), f) for f in files))
for l in open(os.path.join(OUT, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines(): assert sha(os.path.join(OUT, l[66:])) == l[:64], l
print("PACKAGED", len(files) + 1, "files incl. SHA256SUMS; SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS.txt")))

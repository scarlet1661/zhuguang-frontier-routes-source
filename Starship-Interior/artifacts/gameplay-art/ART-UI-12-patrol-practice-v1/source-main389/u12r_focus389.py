# ART-UI-12 MAIN389 (Claude): sweep of drill buttons of the same class as F388-01 (a focusable Slate button that can hold keyboard focus after
# a cancelled click while a drill is running). Read only, on the current MAIN389 working tree (Codex is editing it; not built or verified).
#  1. Every SButton / text-input construction in WayfarerRuntime is listed; the script fails if one appears that is not classified below.
#  2. The drill branches of BuildTree must build controls only through PatchButton387 (patch drill) or Cmd (other drills' panes).
#  3. Current focus settings of those two paths, with file SHA, compared with the MAIN388 build hashes (Review388/cpu.json).
# Usage: python u12r_focus389.py <游戏 root> <work dir>
import sys, os, re, json, hashlib, glob
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SRC = os.path.join(ROOT, "Starship-Unreal-Lab", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime")
PRJ = os.path.join(SRC, "Private"); EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review388")
def load(p):
    b = open(p, "rb").read(); return json.loads(b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"))
read = lambda f: open(os.path.join(PRJ, f), encoding="utf-8-sig").read().splitlines()
# 1. constructions -------------------------------------------------------------------------------------------------------------------
PAT = re.compile(r"SNew\((SButton|SCheckBox|SEditableTextBox|SMultiLineEditableTextBox|SComboBox|SSlider|SSpinBox)")
CLASS = [  # (file, marker on the same line, role, can be on screen while a drill runs)
    ("WayfarerClientHUD.cpp", "auto Widget=SNew(SButton).IsFocusable(Focusable)", "Button()：面板按钮；演练窗格经 Cmd 调用", "yes, via Cmd"),
    ("WayfarerClientHUD.cpp", "auto Widget=SNew(SButton).ButtonStyle(Tab==Id", "TabButton()：工作台／面板分页", "no"),
    ("WayfarerClientHUD.cpp", "auto Toggle=SNew(SButton)", "Disclosure 折叠开关：面板详情", "no"),
    ("WayfarerClientHUD.cpp", "SNew(SMultiLineEditableTextBox)", "报告问题输入框", "no"),
    ("WayfarerClientHUD.cpp", "auto Exit=SNew(SButton)", "启动失败页的退出按钮", "no"),
    ("WayfarerTitle316.inl", "const auto Widget=SNew(SButton)", "开始界面菜单（键盘导航所需，保持可聚焦）", "no"),
    ("WayfarerWorkbench298.inl", "auto W=SNew(SButton).IsEnabled(Enabled).IsFocusable(Focusable)", "BenchButton()：工作台；抢修演练经 PatchButton387 调用", "yes, via PatchButton387"),
]
found = []
for p in sorted(glob.glob(os.path.join(SRC, "**", "*.*"), recursive=True)):
    if not p.endswith((".cpp", ".inl", ".h")): continue
    for n, l in enumerate(open(p, encoding="utf-8-sig", errors="replace").read().splitlines(), 1):
        for m in PAT.finditer(l): found.append((os.path.basename(p), n, m.group(1), l))
rows, unclassified = [], []
for f, n, kind, line in found:
    hit = [c for c in CLASS if c[0] == f and c[1] in line]
    if not hit and f == "WayfarerWorkbench298.inl": hit = [(f, "", "工作台列表行／选择控件", "no")]       # rows inside workbench pages
    if not hit: unclassified.append("%s:%d %s" % (f, n, line.strip()[:120])); continue
    rows.append({"at": "%s:%d" % (f, n), "widget": kind, "role": hit[0][2], "duringDrill": hit[0][3]})
assert not unclassified, ("new button/input construction - classify it first", unclassified)
# 2. drill branches build only through PatchButton387 / Cmd ------------------------------------------------------------------------------
hud = read("WayfarerClientHUD.cpp")
start = next(i for i, l in enumerate(hud) if "if(Runtime->PursuitPractice.IsSet()&&Runtime->PursuitPractice->Patch.IsSet()){BuildPatch387();return;}" in l)
end = next(i for i in range(start + 1, len(hud)) if "[Pane298(Body)];" in hud[i] and "return;" in hud[i + 1])
block = "\n".join(hud[start:end + 2])
assert not re.search(r"\b(Button|TabButton|BenchButton)\(|SNew\(SButton", block.replace("PatchButton387", "")), "drill branch builds a control outside Cmd"
cmds = len(re.findall(r"\bCmd\(Body,", block))
p387 = read("WayfarerPracticeHUD387.inl")
bench_calls = [i + 1 for i, l in enumerate(p387) if "BenchButton(" in l]
assert len(bench_calls) == 1 and "PatchButton387" in "\n".join(p387[bench_calls[0] - 3:bench_calls[0]]), ("BenchButton outside PatchButton387", bench_calls)
# 3. current focus settings -------------------------------------------------------------------------------------------------------------
def at(f, text):
    L = read(f); n = next(i + 1 for i, l in enumerate(L) if text in l); return {"at": "%s:%d" % (f, n), "code": L[n - 1].strip()[:200]}
now = {
    "benchButtonParam": at("WayfarerWorkbench298.inl", "int FontSize=19,bool Focusable=true){"),
    "benchButtonApplies": at("WayfarerWorkbench298.inl", ".IsFocusable(Focusable)"),
    "patchButtonPassesFalse": at("WayfarerPracticeHUD387.inl", "EBenchControl::Action,17,false);"),
    "buttonParam": at("WayfarerClientHUD.cpp", "bool IsPrimary=false,bool Focusable=true){"),
    "cmdInPractice": at("WayfarerClientHUD.cpp", "Enabled,IconKey,Selected,Primary,!Practice)];"),
}
cpu = load(os.path.join(EV, "cpu.json")); hashes = {}
for f in ("WayfarerWorkbench298.inl", "WayfarerPracticeHUD387.inl", "WayfarerClientHUD.cpp", "WayfarerTitle316.inl", "WayfarerFocus389Audit.inl"):
    p = os.path.join(PRJ, f); b = cpu["sourceHashes"].get("WayfarerRuntime/Private/" + f)
    hashes[f] = {"now": sha(p), "main388Build": b, "changedSinceMain388Build": b != sha(p)}
out = {"task": "MAIN389 给Claude（先行）: same-class drill button focus sweep", "sourceState": "MAIN389 working tree (Codex editing; not built, not verified)",
       "constructions": rows, "drillBranchCmdCalls": cmds, "patchBenchButtonCalls": ["WayfarerPracticeHUD387.inl:%d" % n for n in bench_calls],
       "focusSettingsNow": now, "files": hashes,
       "conclusion": {"affectedEntries": ["抢修演练紧凑 HUD：PatchButton387（全部演练按钮，含暂停卡、结果卡）", "其它演练旧窗格：Cmd（演练选择、配平、抢修、重新演练、其他演练、暂停、返回开始界面）"],
                      "coveredByMain389Change": True, "otherDrillEntries": 0}}
json.dump(out, open(os.path.join(W, "data", "focus389.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("U12R_FOCUS389 constructions", len(rows), "unclassified 0; drill Cmd calls", cmds, "; PatchButton387 BenchButton at", bench_calls)
for r in rows: print("  ", r["at"], r["widget"], "| drill:", r["duringDrill"])
for k, v in now.items(): print("  NOW", k, v["at"])
for k, v in hashes.items(): print("  FILE", k, "changed since MAIN388 build:", v["changedSinceMain388Build"])

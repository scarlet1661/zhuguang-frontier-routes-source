# ART-GP-TRADE-01 r2 (Claude, MAIN-192 text revision): package staging-r2 - boards, same-size previews, layout data, the r2 editable spec and
# scripts, README with the change list - with a concept-only manifest. r1 (staging/) is re-verified and never written; the HUD brushes / icons
# (freight-art-v132), goods icons (ART-GP-002) and fonts are referenced read-only by path + SHA-256 against their own SHA256SUMS.
# Usage: python package_trade01_r2.py <gameplay-art dir> <artifacts dir> <Unreal project dir> <并行开发.md>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, ART, UE, LOG = sys.argv[1:5]; B = os.path.join(GA, "ART-GP-TRADE-01-qinghe-procurement"); ST = os.path.join(B, "staging-r2"); R1 = os.path.join(B, "staging"); W = os.path.join(B, "work-r2"); O = os.path.join(W, "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging-r2 sealed - make r3 instead"
def sums(pkg): return {f.strip().replace("\\", "/"): h for h, f in (ln.split(None, 1) for ln in open(os.path.join(pkg, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip())}
S1 = sums(R1); bad = [f for f, h in S1.items() if sha(os.path.join(R1, *f.split("/"))) != h]; assert not bad, bad
r1 = {"path": "ART-GP-TRADE-01-qinghe-procurement/staging", "sha256sumsSha256": sha(os.path.join(R1, "SHA256SUMS.txt")), "files": len(S1), "reverifiedAllMatch": True}
assert r1["sha256sumsSha256"] == "476ed5376294880dc9ef63e7773ad4ddb94bba50ca6e2933e2fd2dc8f1f0e4d2", r1
V132 = os.path.join(ART, "freight-art-v132", "staging"); B0 = os.path.join(ART, "gameplay-art-b0", "staging", "ART-GP-002"); refs = {}
for pkg, files in ((V132, ["hud/assets/brushes/%s.png" % n for n in ("panel", "button_secondary", "button_primary", "button_disabled", "tab_selected", "toast", "accent_bar")] +
                         ["hud/assets/icons/48/%s.png" % n for n in ("route", "contract", "trade", "upgrade", "ledger", "warning", "error", "info")] +
                         ["fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf" % w for w in ("Regular", "Medium", "Bold")] + ["fonts/HarmonyOS_Sans_SC/LICENSE_Fonts"]),
                   (B0, ["icons/64/good_%s.png" % k for k in ("water", "food", "medicine", "ore", "parts")])):
    S = sums(pkg); pname = os.path.relpath(pkg, ART).replace("\\", "/")
    for f in files:
        h = sha(os.path.join(pkg, *f.split("/"))); assert S.get(f) == h, (pname, f); refs["%s/%s" % (pname, f)] = h
    refs["%s/SHA256SUMS.txt" % pname] = sha(os.path.join(pkg, "SHA256SUMS.txt"))
EV = os.path.join(UE, "Automation", "Evidence"); evid = {"Automation/Evidence/" + p: sha(os.path.join(EV, *p.split("/"))) for p in
        ("Release-20261027/trade-art-review.json", "FarmTrade-20261027/review.json", "FarmTrade-20261027/20261027-124816-cd7448e5/farm-trade-verification.json")}
for sub in ("boards", "previews", "data", "source"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for sub in ("boards", "previews", "data"):
    for f in glob.glob(os.path.join(O, sub, "*")): shutil.copy2(f, os.path.join(ST, sub, os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source-r2", "*")):
    if os.path.basename(f) != "package_trade01.py": shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
L = json.load(open(os.path.join(ST, "data", "trade-layout.json"), encoding="utf-8")); assert L["states"]["A"]["proposed"]["visibleWithoutScroll"]["confirm_y"]
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-TRADE-01-qinghe-procurement r2", "revisionOf": r1, "task": "MAIN-192: TRADE-01 text / semantics revision (trade-art-review.json needs_text_revision)",
       "status": "awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False, "gpuVerified": False, "actualSlateClicksVerified": False, "runtimeKeys": None,
       "main183Changed": False, "newButtonsPanelsStepsOrRules": False, "iconsRedrawn": False, "dynamicTextBakedIntoImages": False, "profitPromised": False, "generated": now,
       "changes": ["MarketRow keeps the first-unit reference only; the quote forecast is the whole selected batch (Quote profit, unit by unit), labelled a forecast; none on a surface destination",
                   "persistent text cut to stock / held / payable / balance + free space / one risk line; tutorials moved to the existing region disclosure",
                   "failure line kept at the quote position is marked as a UI state Codex must implement; text '保存失败，交易未成交 / 余额与货物未变'",
                   "positions labelled as PIL CPU estimates, not Unreal coordinates; the status-card loaded x 4 item closed (fixed by Codex in MAIN-192)"],
       "needsCodexImplementation": ["standing '库存不足 8 U 食品委托' warning (stock vs contract units, 8 from the contract definition)", "failure line retained at the quote position until the next preview"],
       "metricsSlateCpuEstimate": {k: {v: L["states"][k][v]["metrics"] for v in ("current", "proposed")} for k in L["states"]},
       "dependencies": {"r1 re-verified (not written)": r1, "referenced read-only, not shipped": refs, "evidence (read)": evid,
                        "task": {"Starship-Unreal-Lab/Docs/ArtRequests.md (MAIN-192, rolling)": sha(os.path.join(UE, "Docs", "ArtRequests.md")), "Starship-Interior/docs/并行开发.md (rolling)": sha(LOG)}},
       "files": None, "notVerified": ["engine / GPU look, real Slate wrapping and line height, clicks", "final wording (Codex's)", "status card and key bar not drawn"],
       "tools": {"python": platform.python_version(), "PIL": "CPU only, no window, no GPU"}}
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json", "manifest.json") and "__pycache__" not in f)
man["files"] = sorted([rel(f) for f in files] + ["manifest.json", "FILELIST.json", "SHA256SUMS.txt"])
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); files = sorted(files + [os.path.join(ST, "manifest.json")])
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_TRADE01_R2_OK", len(allf))

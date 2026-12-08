# ART-GP-TRADE-01 (Claude, MAIN-191): package the 贸易-tab layout sample - boards, same-size previews, layout data, the editable spec and
# scripts, first-draw failures, README - with a concept-only manifest. The HUD brushes / icons (freight-art-v132), goods icons (ART-GP-002)
# and fonts are referenced read-only by path + SHA-256 and checked against their own packages' SHA256SUMS; nothing of theirs is shipped.
# Usage: python package_trade01.py <gameplay-art dir> <artifacts dir> <Unreal project dir> <并行开发.md>
import sys, os, json, glob, shutil, hashlib, datetime, platform
GA, ART, UE, LOG = sys.argv[1:5]; B = os.path.join(GA, "ART-GP-TRADE-01-qinghe-procurement"); ST = os.path.join(B, "staging"); W = os.path.join(B, "work"); O = os.path.join(W, "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
def sums(pkg): return {f.strip().replace("\\", "/"): h for h, f in (ln.split(None, 1) for ln in open(os.path.join(pkg, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip())}
V132 = os.path.join(ART, "freight-art-v132", "staging"); B0 = os.path.join(ART, "gameplay-art-b0", "staging", "ART-GP-002"); refs = {}
for pkg, files in ((V132, ["hud/assets/brushes/%s.png" % n for n in ("panel", "button_secondary", "button_primary", "button_disabled", "tab_selected", "toast", "accent_bar")] +
                         ["hud/assets/icons/48/%s.png" % n for n in ("route", "contract", "trade", "upgrade", "ledger", "warning", "error", "info")] +
                         ["fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf" % w for w in ("Regular", "Medium", "Bold")] + ["fonts/HarmonyOS_Sans_SC/LICENSE_Fonts"]),
                   (B0, ["icons/64/good_%s.png" % k for k in ("water", "food", "medicine", "ore", "parts")])):
    S = sums(pkg); pname = os.path.relpath(pkg, ART).replace("\\", "/")
    for f in files:
        h = sha(os.path.join(pkg, *f.split("/"))); assert S.get(f) == h, (pname, f, S.get(f), h)
        refs["%s/%s" % (pname, f)] = h
    refs["%s/SHA256SUMS.txt" % pname] = sha(os.path.join(pkg, "SHA256SUMS.txt"))
EV = os.path.join(UE, "Automation", "Evidence", "FarmTrade-20261027"); SRC = os.path.join(UE, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime")
evid = {"Automation/Evidence/FarmTrade-20261027/" + p: sha(os.path.join(EV, *p.split("/"))) for p in ("review.json", "20261027-124816-cd7448e5/farm-trade-verification.json", "source-changes.patch")}
code = {"Plugins/WayfarerRuntime/Source/WayfarerRuntime/" + p: sha(os.path.join(SRC, *p.split("/"))) for p in
        ("Private/WayfarerClientHUD.cpp", "Private/WayfarerViewTrade.cpp", "Private/WayfarerViewBusiness.cpp", "Private/WayfarerAgriculture.cpp", "Private/WayfarerSession.cpp",
         "Private/WayfarerEconomy.cpp", "Private/WayfarerFarmTradeAudit.cpp", "Private/WayfarerFreightTheme.h", "Private/WayfarerGameplayIconSpecs.h")}
for sub in ("boards", "previews", "data", "source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for sub in ("boards", "previews", "data"):
    for f in glob.glob(os.path.join(O, sub, "*")): shutil.copy2(f, os.path.join(ST, sub, os.path.basename(f)))
for f in glob.glob(os.path.join(W, "history", "*")): shutil.copy2(f, os.path.join(ST, "history", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
L = json.load(open(os.path.join(ST, "data", "trade-layout.json"), encoding="utf-8")); SPEC = json.load(open(os.path.join(ST, "source", "trade_states.json"), encoding="utf-8"))
A = L["states"]["A"]; assert not A["current"]["visibleWithoutScroll"]["confirm_y"] and A["proposed"]["visibleWithoutScroll"]["confirm_y"]
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-GP-TRADE-01-qinghe-procurement", "task": "MAIN-191 handover: ART-GP-TRADE-01 (P2, CPU layout suggestion, non-blocking)",
       "status": "awaiting Codex review", "conceptOnly": True, "installable": False, "unrealVerified": False, "gpuVerified": False, "actualSlateClicksVerified": False, "runtimeKeys": None,
       "main183Changed": False, "newButtonsPanelsStepsOrRules": False, "iconsRedrawn": False, "dynamicTextBakedIntoImages": False, "profitPromised": False, "generated": now,
       "states": {k: {"title": v["title"], "evidence": v["evidence"], "metricsSlate": {"current": L["states"][k]["current"]["metrics"], "proposed": L["states"][k]["proposed"]["metrics"]},
                      "visibleContentBottomSlate": L["states"][k]["current"]["visibleContentBottom"]} for k, v in SPEC["states"].items()},
       "exampleNumbers": "all numbers are examples from the MAIN-191 synthetic save evidence (sourceV8 / boughtV10 / ledger), not a personal save; 52 / 53 CR first-unit prices and 21 U free space computed from review.json rules.formula and Capacity = 24 + 4 x 0",
       "suggestions": ["quote block directly under the previewed good (current A: quote top y~985, confirm bottom y~1234, below the 634 visible content bottom; proposed 370 / 600)",
                       "split QuoteDetail into 本次报价 / 成交后 / 到站预估; never mix 应付 with an estimate or a profit", "take the 8 U threshold from the contract definition instead of fixed text; warn colour below it",
                       "after purchase, a standing warning when farm stock < whole food contract (existing OrderOffer acceptable / Stock)", "show hold.cost as 在船成本 · 尚未兑现 next to 持货",
                       "keep a save-failure line where the quote was until the next preview; toast unchanged; no new button or step",
                       "merge the repeated 本站不经营 sentence; disabled tint for non-tradable goods icons; keep their disabled buttons",
                       "to verify (read-only code inference): status card Units + loaded x 4 may show 8 / 24 U while the quote says 余舱 21 U in the settled synthetic state"],
       "dependencies": {"referenced read-only, not shipped (verified against their package SHA256SUMS)": refs, "MAIN-191 evidence (read)": evid,
                        "Unreal source read (Codex uncommitted MAIN-191 work; hash at read time)": code,
                        "task": {"Starship-Unreal-Lab/Docs/ArtRequests.md (MAIN-191, rolling)": sha(os.path.join(UE, "Docs", "ArtRequests.md")), "Starship-Interior/docs/并行开发.md (rolling)": sha(LOG)}},
       "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and "__pycache__" not in f),
       "failures": ["state B first read as 'an 8 U request rejected'; corrected to 'after buying 3 U only 5 U left < 8 U whole contract' from the MAIN-191 handover before any file was produced",
                    "first A board: group badge A covered badge B, notes unsorted, fold label over text - badges on first line, sorted, label on a backing (history/)",
                    "first overview: HUD-zone labels crowded and overflowing - larger scale, labels outside (history/)"],
       "notVerified": ["any engine / GPU look, actual Slate wrapping and line height, real clicks", "status card, key bar and cockpit background not drawn; scroll bar sketched",
                       "Slate linear colours on screen", "final wording of the proposed warning / failure / cost lines (Codex's)"],
       "tools": {"python": platform.python_version(), "PIL": "CPU only, no window, no GPU"}}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": now, "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_TRADE01_OK", len(allf))

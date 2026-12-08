# ART-UI-12 MAIN389 给Claude（更新）(Claude): bounded input / exit check of the four drills (patch, limp, shield, light) and the title entry.
# Static only. Reads the current Unreal source, which must equal the installed MAIN389 build (Review389/cpu.json sourceHashes, client d3c86528),
# and the local UE 5.8 engine source. Geometry is measured on existing originals only:
#   - title menu items and patch-drill controls: Review389 same-version originals / phase-112 records (index a1fd10ff, the only image entry);
#   - old drill pane rows: there is no same-version capture of the limp / shield / light panes. Row pitch is read from the older MAIN385
#     original Review385 practice-damaged (index 8808bae5) as a reference only; the old-pane layout code is line-identical to the
#     pre-MAIN387 backup, and every old-drill verdict stays pending an engineering capture.
# Nothing runs on the client. Output: <work>/data/input389.json.
# Usage: python u12r_input389.py <游戏 root> <work dir>
import sys, os, re, json, hashlib, difflib
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
UL = os.path.join(ROOT, "Starship-Unreal-Lab"); EVD = os.path.join(UL, "Automation", "Evidence")
SRC = os.path.join(UL, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime")
ENG = r"C:\Program Files\Epic Games\UE_5.8\Engine\Source\Runtime"
rel = lambda p: os.path.relpath(p, ROOT).replace("\\", "/")
def load(p):
    b = open(p, "rb").read(); return json.loads(b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig"))

# 1. Source identity: the cited files are the MAIN389 candidate's; the title equals the Review388 build that drew hud-return.
FILES = ["Private/WayfarerClientHUD.cpp", "Private/WayfarerWorkbench298.inl", "Private/WayfarerPracticeHUD387.inl", "Private/WayfarerTitle316.inl",
         "Private/WayfarerGameRuntime.cpp", "Private/WayfarerCharacter.cpp", "Private/WayfarerInterceptor317.inl", "Private/WayfarerPursuit.cpp",
         "Private/WayfarerPracticeMotion388.inl", "Private/WayfarerGameplay.cpp", "Public/WayfarerGameplay.h"]
C389 = load(os.path.join(EVD, "Review389", "cpu.json"))["sourceHashes"]; C388 = load(os.path.join(EVD, "Review388", "cpu.json"))["sourceHashes"]
source = {}
for f in FILES:
    h = sha(os.path.join(SRC, f)); k = "WayfarerRuntime/" + f
    assert C389.get(k) == h, ("source differs from the MAIN389 candidate", f)
    source[f] = {"sha256": h, "candidate389": True, "sameAsReview388Build": C388.get(k) == h}
OLD = os.path.join(EVD, "Review387", "backup", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private")
def block(t, a, b): i = t.index(a); return t[i:t.index(b, i)]
cur = {f: open(os.path.join(SRC, "Private", f), encoding="utf-8").read() for f in ("WayfarerClientHUD.cpp", "WayfarerWorkbench298.inl")}
old = {f: open(os.path.join(OLD, f), encoding="utf-8").read() for f in cur}
PANE = ("        if(Runtime->PursuitPractice.IsSet()){\n            auto Body=SNew(SVerticalBox);", "        if(G.ReportOpen&&")
assert block(cur["WayfarerClientHUD.cpp"], *PANE) == block(old["WayfarerClientHUD.cpp"], *PANE), "old drill pane changed since the pre-MAIN387 backup"
P298 = ("    TSharedRef<SWidget> Pane298(", "    TSharedRef<SWidget> WorkbenchColumn(")
assert block(cur["WayfarerWorkbench298.inl"], *P298) == block(old["WayfarerWorkbench298.inl"], *P298), "Pane298 changed"
def focusless(s):   # Button()/Command()/Cmd() with the MAIN388/389 focus and motion-command edits removed; layout tokens must remain identical
    s = re.sub(r"\s+", "", s)
    for t in (",boolFocusable=true", ".IsFocusable(Focusable)", "DrillCommand388=Id;", "DrillCommand388.Empty();", "constboolPractice=Runtime.IsValid()&&Runtime->PursuitPractice.IsSet();",
              "if(Practice&&FSlateApplication::IsInitialized())FSlateApplication::Get().SetAllUserFocusToGameViewport();", ",!Practice"): s = s.replace(t, "")
    return s.replace("[this,Id,Practice]", "[this,Id]")
BTN = ("    TSharedRef<SWidget> Button(const FString& Text", "    void Disclosure(")
assert focusless(block(old["WayfarerClientHUD.cpp"], *BTN)) == focusless(block(cur["WayfarerClientHUD.cpp"], *BTN)), "Button/Cmd layout changed beyond focus"

# 2. Code citations: each needle must occur exactly once; the line number is re-found, never typed.
CITE = [
 ("hud.preview", "Private/WayfarerClientHUD.cpp", "virtual FReply OnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event)override{if(Runtime.IsValid()&&Runtime->PursuitPractice.IsSet()){"),
 ("hud.preview.keys", "Private/WayfarerClientHUD.cpp", "Key==EKeys::C?TEXT(\"travel\"):Key==EKeys::X?TEXT(\"stop\"):Key==EKeys::Escape?TEXT(\"practice:pause\"):nullptr;"),
 ("hud.focusable", "Private/WayfarerClientHUD.cpp", "virtual bool SupportsKeyboardFocus()const override{return true;}"),
 ("hud.tick.title", "Private/WayfarerClientHUD.cpp", "if(TitlePendingFocus)FocusTitle();"),
 ("hud.button", "Private/WayfarerClientHUD.cpp", "auto Widget=SNew(SButton).IsFocusable(Focusable).ButtonStyle(&ButtonStyle)"),
 ("hud.command", "Private/WayfarerClientHUD.cpp", "void Command(const FString& Id){DrillCommand388=Id;"),
 ("hud.cmd", "Private/WayfarerClientHUD.cpp", "Command(Id);if(Practice&&FSlateApplication::IsInitialized())FSlateApplication::Get().SetAllUserFocusToGameViewport();},Enabled,IconKey,Selected,Primary,!Practice)"),
 ("hud.patchroute", "Private/WayfarerClientHUD.cpp", "if(Runtime->PursuitPractice.IsSet()&&Runtime->PursuitPractice->Patch.IsSet()){BuildPatch387();return;}"),
 ("hud.pane.paused", "Private/WayfarerClientHUD.cpp", "if(P.Paused)return FString(TEXT(\"演练已暂停\"));"),
 ("hud.pane.oldpatch", "Private/WayfarerClientHUD.cpp", "Cmd(Body,Trim?TEXT(\"恢复双机全推\"):TEXT(\"配平推力\"),Trim?TEXT(\"practice:fullthrust\"):TEXT(\"practice:balance\"),!P.Paused);"),
 ("hud.pane.limp", "Private/WayfarerClientHUD.cpp", "}else if(Runtime->PursuitPractice->Run.TwinDrive.IsSet()){"),
 ("hud.pane.shield", "Private/WayfarerClientHUD.cpp", "}else if(Runtime->PursuitPractice->Run.Protection.Equipped){"),
 ("hud.pane.list", "Private/WayfarerClientHUD.cpp", "for(auto Pair:{TPair<FString,FString>(TEXT(\"轻载\"),TEXT(\"light\"))"),
 ("hud.pane.tail", "Private/WayfarerClientHUD.cpp", "Cmd(Body,TEXT(\"暂停／继续\"),TEXT(\"practice:pause\"));Cmd(Body,TEXT(\"返回开始界面\"),TEXT(\"practice:back\"));"),
 ("hud.pane.slot", "Private/WayfarerClientHUD.cpp", "Root->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(24,24)[Pane298(Body)];"),
 ("bench.button", "Private/WayfarerWorkbench298.inl", "auto W=SNew(SButton).IsEnabled(Enabled).IsFocusable(Focusable)"),
 ("bench.dblguard", "Private/WayfarerWorkbench298.inl", "W->SetOnMouseDoubleClick(FPointerEventHandler::CreateLambda([](const FGeometry&,const FPointerEvent&){return FReply::Handled();}));"),
 ("bench.available", "Private/WayfarerWorkbench298.inl", "return !G.Blocked()&&G.Panel.IsEmpty()&&(G.Seated||G.External);"),
 ("bench.pane298", "Private/WayfarerWorkbench298.inl", "BorderBackgroundColor(Ink298(TEXT(\"c9caca\"))).Padding(22)[Content];"),
 ("patch.button", "Private/WayfarerPracticeHUD387.inl", ",Enabled,false,Primary,false,EBenchControl::Action,17,false);"),
 ("patch.live", "Private/WayfarerPracticeHUD387.inl", "const bool Running=P.Run.Result==EResult::Pursuing,Live=Running&&!P.Paused;"),
 ("patch.card", "Private/WayfarerPracticeHUD387.inl", "if(P.Paused||!Running){"),
 ("patch.card.result", "Private/WayfarerPracticeHUD387.inl", "case EResult::MissedGate:Caption=TEXT(\"错过接应区\");"),
 ("title.setfocus", "Private/WayfarerTitle316.inl", "FSlateApplication::Get().SetUserFocus(0,TitleButtons[TitleIndex],EFocusCause::Navigation);"),
 ("title.motion", "Private/WayfarerTitle316.inl", "SetReducedMotion(!Motion->Reduced,true);"),
 ("title.adopt", "Private/WayfarerTitle316.inl", "for(int32 I=0;I<TitleButtons.Num();++I)if(TitleButtons[I]->HasKeyboardFocus()){TitleIndex=I;break;}"),
 ("title.accept", "Private/WayfarerTitle316.inl", "if(K==EKeys::Enter||K==EKeys::SpaceBar){"),
 ("title.menu", "Private/WayfarerTitle316.inl", "Page->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(128,455,0,0)[Menu];"),
 ("title.item", "Private/WayfarerTitle316.inl", "const auto Widget=SNew(SButton).ButtonStyle(Main?&TitlePrimary:&TitleSecondary)"),
 ("title.outline", "Private/WayfarerTitle316.inl", ".BorderBackgroundColor_Lambda([this,Index](){return Index==TitleIndex?Theme->Color(TEXT(\"focus\")):FLinearColor::Transparent;})"),
 ("title.practice", "Private/WayfarerTitle316.inl", "Item(TEXT(\"practice:start\"),TEXT(\"追逐演练\"));"),
 ("title.pending", "Private/WayfarerTitle316.inl", "TitleIndex=FMath::Clamp(TitleIndex,0,TitleButtons.Num()-1);TitlePendingFocus=true;"),
 ("rt.deactivate", "Private/WayfarerGameRuntime.cpp", "FCoreDelegates::ApplicationWillDeactivateDelegate.AddUObject(this,&AWayfarerGameRuntime::LoseFocus)"),
 ("rt.losefocus", "Private/WayfarerGameRuntime.cpp", "void AWayfarerGameRuntime::LoseFocus(){if(PursuitPractice.IsSet()){PursuitPractice->Paused=true;return;}"),
 ("rt.togglepause", "Private/WayfarerGameRuntime.cpp", "void AWayfarerGameRuntime::TogglePause(){if(PursuitPractice.IsSet()){PursuitPractice->Paused=!PursuitPractice->Paused;return;}"),
 ("rt.start", "Private/WayfarerGameRuntime.cpp", "if(Command==TEXT(\"practice:start\")){StartPursuitPractice(TEXT(\"light\"));return;}"),
 ("rt.back", "Private/WayfarerGameRuntime.cpp", "if(Command==TEXT(\"practice:back\")){EndPursuitPractice();return;}"),
 ("rt.pause", "Private/WayfarerGameRuntime.cpp", "if(Command==TEXT(\"practice:pause\")||Command==TEXT(\"pause\")){PursuitPractice->Paused=!PursuitPractice->Paused;return;}"),
 ("rt.turn", "Private/WayfarerGameRuntime.cpp", "if(P.Run.Protection.Equipped&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing){"),
 ("rt.trim", "Private/WayfarerGameRuntime.cpp", "if(P.Run.TwinDrive.IsSet()&&!P.Paused&&P.Run.Result==WFPursuit::EResult::Pursuing)"),
 ("rt.restart", "Private/WayfarerGameRuntime.cpp", "if(Command.StartsWith(TEXT(\"practice:\")))StartPursuitPractice(Command.Mid(9));"),
 ("pc.c", "Private/WayfarerCharacter.cpp", "Input->BindKey(EKeys::C,IE_Pressed,this,&AWayfarerCharacter::Travel);"),
 ("pc.x", "Private/WayfarerCharacter.cpp", "Input->BindKey(EKeys::X,IE_Pressed,this,&AWayfarerCharacter::StopFlight);"),
 ("pc.esc", "Private/WayfarerCharacter.cpp", "Input->BindKey(EKeys::Escape,IE_Pressed,this,&AWayfarerCharacter::ToggleMenu);"),
 ("pc.togglemenu", "Private/WayfarerCharacter.cpp", "if(Runtime){Runtime->TogglePause();return;}"),
 ("game.blocked", "Public/WayfarerGameplay.h", "bool Blocked() const {return Paused||ReportOpen;}"),
 ("game.openpanel", "Private/WayfarerGameplay.cpp", "bool FWayfarerGameplay::OpenPanel(const FString& Id){if(Blocked())return false;"),
 ("practice.start", "Private/WayfarerInterceptor317.inl", "if(!Game||Game->Started||!Player||!Ship||!Stations||"),
 ("practice.profiles", "Private/WayfarerPursuit.cpp", "if(Name==TEXT(\"limp\")||Name==TEXT(\"escort\")||Name==TEXT(\"patch\")){"),
 ("motion.pause", "Private/WayfarerPracticeMotion388.inl", "if(P.Paused||P.Run.Result!=WFPursuit::EResult::Pursuing||"),
]
ENGINE = [
 ("ue.sbutton.dbl", r"Slate\Private\Widgets\Input\SButton.cpp", "// We didn't handle the double click, treat it as single click"),
 ("ue.swidget.dbl", r"SlateCore\Private\Widgets\SWidget.cpp", "return Data->MouseDoubleClickHandle.Execute(MyGeometry, MouseEvent);"),
 ("ue.app.dbl", r"Slate\Private\Framework\Application\SlateApplication.cpp", "FReply Reply = RoutePointerDoubleClickEvent( WidgetsUnderCursor, InMouseEvent );"),
 ("ue.app.mousefocus", r"Slate\Private\Framework\Application\SlateApplication.cpp", "SetUserFocus(PointerEvent.GetUserIndex(), NewFocusedWidgetPath, EFocusCause::Mouse);"),
 ("ue.app.showfocus", r"Slate\Private\Framework\Application\SlateApplication.cpp", "ShowFocus = InCause == EFocusCause::Navigation;"),
 ("ue.win.dblclks", r"ApplicationCore\Private\Windows\WindowsApplication.cpp", "wc.style = CS_DBLCLKS; // We want to receive double clicks"),
 ("ue.textblock.plain", r"Slate\Private\Widgets\Text\STextBlock.cpp", "FCreateSlateTextLayout(), FPlainTextLayoutMarshaller::Create(), InArgs._LineBreakPolicy);"),
 ("ue.plain.run", r"Slate\Private\Framework\Text\PlainTextLayoutMarshaller.cpp", "Runs.Add(FSlateTextRun::Create(FRunInfo(), LineText, DefaultTextStyle));"),
 ("ue.lines.empty", r"Core\Private\Containers\String.cpp", "if (LineBeginIndex <= Input.Len())"),
]
cites = {}
for key, f, needle in CITE + ENGINE:
    p = os.path.join(SRC, f) if not key.startswith("ue.") else os.path.join(ENG, f)
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    hits = [i + 1 for i, l in enumerate(lines) if needle in l]
    assert len(hits) == 1, ("citation not unique", key, hits)
    cites[key] = {"file": f.replace("\\", "/") if key.startswith("ue.") else f.split("/")[-1], "line": hits[0], "sha256": sha(p)[:12]}

# 3. Old pane button order, parsed from the source (never typed).
HUD = cur["WayfarerClientHUD.cpp"]; pane = block(HUD, *PANE)
CMD = re.compile(r'Cmd\(Body,TEXT\("([^"]+)"\),TEXT\("([^"]+)"\)\)')
def section(a, b): return pane[pane.index(a):pane.index(b, pane.index(a))]
limp = CMD.findall(section("}else if(Runtime->PursuitPractice->Run.TwinDrive.IsSet()){", "}else if(Runtime->PursuitPractice->Run.Protection.Equipped){"))
shield = CMD.findall(section("}else if(Runtime->PursuitPractice->Run.Protection.Equipped){", "            }else{"))
lst = [(a, "practice:" + b) for a, b in re.findall(r'(?:TPair<FString,FString>\(|\{)TEXT\("([^"]+)"\),TEXT\("([a-z]+)"\)[)}]', section("for(auto Pair:", "Cmd(Body,Pair.Key"))]
tail = CMD.findall(section("Cmd(Body,TEXT(\"暂停／继续\")", "Root->AddSlot()"))
assert [i for _, i in tail] == ["practice:pause", "practice:back"] and len(limp) == 6 and len(shield) == 5 and len(lst) == 8, (limp, shield, lst, tail)
PANES = {"light": lst + tail, "limp": limp + tail, "shield": shield + tail,
         "incoming": lst + [("侧推规避", "practice:evade")] + tail, "defend": lst + [("切换开火许可", "practice:permit")] + tail}
SURFACE = {"practice:light": "light", "practice:full": "light", "practice:damaged": "light", "practice:patrol": "light", "practice:incoming": "incoming",
           "practice:defend": "defend", "practice:limp": "limp", "practice:escort": "limp", "practice:shield": "shield", "practice:reserve": "shield",
           "practice:patch": "patch", "practice:back": "title"}

# 4. Geometry on existing originals (Slate units; both tiers are the same 1920x1080 SU canvas).
IDX389 = os.path.join(EVD, "Review389", "originals-for-claude.json"); IDX385 = os.path.join(EVD, "Review385", "originals-for-claude.json")
assert sha(IDX389).startswith("a1fd10ff") and sha(IDX385).startswith("8808bae5"), "index changed"
assert load(IDX389)["executableSHA"].startswith("d3c86528"), "Review389 originals are not from the MAIN389 client"
def listed(idx): return {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in load(idx)["images"]}
L389, L385 = listed(IDX389), listed(IDX385)
for p, s in L389.items(): assert sha(p) == s, ("Review389 original / SHA", p)
def frame(lst_, p):
    k = os.path.normcase(os.path.normpath(p)); assert k in lst_ and sha(p) == lst_[k], ("original / SHA", p); return np.asarray(Image.open(p).convert("RGB")).astype(int), lst_[k]
def runs(mask):
    out, s = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i - 1)); s = None
    return out
geo, frames = {}, {}
TITLE = ["继续航程", "减少动态效果", "报告问题", "制作信息", "追逐演练", "退出游戏"]
for tier in (720, 1080):
    k = tier / 1080.
    p = os.path.join(EVD, "Review389", "terminal", "shipping", str(tier), "hud-return.png"); a, h = frame(L389, p)
    frames["title%d" % tier] = {"original": rel(p), "sha256": h}
    col = a[:, int(round(136 * k))]
    fill = ((abs(col[:, 0] - 16) < 14) & (abs(col[:, 1] - 28) < 14) & (abs(col[:, 2] - 33) < 14)) | ((col[:, 0] > 230) & (col[:, 1] > 150) & (col[:, 1] < 215) & (col[:, 2] < 130))
    items = [r for r in runs(fill) if r[1] - r[0] >= 20 * k]
    assert len(items) == len(TITLE), ("title items", tier, items)
    geo["title%d" % tier] = [{"item": n, "x": [131, 580], "y": [round(r[0] / k, 1), round((r[1] + 1) / k, 1)]} for n, r in zip(TITLE, items)]
    p = os.path.join(EVD, "Review385", "terminal-r2", "shipping", str(tier), "practice-damaged.png"); a, h = frame(L385, p)
    frames["pane%d" % tier] = {"original": rel(p), "sha256": h, "role": "older MAIN385 original, row pitch reference only; not a same-version capture"}
    col = a[:, int(round(52 * k))]
    btn = (col[:, 1] - col[:, 0] > 14) & (col[:, 2] > 45) & (col[:, 1] > 40) & (col[:, 0] < 80)
    rows = [r for r in runs(btn) if r[1] - r[0] >= 30 * k]
    assert len(rows) == 8, ("old pane rows", tier, rows)
    tops = [r[0] / k for r in rows]; pitch = np.diff(tops)
    assert abs(pitch.mean() - 54) < 1.5 and pitch.std() < 1.2, ("row pitch", tier, pitch)
    mid = (rows[0][0] + rows[0][1]) // 2; x0, x1 = int(30 * k), int(520 * k)   # inside the pane borders (24 / 528 SU), whose tint is close to the button fill
    xs = x0 + np.where((a[mid, x0:x1, 1] - a[mid, x0:x1, 0] > 14) & (a[mid, x0:x1, 2] > 45))[0]
    geo["pane%d" % tier] = {"row0": [round(rows[0][0] / k, 1), round((rows[0][1] + 1) / k, 1)], "pitch": round(float(pitch.mean()), 1),
                            "x": [round(xs.min() / k, 1), round((xs.max() + 1) / k, 1)], "rowsMeasured": len(rows)}
    assert abs(geo["pane%d" % tier]["x"][0] - 46) < 3, ("pane content edge", geo["pane%d" % tier])   # Root padding 24 + Pane298 padding 22
# patch HUD controls (Review388 drill chain records): first frame of a new drill and the pause card
samples = {}
for tier in ("720", "1080"):
    pj = os.path.join(EVD, "Review389", "terminal", "shipping", tier, "phase-112.json"); frames["phase112-" + tier] = {"record": rel(pj), "sha256": sha(pj)}
    for s in load(pj)["presentationMetrics"]["samples"]:
        samples[(tier, s["file"].replace("\\", "/").split("/")[-1][:-4])] = s
def controls(tier, view): return [(c["id"], c["x"], c["y"], c["w"], c["h"]) for c in samples[(tier, view)]["layout"]["controls"] if c["w"] > 0]

# 5. Double-click landing: the second press of a double-click lands on whatever replaced the button (no guard on Button() or title items).
def overlap(a0, a1, b0, b1): return max(0., min(a1, b1) - max(a0, b0))
land = {}
for tier in (720, 1080):
    g = geo["pane%d" % tier]; t = geo["title%d" % tier]
    rowy = lambda r: (g["row0"][0] + r * g["pitch"], g["row0"][1] + r * g["pitch"])
    out = []
    for name in ("light", "limp", "shield"):
        for r, (cap, cid) in enumerate(PANES[name]):
            y0, y1 = rowy(r); nxt = SURFACE.get(cid, name)
            if nxt in PANES:
                tgt = PANES[nxt][r] if r < len(PANES[nxt]) else None
                harm = tgt is not None and (tgt[1] != cid or cid == "practice:pause")
                res = {"second": tgt[0] if tgt else None, "secondId": tgt[1] if tgt else None}
            elif nxt == "title":
                hits = [{"item": i["item"], "y": [round(max(y0, i["y"][0]), 1), round(min(y1, i["y"][1]), 1)], "x": [round(max(g["x"][0], 131), 1), round(min(g["x"][1], 580), 1)]}
                        for i in t if overlap(y0, y1, *i["y"]) > 0 and overlap(g["x"][0], g["x"][1], 131, 580) > 0]
                harm = bool(hits); res = {"titleHits": hits}
            else:   # patch HUD: any control under the old row?
                hits = [c[0] for c in controls(str(tier), "hud-depart") if overlap(y0, y1, c[2], c[2] + c[4]) > 0 and overlap(g["x"][0], g["x"][1], c[1], c[1] + c[3]) > 0]
                harm = bool(hits); res = {"patchHits": hits}
            out.append(dict(pane=name, row=r, button=cap, id=cid, y=[round(y0, 1), round(y1, 1)], next=nxt, harmful=harm, **res))
    # patch drill (BenchButton, guarded within the drill) -> other surfaces
    for cid in ("practice:light", "practice:back"):
        c = [c for c in controls(str(tier), "hud-paused") if c[0] == cid][0]
        if cid == "practice:back":
            hits = [i["item"] for i in t if overlap(c[2], c[2] + c[4], *i["y"]) > 0 and overlap(c[1], c[1] + c[3], 131, 580) > 0]
        else:
            hits = [r for r in range(len(PANES["light"])) if overlap(c[2], c[2] + c[4], *rowy(r)) > 0 and overlap(c[1], c[1] + c[3], *g["x"]) > 0]
        out.append(dict(pane="patch", button=cid, rect=[round(v, 1) for v in c[1:]], next="title" if cid == "practice:back" else "light", hits=hits, harmful=bool(hits)))
    # title entry (no guard): 追逐演练 -> light pane; 减少动态效果 -> same title item
    e = [i for i in t if i["item"] == "追逐演练"][0]
    hits = [r for r in range(len(PANES["light"])) if overlap(e["y"][0], e["y"][1], *rowy(r)) > 0 and overlap(131, 580, *g["x"]) > 0]
    out.append(dict(pane="title", button="追逐演练", id="practice:start", y=e["y"], next="light", hits=hits, harmful=bool(hits)))
    out.append(dict(pane="title", button="减少动态效果", id="motion", y=[i for i in t if i["item"] == "减少动态效果"][0]["y"], next="title", second="减少动态效果", harmful=True))
    land[str(tier)] = out
# both tiers must give the same verdicts
key = lambda o: [(x["pane"], x.get("row"), x["button"], x["harmful"], x.get("second"), [h["item"] for h in x.get("titleHits", [])]) for x in o]
assert key(land["720"]) == key(land["1080"]), "tiers disagree"
harm = [x for x in land["720"] if x["harmful"]]
os.makedirs(os.path.join(W, "data"), exist_ok=True)
json.dump({"task": "MAIN389 给Claude（更新）", "static": True, "clientRun": False, "client": "d3c86528b5d2a0133d48e17a775cbfc252f6cf86c3b6c103de15caebaf593cfc",
           "originalsIndex": {"path": rel(IDX389), "sha256": sha(IDX389)},
           "oldDrillCaptures": "none at this version: limp / shield / light verdicts are code-derived and pending an engineering capture",
           "source": source, "oldPaneUnchangedSincePreMAIN387": True, "citations": cites, "panes": {k: [list(b) for b in v] for k, v in PANES.items()},
           "frames": frames, "geometry": geo, "doubleClick": land, "harmful720": [(x["pane"], x["button"]) for x in harm]},
          open(os.path.join(W, "data", "input389.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
for x in harm: print("HARM", x["pane"], x.get("row"), x["button"], "->", x.get("second") or [h["item"] + str(h["y"]) for h in x.get("titleHits", [])] or x.get("hits"))
print("title720", [(i["item"], i["y"]) for i in geo["title720"]]); print("pane", geo["pane720"], geo["pane1080"])
print("citations", len(cites), {k: v["line"] for k, v in cites.items()})

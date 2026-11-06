# ART-OPT-01 cargo surfaces (Claude): freezes candidate-p0. Re-reads ArtRequests first (top must be MAIN382 with its Claude ask unchanged),
# checks the contract SHA, that data/checks.json passed for the current params and stills, then writes manifest.json (verification flags
# false) and SHA256SUMS.txt. If a newer MAIN appears: read it, then update this check. Usage: python cg_package.py <游戏 root> <candidate dir>
import sys, os, json, hashlib
ROOT, C = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
LAB = os.path.join(ROOT, "Starship-Unreal-Lab"); AR = os.path.join(LAB, "Docs", "ArtRequests.md"); art = open(AR, encoding="utf-8").read()
heads = [l for l in art.splitlines() if l.startswith("## ")]; assert heads[0].startswith("## MAIN382"), heads[:1]
ask = art[art.index(heads[0]):art.index(heads[1])]
for w in ("ART-OPT-01-cargo-surfaces-main382.json", "若两次低成本尝试仍无正常视距收益，写结论停止", "ART-OPT-01-cargo-surfaces-v1/candidate-p0", "所有验证标记保持false",
          "主任务最多6组同机位静态对照，备用最多2组"):
    assert w in ask, ("MAIN382 ask changed: read it first", w)
KP = os.path.join(LAB, "Docs", "ArtContracts", "ART-OPT-01-cargo-surfaces-main382.json"); K = json.load(open(KP, encoding="utf-8"))
CK = json.load(open(os.path.join(C, "data", "checks.json"), encoding="utf-8")); assert CK["pass"] and CK["A_identities"]["contract"] == sha(KP)
P = json.load(open(os.path.join(C, "source", "cg_params.json"), encoding="utf-8")); RL = json.load(open(os.path.join(C, "previews", "raw", "render-log.json"), encoding="utf-8"))
assert RL["params"]["sha256"] == sha(os.path.join(C, "source", "cg_params.json")) and RL["mode"] == "full" and sorted(RL["variants"]) == ["original", "strap"]
S1, S2 = (json.load(open(os.path.join(C, "logs", d, "stats.json"), encoding="utf-8")) for d in ("probe-a1", "probe-a2"))
st = P["candidates"]["STRAP"]
MAN = {"item": "OPT-01 cargo surfaces", "stage": "candidate-p0", "task": "MAIN382", "artRequestsSha256": sha(AR),
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-OPT-01-cargo-surfaces-main382.json", "sha256": sha(KP)},
       "primary": {"id": "OPT-01-CARGO", "parts": [it["id"] for it in K["primary"]["scope"]], "slots": K["primary"]["slots"], "result": "stopped - no recommended parameters",
                   "attempts": [{"params": "logs/probe-a1/params.json", "stills": "logs/probe-a1/", "shellRimSeparation": S1["variants"]["main"]["shellRimSeparation"],
                                 "rimP90": S1["variants"]["main"]["rim"]["p90"], "verdict": "whole case darker; rim highlights fell (p90 0.243 -> %.3f)" % S1["variants"]["main"]["rim"]["p90"]},
                                {"params": "logs/probe-a2/params.json", "stills": "logs/probe-a2/ (original frame reused from probe-a1)", "shellRimSeparation": S2["variants"]["a2_main"]["shellRimSeparation"],
                                 "rimP90": S2["variants"]["a2_main"]["rim"]["p90"], "verdict": "no visible normal-distance difference"}],
                   "originalSeparation": S1["variants"]["original"]["shellRimSeparation"],
                   "gapsForEngineering": ["rim metal read: Family 1 roughness is clamped to 0.35-0.65 by industrial_code and the hold reflection is dark, so steel rims render as dark bands (native F12 too); needs a shader clamp change or reflection capture / sky light - engineering scope",
                                          "shell coating read: Detail repeats every ~48 cm (uv*2.1) and broad noise is ~31 cm, so no coating-scale grain at F12; needs a new texture or a shader scale change - outside 'no new texture'",
                                          "rim edge line: the rims are 12-triangle boxes without bevels, so no edge highlight; needs geometry - outside parameter scope"]},
       "fallback": {"id": "OPT-01-STRAP", "recommended": True, "privateMI": {"suggestedName": "MI_cmat_0004_S1SecuredStrap", "parent": "/Game/Wayfarer/Materials/M_Industrial",
                                                                         "applyTo": st["parts"], "notShared": "cmat_0004 is used by 132 parts; only these six get the new MI"},
                    "parameters": {"Tint": {"original": CK["C_noNewResources"]["original"]["Tint"], "candidate": st["Tint"], "basis": "value written to the MI vector parameter, read as linear (install_runtime_cargo.py col() writes the manifest colour the same way today)"},
                                   "Broad": {"original": CK["C_noNewResources"]["original"]["Broad"], "candidate": st["Broad"]},
                                   "unchanged": {"Family": 2, "Metallic": 0.0, "Roughness": 0.55, "Stain": 0.0, "Variation": 0.19, "Patterned": 0, "textures": CK["C_noNewResources"]["textures"]}},
                    "why": "Family 2 fixes roughness at 0.88 + 0.1*weave (already low gloss) and the Fabric weave is sub-pixel at F12, so the 'hard board' look comes from the pale cream colour (the authored ochre shown raw-as-linear) and its flat tone; the candidate moves it to a webbing yellow with faint broad variation",
                    "identity": {"displayHueSatVal": {"original": CK["E_strapIdentity"]["originalHueSatVal"], "candidate": CK["E_strapIdentity"]["candidateHueSatVal"]},
                                 "fixedCue": "straps exist only on supplies_S1_secured; loose has no cmat_0004 part"}},
       "deliverables": {"parameters": "source/cg_params.json", "editableSource": "source/cg_params.json + source/cg_render.py (rebuilds the CPU scene and materials from the original meshes; no FBX re-delivered)",
                        "board": "previews/cg-01-货箱表面候选对照.png", "stills": ["previews/raw/original_1080.png", "previews/raw/strap_1080.png", "previews/raw/original_720.png", "previews/raw/strap_720.png"],
                        "checks": "data/checks.json"},
       "unchanged": "meshes, UVs, textures, labels / atlas, text, lights, exposure, collision, loading, Unreal / Unity / saves / frozen packages",
       "installed": False, "unrealVerified": False, "gpuVerified": False, "checksPassed": True}
json.dump(MAN, open(os.path.join(C, "manifest.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(dp, f), C).replace("\\", "/") for dp, _, fs in os.walk(C) for f in fs if f != "SHA256SUMS.txt")
assert not [f for f in files if f.endswith((".pyc", ".blend1", ".tmp"))], files
open(os.path.join(C, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(C, f)), f) for f in files))
print("CG_PACKAGE files", len(files) + 1, "SHA256SUMS", sha(os.path.join(C, "SHA256SUMS.txt"))); print("\n".join(files))

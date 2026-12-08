# ART-UI-12 (Claude): assembles the clickable sample session.html from u12.template.html, u12_model.js (field model + runtime guards),
# u12_spec.json (copy, Slate-unit layout, state presets) and the derived bases (bases/bases.json). Images and fonts are referenced by
# relative path (bases sit next to the page; fonts stay in freight-art-v132). The review overlay ("显示接应灯留空区") draws the chase keep
# rects measured on the Review385 originals (data/keep-measured.json) and the measured ship box. Writes <out>/session.html and
# <out>/data/session-data.json.
# Usage: python u12_html.py <source dir> <out dir>   (out dir must already hold bases/ and data/keep-measured.json)
import sys, os, json
SRC, OUT = sys.argv[1:3]
T = open(os.path.join(SRC, "u12.template.html"), encoding="utf-8").read(); MODEL = open(os.path.join(SRC, "u12_model.js"), encoding="utf-8").read()
SP = json.load(open(os.path.join(SRC, "u12_spec.json"), encoding="utf-8"))
B = json.load(open(os.path.join(OUT, "bases", "bases.json"), encoding="utf-8")); ME = json.load(open(os.path.join(OUT, "data", "keep-measured.json"), encoding="utf-8"))
img, base = {}, {}
for r in B:
    img.setdefault(r["id"], {})[r["tier"]] = "bases/" + r["out"]; base[r["id"]] = {"file": r["file"], "shows": r["shows"], "treat": r["paneTreatment"].split(" ")[0]}
keep = {}
for t, M in ME["tiers"].items():
    lamps = [l["measured"] or l["stored"] for l in M["lamps"]]
    keep[t] = [["追尾灯留空（实测，含边距）", lamps, "#ffb547"], ["全部机位灯与灯架留空", [M["keepUnionInclSilhouettes"]], "#5fd3c3"], ["船体（实测）", [M["ship"]], "#a7b6b8"]]
D = {k: SP[k] for k in ("copy", "cmdLabel", "L", "groups", "state")}
D.update({"img": img, "base": base, "keep": keep})
for g in D["groups"]:
    for sid in g["states"]: assert sid in D["state"], sid
assert all(set(v) == {"720", "1080"} for v in img.values())
assert T.count("/*@TITLE@*/") == 2 and T.count("/*@DATA@*/{}") == 1 and T.count("/*@MODEL@*/") == 1 and T.count("/*@FONT@*/") == 3
html = (T.replace("/*@TITLE@*/", SP["title"]).replace("/*@DATA@*/{}", json.dumps(D, ensure_ascii=False)).replace("/*@MODEL@*/", MODEL)
         .replace("/*@FONT@*/", "../../../freight-art-v132/fonts/HarmonyOS_Sans_SC/"))
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
open(os.path.join(OUT, "session.html"), "w", encoding="utf-8", newline="\n").write(html)
json.dump(D, open(os.path.join(OUT, "data", "session-data.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("U12_HTML", len(html), "states", len(D["state"]), "groups", len(D["groups"]))

# ART-UI-12 legacy panes (Claude): assembles the clickable candidate legacy.html from lp.template.html, lp_model.js and lp_spec.json, plus
# the base metadata of lp_bases.py (data/bases.json). Originals are referenced by their own path (relative to the page; nothing copied),
# fonts by the freight-art-v132 path P0 used. Writes <out>/legacy.html and <out>/data/legacy-data.json.
# Usage: python lp_html.py <source dir> <out dir>
import sys, os, json
SRC, OUT = sys.argv[1:3]
T = open(os.path.join(SRC, "lp.template.html"), encoding="utf-8").read(); MODEL = open(os.path.join(SRC, "lp_model.js"), encoding="utf-8").read()
SP = json.load(open(os.path.join(SRC, "lp_spec.json"), encoding="utf-8")); BA = json.load(open(os.path.join(OUT, "data", "bases.json"), encoding="utf-8"))
UP = "../../../../../"           # <kit>/<work or candidate>/legacy.html -> 游戏 root
bases = {}
for b in BA["bases"]:
    bases.setdefault(b["id"], {})[int(b["tier"])] = {"src": UP + b["path"], "sha256": b["sha256"], "pane": b.get("pane"), "fill": b.get("fill"), "feather": b.get("feather"), "ship": b["ship"]}
D = {k: SP[k] for k in ("copy", "cmdLabel", "drills", "L", "groups", "state")}; D["bases"] = bases
for g in D["groups"]:
    for sid in g["states"]:
        s = D["state"][sid]; assert s["drill"] == g["drill"], sid
        for k in (s["base"], s["compare"]): assert k in bases and set(bases[k]) == {720, 1080}, (sid, k)
        assert set(s["record"]) <= {s["base"]}, ("a record must come from the state's own base", sid)
assert T.count("/*@TITLE@*/") == 2 and T.count("/*@DATA@*/{}") == 1 and T.count("/*@MODEL@*/") == 1 and T.count("/*@FONT@*/") == 3
html = (T.replace("/*@TITLE@*/", SP["title"]).replace("/*@DATA@*/{}", json.dumps(D, ensure_ascii=False)).replace("/*@MODEL@*/", MODEL)
         .replace("/*@FONT@*/", "../../../freight-art-v132/fonts/HarmonyOS_Sans_SC/"))
open(os.path.join(OUT, "legacy.html"), "w", encoding="utf-8", newline="\n").write(html)
json.dump(D, open(os.path.join(OUT, "data", "legacy-data.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("LP_HTML", len(html), "states", len(D["state"]), "bases", len(bases))

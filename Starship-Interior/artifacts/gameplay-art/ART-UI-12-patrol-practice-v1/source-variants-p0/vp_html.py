# ART-UI-12 remaining variants (Claude): assembles the clickable sample variants.html from vp.template.html, vp_model.js and vp_spec.json.
# The seven variants are drawn on a neutral CPU plate (no same-version capture exists for them). The comparison switch shows the installed
# MAIN393 originals of the family template by their own path, each checked against Review393/originals-for-claude.json first; nothing is
# copied. Writes <out>/variants.html and <out>/data/variants-data.json.
# Usage: python vp_html.py <游戏 root> <source dir> <out dir>
import sys, os, json, hashlib
ROOT, SRC, OUT = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
T = open(os.path.join(SRC, "vp.template.html"), encoding="utf-8").read(); MODEL = open(os.path.join(SRC, "vp_model.js"), encoding="utf-8").read()
SP = json.load(open(os.path.join(SRC, "vp_spec.json"), encoding="utf-8"))
IDX = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review393", "originals-for-claude.json")
listed = {os.path.normcase(os.path.normpath(i["path"])): i["sha256"] for i in json.load(open(IDX, encoding="utf-8"))["images"]}
UP = "../../../../../"
refs = sorted({v for f in SP["families"].values() for v in f["installed"].values()}); installed = {}
for r in refs:
    for tier in (720, 1080):
        p = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence", "Review393", "terminal", "shipping", str(tier), r + ".png")
        k = os.path.normcase(os.path.normpath(p)); assert k in listed, ("not in Review393 index", p); h = sha(p); assert h == listed[k], ("SHA mismatch", p)
        installed.setdefault(r, {})[tier] = {"src": UP + os.path.relpath(p, ROOT).replace("\\", "/"), "path": os.path.relpath(p, ROOT).replace("\\", "/"), "sha256": h}
D = {k: SP[k] for k in ("copy", "cmdLabel", "listDrills", "families", "drills", "L", "groups", "state", "images")}; D["installed"] = installed
D["index"] = {"path": os.path.relpath(IDX, ROOT).replace("\\", "/"), "sha256": sha(IDX)}
for g in D["groups"]:
    for sid in g["states"]: assert D["state"][sid]["drill"] == g["drill"], sid
for sid in D["images"]: assert sid in D["state"], sid
assert len(D["images"]) * 2 <= 24 and len(SP["families"]) <= 4
assert T.count("/*@TITLE@*/") == 2 and T.count("/*@DATA@*/{}") == 1 and T.count("/*@MODEL@*/") == 1 and T.count("/*@FONT@*/") == 3
html = (T.replace("/*@TITLE@*/", SP["title"]).replace("/*@DATA@*/{}", json.dumps(D, ensure_ascii=False)).replace("/*@MODEL@*/", MODEL)
         .replace("/*@FONT@*/", "../../../freight-art-v132/fonts/HarmonyOS_Sans_SC/"))
os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
open(os.path.join(OUT, "variants.html"), "w", encoding="utf-8", newline="\n").write(html)
json.dump(D, open(os.path.join(OUT, "data", "variants-data.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("VP_HTML", len(html), "states", len(D["state"]), "installed refs", len(installed), "index", D["index"]["sha256"][:8])

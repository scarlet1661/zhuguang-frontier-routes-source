# ART-FUT-DETAIL-01 (Claude, plan only): measure the CURRENT cockpit main-console assets from the Unreal import manifest (read-only) - part
# sizes (cm), triangle counts, material slots and the Industrial Finish parameters - plus the runtime text surfaces and interaction points that a
# refinement must keep. No mesh is opened, modelled or rendered. Unreal frame: cm, X bow, Y right, Z up.
# Usage: python measure_console.py <Unreal project dir> <out json>
import sys, os, json, re
UE, OUT = sys.argv[1:3]
M = json.load(open(os.path.join(UE, "SourceData", "import-manifest.json"), encoding="utf-8")); MAT = {x["id"]: x for x in M["materials"]}
BIND = json.load(open(os.path.join(UE, "SourceData", "runtime-cabin-bindings.json"), encoding="utf-8"))
def num(n): g = re.search(r"CockpitMesh_(\d+)", n); return int(g.group(1)) if g else -1
GROUPS = {"desk shell (both wings, one mesh)": lambda p: p["name"] == "ConsoleBridge", "centre pedestal": lambda p: p["name"] in ("Cockpit_n00075_body", "Cockpit_n00075_plinth"),
          "insert pads": lambda p: p["name"] in ("ConsoleCenterInsert", "ConsoleInsertLeft", "ConsoleInsertRight"), "wing returns": lambda p: p["name"] in ("ConsoleReturnLeft", "ConsoleReturnRight"),
          "main screen group Node_0078": lambda p: "/Node_0078/" in p["sourcePath"], "left screen group Node_0120": lambda p: "/Node_0120/" in p["sourcePath"],
          "push buttons": lambda p: 99 <= num(p["name"]) <= 113, "joystick (right)": lambda p: 151 <= num(p["name"]) <= 157 or 1273 <= num(p["name"]) <= 1275,
          "throttle (left)": lambda p: 158 <= num(p["name"]) <= 160 or 1276 <= num(p["name"]) <= 1293, "rotary knobs": lambda p: 1216 <= num(p["name"]) <= 1236,
          "switch bases": lambda p: 1294 <= num(p["name"]) <= 1305}
def side(p): y = (p["boundsMin"][1] + p["boundsMax"][1]) / 2; return "left" if y < -20 else "right" if y > 20 else "centre"
out, used = {}, set()
for g, f in GROUPS.items():
    rows = []
    for p in M["parts"]:
        if f(p):
            used.update(p["slots"]); rows.append({"name": p["name"], "part": p["id"], "side": side(p), "sizeCm": [round(b - a, 1) for a, b in zip(p["boundsMin"], p["boundsMax"])],
                                                 "minCm": [round(v, 1) for v in p["boundsMin"]], "maxCm": [round(v, 1) for v in p["boundsMax"]], "triangles": p["triangles"], "slots": p["slots"]})
    out[g] = rows
mats = {m: {k: MAT[m].get(k) for k in ("name", "shader", "color", "emission", "metallic", "roughness", "broad", "stain", "roughVariation", "patterned")} | {"textures": [(t["property"], t["file"], t["scale"]["x"]) for t in MAT[m].get("textures", [])]} for m in sorted(used)}
def find(x, key):                                                               # the binding entry with this key, wherever it sits in the file
    if isinstance(x, dict):
        if x.get("key") == key: return x
        x = list(x.values())
    if isinstance(x, list):
        for v in x:
            r = find(v, key)
            if r: return r
text = {k: {kk: find(BIND, k)[kk] for kk in ("path", "position", "normal", "width", "height")} for k in ("instrument0", "instrument1")}
COL = {c["id"]: {"name": c["name"], "minCm": [round(v, 1) for v in c["boundsMin"]], "maxCm": [round(v, 1) for v in c["boundsMax"]]} for c in M["colliders"] if c["id"] in ("contact_0188", "contact_0189", "contact_0192", "contact_0194")}
res = {"source": "Starship-Unreal-Lab/SourceData/import-manifest.json + runtime-cabin-bindings.json (read only)", "frame": "Unreal cm, X bow, Y right, Z up",
       "parts": out, "materials": mats, "runtimeTextSurfaces": text, "colliders": COL,
       "interaction": {"seat": [660, 0, 136], "bridge": [835, 126, 131], "source": "WayfarerInteraction.cpp (Point for 'seat' / 'bridge')"},
       "eye": {"position": [725, 0, 187], "fovDeg": 76, "source": "ArtRequests.md (seat camera)"}}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("MEASURE_OK", {g: len(r) for g, r in out.items()}, "materials", len(mats), "text", list(text), "colliders", list(COL))

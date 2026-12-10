import json, sys, re
from pathlib import Path
lab = Path(sys.argv[1])
rb = json.loads((lab / "SourceData/runtime-bindings.json").read_text(encoding="utf8"))
print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in rb.items()})
def walk(o, path=""):
    if isinstance(o, dict):
        s = json.dumps(o, ensure_ascii=False)
        if ("Door" in s or "door" in s) and len(s) < 900:
            print(path, s[:900]); return
        for k, v in o.items(): walk(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): walk(v, path + "[%d]" % i)
walk(rb)
man = json.loads((lab / "SourceData/import-manifest.json").read_text(encoding="utf8"))
for p in man["parts"]:
    if "BoardingPressureDoor" in p["sourcePath"] or "FlightPressureDoor" in p["sourcePath"] or "BoardingJamb" in p["sourcePath"]:
        print(p["id"], p["sourcePath"], [round(v, 1) for v in p["boundsMin"]], [round(v, 1) for v in p["boundsMax"]], p["slots"])
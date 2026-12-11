"""Print what sits around the berth: baseline blend meshes and unretired client readback parts.
python -B h18_survey.py <package dir>
"""
import json
from pathlib import Path
import sys

import numpy as np

package = Path(sys.argv[1])
base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
print("file objects", base["objectsInFile"], "collections", [(c["name"], c["objects"]) for c in base["collections"]])
zones = {}
for row in base["objects"]:
    zones.setdefault(" | ".join(row["object"].split(" | ")[:2]), []).append(row)
for zone, rows in sorted(zones.items()):
    print(f"{zone}: {len(rows)}")
for row in base["objects"]:
    label = row["object"].split(" | ")[-1].split(".")[0]
    if label in ("duvet", "pillow", "gather", "piped seam"):
        print(row["object"], row["materials"], row["uvLayers"], row["activeUV"], row["vertices"], row["triangles"], row["polygons"], row["smooth"], row["boundsMin"], row["boundsMax"], row["custom"], row["collections"])
for name in ("Canvas1036", "Twill1036", "Linen1032", "Ivory1036"):
    print(name, json.dumps(base["materials"].get(name), ensure_ascii=False))
back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
print("inputs", back["inputs"])
for ident, part in sorted(back["parts"].items()):
    print(ident, "RET" if part["retired"] else "   ", part["boundsMin"], part["boundsMax"], (part["mesh"] or "").split("/")[-1][:40], part["materials"], part["owner"])

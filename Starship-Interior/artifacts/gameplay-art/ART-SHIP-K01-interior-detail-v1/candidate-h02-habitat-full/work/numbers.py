import json, sys
p = sys.argv[1]
c = json.load(open(p + "/changes.json", encoding="utf8"))
k = json.load(open(p + "/check.json", encoding="utf8"))
print("parts", c["parts"], "tris", c["triangleDelta"], "unique", c["uniqueMeshes"], c["uniqueMeshTriangles"])
print("zones", {z: (v["parts"], v["triangles"]) for z, v in c["zones"].items()})
print("inst", {n: (m["placements"], m["triangles"]) for n, m in c["instancedMeshes"].items()})
tot = {}
for z, v in k["finishUse"].items():
    for f, n in v.items():
        tot[f] = tot.get(f, 0) + n
print("finish", tot, c["finishes"])
print("fasteners", {n: (v["placed"], v["leftOutUnderFurnitureKeepOutOrNewParts"]) for n, v in c["measured"]["deck"]["fasteners"].items()})
print("measured keys", list(c["measured"]))
print("coves", c["measured"]["coves"])
print("hangers", c["measured"]["alcove rail hangers"])
print("feeds", c["measured"]["tray feed conduits"], "screws", c["measured"]["tray rim screws"])
print("port", c["measured"]["port band"])
for n, x in (("aisle", k["walkingCapsule"]["aisle"]), ("door", k["walkingCapsule"]["toAirlockDoor"])):
    print(n, {q: x[q] for q in x if q.startswith(("min", "largest"))}, "negBefore", len(x["negativeGapStationsBefore"]),
          "negAfter", len(x["negativeGapStationsAfter"]), x["negativeGapStationsBefore"][:8])
print("ceil", {q: k["ceiling"][q] for q in ("lowestNewPointZ", "lowestNewPart", "lightSightRays", "lightSightRaysBlockedByNewParts")})
print("riders", k["door"]["riders"])
print("base", k["base"]["objectsCompared"], k["base"]["keepOutBoxes"], k["base"]["partsMarkedReplacedHiddenOrRetired"], k["instancedPlacements"])
r = json.load(open(p + "/base-report.json", encoding="utf8"))
print({q: (v if not isinstance(v, (dict, list)) else type(v).__name__) for q, v in r.items()})

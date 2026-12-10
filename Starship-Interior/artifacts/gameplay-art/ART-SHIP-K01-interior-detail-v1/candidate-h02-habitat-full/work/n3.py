import json, sys
k = json.load(open(sys.argv[1] + "/check.json", encoding="utf8"))
for n in ("aisle", "toAirlockDoor"):
    c = k["walkingCapsule"][n]
    s = c["stationsWithSmallerGap"]
    print(n, len(s), max(x[2] for x in s), c["minGapBeforeCm"]["value"], c["minGapAfterCm"]["value"], c["minHeadroomZBefore"], c["minHeadroomZAfter"],
          c["minClearWidthBeforeCm"]["value"], c["minClearWidthAfterCm"]["value"], len(c["negativeGapStationsBefore"]), len(c["negativeGapStationsAfter"]), c["largestLocalCeilingDropCm"])
print(k["newParts"], k["triangleDelta"], k["uniqueMeshes"], k["instancedPlacements"], k["partsByZone"], k["trianglesByZone"])
print(k["finishHabitatBaseUsers"])
tot = {}
for z, v in k["finishUse"].items():
    for f, n in v.items():
        tot[f] = tot.get(f, 0) + n
print(tot)
m = json.load(open(sys.argv[1] + "/renders/marks.json", encoding="utf8"))
print({n: len(v["marks"]) for n, v in m["frames"].items()})

import json, sys
c = json.load(open(sys.argv[1] + "/changes.json", encoding="utf8"))
print(c["parts"], c["triangleDelta"], c["uniqueMeshes"], c["uniqueMeshTriangles"], c["modelSHA256"])
print({z: (v["parts"], v["triangles"]) for z, v in c["zones"].items()})
print(sum(m["placements"] for m in c["instancedMeshes"].values()), len(c["instancedMeshes"]), len([r for r in c["changes"] if not r["instanceOf"]]))
print(json.dumps(c["measured"]["left out after probing"], ensure_ascii=False)[:1500])
print(sum(v["placed"] for v in c["measured"]["deck"]["fasteners"].values()), sum(v["leftOutUnderFurnitureKeepOutOrNewParts"] for v in c["measured"]["deck"]["fasteners"].values()))

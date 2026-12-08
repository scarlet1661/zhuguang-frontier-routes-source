"""Resolve original K-01 visual actor tags, keeping doors and collision independent."""
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
EVIDENCE = LAB / "Automation/Evidence/K01HelmIntegration/fit"
SOURCE = LAB / "SourceData"

# Source assembly/modules, not a spatial cull. Each group names its replacement.
GROUPS = {
    "Seat shell, carriage, bolsters, belts and cushion trim": [
        (62, 74), (1285, 1289)],
    "Transverse bridge, original centre screen, side inserts and switches": [
        (76, 121), (133, 145), (1192, 1199), (1207, 1221), (1252, 1284)],
    "Console shrouds, plinths, side lockers and inner faces": [(2260, 2275)],
    "Two re-cut side walls, two window returns, replacement upper header": [
        (122, 122), (124, 124), (2241, 2242), (2244, 2244)],
}
# Frame and gasket, seat support, and front sill remain in the ship.
KEEP = {f"part_{i:05}" for i in (1838, 1839, 2287, 1172, 1173, 1174, 1175, 1181, 1185, 1693)}


def emit(name, data):
    (EVIDENCE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((SOURCE / "import-manifest.json").read_bytes())
    bind = json.loads((SOURCE / "runtime-bindings.json").read_bytes())
    actors = {a["actor"]: a for a in bind["actors"]}
    rows = {r["id"]: r for r in manifest["parts"]}
    retired = {}
    for label, ranges in GROUPS.items():
        for lo, hi in ranges:
            for i in range(lo, hi + 1):
                name = f"part_{i:05}"
                if name in rows:
                    retired[name] = label
    assert not KEEP.intersection(retired)
    for name in retired:
        if actors[name]["kind"] != "visual" or actors[name]["blocksPawn"] or actors[name]["mechanism"]:
            raise ValueError(f"attempted to retire a functional actor: {name}")
    originals = sorted(retired)
    emit("retired.json", originals)
    emit("runtime-retired.json", ["text_part_01177", "text_part_01249", "text_part_01251"])
    emit("retired-scope.json", [{"part": n, "name": rows[n]["name"], "replacement": retired[n]} for n in originals])
    print(f"{len(originals)} static visual actor tags; retained {len(KEEP)} explicit witnesses")


if __name__ == "__main__":
    main()

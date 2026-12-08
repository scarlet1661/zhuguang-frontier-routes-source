"""Validate the actual bindings and paired captures for the left cockpit liner."""
PARTS = {"part_00122": "000", "part_00127": "000", "part_02241": "010", "part_02243": "011"}


def states(height):
    assert height in (720, 1080)
    views = ("left",) if height == 720 else ("left", "centre", "outside")
    return [f"{view}-{variant}" for view in views for variant in ("before", "after")]


def metrics(report, height):
    assert report.get("liner608") and not report.get("console603")
    assert all(report[key] for key in ("passed", "normalEntry", "seated", "otherAssetsUnchanged",
                                       "comparisonOnly", "meshesRestored"))
    assert not report["personalSaveAccessed"]
    assert report["screens"]["passed"] and report["screens"]["count"] == 8
    parts = report["parts"]
    assert len(parts) == len(PARTS) and {p["id"] for p in parts} == PARTS.keys()
    for part in parts:
        name = part["id"]
        old = f"batch_{PARTS[name]}_{name}"
        assert part["before"] == f"/Game/Wayfarer/Meshes/{old}.{old}"
        assert part["after"] == f"/Game/Wayfarer/Inspection608/Liner/{name}.{name}"
        assert part["collision"] == 0 and part["basis"]["sharedMaterialPreserved"]
    samples = report["samples"]
    assert [s["file"] for s in samples] == [s+".png" for s in states(height)]
    for before, after in zip(samples[::2], samples[1::2]):
        assert not before["after"] and after["after"] and before["fov"] == 76
        for key in ("camera", "rotation", "exposure", "fov", "state"):
            assert before[key] == after[key], key
        assert len(after["lods"]) == len(parts) and all(0 <= lod <= 2 for lod in after["lods"])

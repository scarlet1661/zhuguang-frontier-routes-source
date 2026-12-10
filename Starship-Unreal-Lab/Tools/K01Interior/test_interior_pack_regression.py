#!/usr/bin/env python3
"""Offline stdlib positive + tampered negative regression suite for verify_interior_pack.py.

Uses read-only copies of real K01Interior1029 receipts (M01, H01, first-M01-H01) and normal-r34/static.json
inside isolated temporary directories. Never modifies Starship-Unreal-Lab or any existing evidence.

Usage (from workspace root):
    python 交付包/Antigravity-逐光美术/K01-INTERIOR-PACK-REGRESSION/test_interior_pack_regression.py \
        --lab Starship-Unreal-Lab
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
VERIFIER = HERE / "verify_interior_pack.py"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json_any(path: Path):
    raw = path.read_bytes()
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    return json.loads(text)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_temp_fixture(lab: Path, tmp_root: Path) -> tuple[Path, Path, Path]:
    """Create a complete isolated fixture cloning real K01Interior1029 receipts + synthetic staged root."""
    src_ev = lab / "Automation/Evidence/K01Interior1029"
    src_rel = lab / "Automation/Evidence/IntegratedDeparture/normal-r34"

    ev = tmp_root / "evidence"
    rel = tmp_root / "release"
    staged = tmp_root / "staged"

    # Copy real metadata JSONs (never copy giant paks; create matching hashes in fixture)
    shutil.copy2(src_rel / "static.json", (rel / "static.json") if False else rel.mkdir(parents=True, exist_ok=True) or (rel / "static.json"))
    (ev / "client").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_ev / "client/build.json", ev / "client/build.json")

    for z in ("M01", "H01"):
        (ev / z).mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_ev / z / "spec.json", ev / z / "spec.json")
        shutil.copy2(src_ev / z / "cooked.json", ev / z / "cooked.json")

    run_dst = ev / "first-M01-H01/haven/1080"
    run_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_ev / "first-M01-H01/haven/1080/mounted.json", run_dst / "mounted.json")
    shutil.copy2(src_ev / "first-M01-H01/haven/1080/phase-108.json", run_dst / "phase-108.json")

    # Build a synthetic staged root whose files & hashes are 100% consistent with fixture receipts
    static_rec = load_json_any(rel / "static.json")
    build_rec = load_json_any(ev / "client/build.json")
    mounted = load_json_any(run_dst / "mounted.json")

    def stage_blob(rel_key: str, content: bytes) -> str:
        p = staged / rel_key
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return sha256_bytes(content)

    # Protected cockpit + EXE blobs (synthetic small bytes, update fixture static/build/mounted consistently)
    for k in (
        "WayfarerCandidate/Content/Vessels/K01/flightdeck.json",
        "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.pak",
        "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.utoc",
        "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.ucas",
    ):
        h = stage_blob(k, f"fixture-protected:{k}".encode("utf-8"))
        static_rec["hashes"][k] = h
        mounted["before"][k] = h
        mounted["after"][k] = h
    exe_k = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    exe_h = stage_blob(exe_k, b"fixture-exe-bytes")
    build_rec["sha256"] = exe_h
    mounted["before"][exe_k] = exe_h
    mounted["after"][exe_k] = exe_h

    # Zone paks & staged interior-*.json manifests
    zone_map = {"M01": ("engineering", "Engineering", 996), "H01": ("habitat", "Habitat", 998)}
    for z, (short_name, cap_name, num) in zone_map.items():
        spec = load_json_any(ev / z / "spec.json")
        cooked = load_json_any(ev / z / "cooked.json")
        for ext in ("pak", "utoc", "ucas"):
            fname = f"K01{cap_name}Native_{num}_P.{ext}"
            k = f"WayfarerCandidate/Content/Paks/{fname}"
            h = stage_blob(k, f"fixture-container:{z}:{fname}".encode("utf-8"))
            cooked["files"][fname] = h
            mounted["before"][k] = h
            mounted["after"][k] = h
            # Also mirror into ev/<zone>/pack/
            pk_p = ev / z / "pack" / fname
            pk_p.parent.mkdir(parents=True, exist_ok=True)
            pk_p.write_bytes(f"fixture-container:{z}:{fname}".encode("utf-8"))
        write_json(ev / z / "cooked.json", cooked)

        mf_key = f"WayfarerCandidate/Content/Vessels/K01/interior-{short_name}.json"
        mf_obj = {
            "schema": "k01-interior-pack/1",
            "id": z,
            "anchorOrigin": [0.0, 0.0, 0.0],
            "modules": spec["modules"],
            "lamps": [],
        }
        mf_bytes = (json.dumps(mf_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        mf_h = stage_blob(mf_key, mf_bytes)
        mounted["before"][mf_key] = mf_h
        mounted["after"][mf_key] = mf_h

    write_json(rel / "static.json", static_rec)
    write_json(ev / "client/build.json", build_rec)
    write_json(run_dst / "mounted.json", mounted)
    return ev, rel, staged


def run_verifier(ev: Path, rel: Path, staged: Path | None = None) -> tuple[int, dict]:
    cmd = [
        sys.executable,
        str(VERIFIER),
        "--evidence",
        str(ev),
        "--step",
        "first-M01-H01",
        "--release",
        str(rel),
    ]
    if staged is not None:
        cmd += ["--staged-root", str(staged)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, json.loads(proc.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", default="Starship-Unreal-Lab", help="Path to Starship-Unreal-Lab")
    parser.add_argument("--json-out", default="", help="Optional path to save test results JSON")
    args = parser.parse_args()
    lab = Path(args.lab).resolve()

    results = []

    def record(name: str, expect_pass: bool, expected_code: str | None, rc: int, out: dict):
        if expect_pass:
            ok = rc == 0 and out["passed"] is True
        else:
            ok = rc != 0 and out["passed"] is False and (expected_code in out["errorCodes"])
        results.append({
            "case": name,
            "expectPass": expect_pass,
            "expectedErrorCode": expected_code,
            "returncode": rc,
            "actualErrorCodes": out["errorCodes"],
            "testPassed": ok,
        })
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {name:36s} rc={rc} codes={out['errorCodes']}")

    # Positive 1: Direct read-only run against real Starship-Unreal-Lab K01Interior1029 evidence
    rc, out = run_verifier(
        lab / "Automation/Evidence/K01Interior1029",
        lab / "Automation/Evidence/IntegratedDeparture/normal-r34",
        staged=None,
    )
    record("pos_real_k01interior1029_readonly", True, None, rc, out)

    # Positive 2: Isolated temp root fixture with full staged manifests + containers
    with tempfile.TemporaryDirectory(prefix="k01-pack-pos-") as td:
        ev, rel, staged = build_temp_fixture(lab, Path(td))
        rc, out = run_verifier(ev, rel, staged)
        record("pos_temp_fixture_with_staged_root", True, None, rc, out)

    # Negative cases (each mutates ONE invariant in a fresh temp fixture)
    def run_neg(name: str, expected_code: str, mutator):
        with tempfile.TemporaryDirectory(prefix=f"k01-pack-{name}-") as td:
            ev, rel, staged = build_temp_fixture(lab, Path(td))
            mutator(ev, rel, staged)
            rc, out = run_verifier(ev, rel, staged)
            record(name, False, expected_code, rc, out)

    # Neg 1: Same-count wrong pack (H01 swapped to H99 with same 4 modules, total still 18, 2 packs)
    def mut_same_count_wrong_pack(ev, rel, staged):
        run = ev / "first-M01-H01/haven/1080"
        ph = load_json_any(run / "phase-108.json")
        ph["presentationMetrics"]["interiorPacks"][1]["id"] = "H99"
        write_json(run / "phase-108.json", ph)
        mt = load_json_any(run / "mounted.json")
        mt["observed"]["H99"] = mt["observed"].pop("H01")
        write_json(run / "mounted.json", mt)

    run_neg("neg_same_count_wrong_pack", "WRONG_PACK_SAME_COUNT", mut_same_count_wrong_pack)

    # Neg 2: Missing pack (H01 omitted from observer interiorPacks)
    def mut_missing_pack(ev, rel, staged):
        run = ev / "first-M01-H01/haven/1080"
        ph = load_json_any(run / "phase-108.json")
        ph["presentationMetrics"]["interiorPacks"] = [ph["presentationMetrics"]["interiorPacks"][0]]
        ph["presentationMetrics"]["interiorModules"] = 14
        write_json(run / "phase-108.json", ph)

    run_neg("neg_missing_pack", "MISSING_PACK", mut_missing_pack)

    # Neg 3: Path traversal in mounted.json / manifest
    def mut_path_traversal(ev, rel, staged):
        run = ev / "first-M01-H01/haven/1080"
        mt = load_json_any(run / "mounted.json")
        evil_k = "WayfarerCandidate/Content/Vessels/K01/../../Saved/evil.json"
        h = sha256_bytes(b"evil")
        mt["before"][evil_k] = h
        mt["after"][evil_k] = h
        write_json(run / "mounted.json", mt)

    run_neg("neg_path_traversal", "PATH_TRAVERSAL", mut_path_traversal)

    # Neg 4: Duplicate pack ID in staged manifests & observer
    def mut_duplicate_id(ev, rel, staged):
        dup = staged / "WayfarerCandidate/Content/Vessels/K01/interior-habitat-copy.json"
        shutil.copy2(staged / "WayfarerCandidate/Content/Vessels/K01/interior-habitat.json", dup)
        run = ev / "first-M01-H01/haven/1080"
        ph = load_json_any(run / "phase-108.json")
        ph["presentationMetrics"]["interiorPacks"].append(dict(ph["presentationMetrics"]["interiorPacks"][1]))
        write_json(run / "phase-108.json", ph)

    run_neg("neg_duplicate_pack_id", "DUPLICATE_PACK_ID", mut_duplicate_id)

    # Neg 5: Bad transform (non-numeric location + degenerate zero scale) in staged manifest
    def mut_bad_transform(ev, rel, staged):
        mf = staged / "WayfarerCandidate/Content/Vessels/K01/interior-habitat.json"
        d = load_json_any(mf)
        d["modules"][0]["instances"] = [{"location": [100.0, "NaN", 50.0], "scale": [0.0, 1.0, 1.0]}]
        write_json(mf, d)
        # Re-sync mounted hash so we specifically isolate BAD_TRANSFORM
        h = sha256_bytes(mf.read_bytes())
        run = ev / "first-M01-H01/haven/1080"
        mt = load_json_any(run / "mounted.json")
        k = "WayfarerCandidate/Content/Vessels/K01/interior-habitat.json"
        mt["before"][k] = h
        mt["after"][k] = h
        write_json(run / "mounted.json", mt)

    run_neg("neg_bad_transform", "BAD_TRANSFORM", mut_bad_transform)

    # Neg 6: Accidental deletion of protected cockpit file (K01HelmNative_999_P.pak)
    def mut_deleted_cockpit_file(ev, rel, staged):
        (staged / "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.pak").unlink()

    run_neg("neg_deleted_cockpit_protected_file", "COCKPIT_PROTECTED_MISSING", mut_deleted_cockpit_file)

    # Neg 7: Modified protected cockpit flightdeck.json SHA
    def mut_modified_cockpit_sha(ev, rel, staged):
        p = staged / "WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
        p.write_bytes(b"tampered-flightdeck")

    run_neg("neg_modified_cockpit_protected_sha", "COCKPIT_PROTECTED_MODIFIED", mut_modified_cockpit_sha)

    # Neg 8: Container SHA256 mismatch on disk
    def mut_container_sha_mismatch(ev, rel, staged):
        p = staged / "WayfarerCandidate/Content/Paks/K01HabitatNative_998_P.pak"
        p.write_bytes(b"corrupted-habitat-pak")

    run_neg("neg_container_sha_mismatch", "CONTAINER_SHA_MISMATCH", mut_container_sha_mismatch)

    # Neg 9: Observer helm module count drift (58 -> 57)
    def mut_observer_helm_count(ev, rel, staged):
        run = ev / "first-M01-H01/haven/1080"
        ph = load_json_any(run / "phase-108.json")
        ph["presentationMetrics"]["modules"] = 57
        write_json(run / "phase-108.json", ph)

    run_neg("neg_observer_helm_count_drift", "OBSERVER_HELM_COUNT", mut_observer_helm_count)

    # Neg 10: Before/after hash drift during run
    def mut_before_after_drift(ev, rel, staged):
        run = ev / "first-M01-H01/haven/1080"
        mt = load_json_any(run / "mounted.json")
        k = "WayfarerCandidate/Content/Vessels/K01/interior-habitat.json"
        mt["after"][k] = "0" * 64
        write_json(run / "mounted.json", mt)

    run_neg("neg_before_after_drift", "BEFORE_AFTER_MISMATCH", mut_before_after_drift)

    all_ok = all(r["testPassed"] for r in results)
    summary = {
        "allPassed": all_ok,
        "total": len(results),
        "passed": sum(1 for r in results if r["testPassed"]),
        "cases": results,
    }
    if args.json_out:
        write_json(Path(args.json_out), summary)
    print(f"\nSUMMARY: {summary['passed']}/{summary['total']} passed (allPassed={all_ok})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

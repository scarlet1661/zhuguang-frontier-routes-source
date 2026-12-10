#!/usr/bin/env python3
"""Offline stdlib regression verifier for K-01 interior compartment pack installation.

Validates:
  1. Manifest and container path containment (blocks path traversal / absolute paths)
  2. Protected cockpit & executable files (before == after, matches R34 baseline & client build)
  3. Container (.pak/.utoc/.ucas) and manifest SHA256 integrity across cooked.json, mounted.json,
     pack artifacts, and optional staged client root
  4. Exact pack identity & module counts (catches missing packs, extra packs, and same-count wrong packs)
  5. Duplicate pack IDs and duplicate module assets
  6. Observer phase-108.json module counts (helm == 58, interior == sum(expected)), pack names,
     mounted flags, and zero missing assets
  7. Manifest schema and transform validity (anchorOrigin, bounds, instances location/rotation/scale/customData,
     collisionBoxes/solidEquipment, lamps)

Standard library Python only. Never modifies inputs or launches any engine/client.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys

PACKS = {"H": ("Habitat", 998), "M": ("Engineering", 996), "C": ("Cargo", 997)}
EXE_KEY = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
FLIGHT_KEY = "WayfarerCandidate/Content/Vessels/K01/flightdeck.json"
HELM_PAK_KEYS = (
    "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.pak",
    "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.utoc",
    "WayfarerCandidate/Content/Paks/K01HelmNative_999_P.ucas",
)
PROTECTED_KEYS = (EXE_KEY, FLIGHT_KEY, *HELM_PAK_KEYS)
ALLOWED_MOUNT_PREFIXES = (
    "WayfarerCandidate/Binaries/Win64/",
    "WayfarerCandidate/Content/Vessels/K01/",
    "WayfarerCandidate/Content/Paks/",
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig")
    return json.loads(text)


def is_finite_number(val) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


def is_vec3(val) -> bool:
    return isinstance(val, list) and len(val) == 3 and all(is_finite_number(x) for x in val)


def check_safe_relpath(rel: str, allowed_prefixes: tuple[str, ...]) -> tuple[bool, str]:
    if not isinstance(rel, str) or not rel:
        return False, "empty_or_non_string"
    if "\\" in rel or rel.startswith("/") or re.match(r"^[A-Za-z]:", rel):
        return False, "backslash_or_absolute_or_drive"
    parts = PurePosixPath(rel).parts
    if not parts or any(p in ("..", ".") for p in parts):
        return False, "dot_or_parent_traversal"
    norm = PurePosixPath(rel).as_posix()
    if norm != rel:
        return False, "non_canonical_path"
    if allowed_prefixes and not any(rel.startswith(pref) for pref in allowed_prefixes):
        return False, "outside_allowed_prefix"
    return True, ""


def validate_manifest_transforms(manifest: dict, label: str, errors: list[dict]) -> None:
    def err(code: str, detail: str):
        errors.append({"code": code, "target": label, "detail": detail})

    if manifest.get("schema") != "k01-interior-pack/1":
        err("BAD_SCHEMA", f"expected schema 'k01-interior-pack/1', got {manifest.get('schema')!r}")
    if not is_vec3(manifest.get("anchorOrigin")):
        err("BAD_TRANSFORM", f"invalid anchorOrigin: {manifest.get('anchorOrigin')!r}")

    modules = manifest.get("modules")
    if not isinstance(modules, list) or not modules:
        err("BAD_SCHEMA", "modules must be a non-empty list")
        return

    seen_assets = set()
    for idx, mod in enumerate(modules):
        if not isinstance(mod, dict):
            err("BAD_SCHEMA", f"modules[{idx}] is not an object")
            continue
        asset = mod.get("asset", "")
        if not isinstance(asset, str) or not asset.startswith("/Game/") or ".." in asset:
            err("PATH_TRAVERSAL", f"modules[{idx}].asset invalid: {asset!r}")
        if asset in seen_assets and not mod.get("instances"):
            err("DUPLICATE_MODULE", f"duplicate non-instanced module asset: {asset}")
        seen_assets.add(asset)

        if "cullDistanceCm" in mod and (not is_finite_number(mod["cullDistanceCm"]) or mod["cullDistanceCm"] < 0):
            err("BAD_TRANSFORM", f"modules[{idx}].cullDistanceCm invalid: {mod['cullDistanceCm']!r}")

        if "bounds" in mod:
            b = mod["bounds"]
            if not (isinstance(b, list) and len(b) == 2 and is_vec3(b[0]) and is_vec3(b[1])):
                err("BAD_TRANSFORM", f"modules[{idx}].bounds malformed")
            elif any(b[0][i] > b[1][i] for i in range(3)):
                err("BAD_TRANSFORM", f"modules[{idx}].bounds min > max: {b!r}")

        if "instances" in mod:
            insts = mod["instances"]
            if not isinstance(insts, list):
                err("BAD_TRANSFORM", f"modules[{idx}].instances is not a list")
            else:
                for j, inst in enumerate(insts):
                    if not isinstance(inst, dict):
                        err("BAD_TRANSFORM", f"modules[{idx}].instances[{j}] is not an object")
                        continue
                    if not is_vec3(inst.get("location")):
                        err("BAD_TRANSFORM", f"modules[{idx}].instances[{j}].location invalid: {inst.get('location')!r}")
                    if "rotation" in inst and not is_vec3(inst["rotation"]):
                        err("BAD_TRANSFORM", f"modules[{idx}].instances[{j}].rotation invalid: {inst.get('rotation')!r}")
                    if "scale" in inst:
                        sc = inst["scale"]
                        if not is_vec3(sc) or any(abs(x) < 1e-4 for x in sc):
                            err("BAD_TRANSFORM", f"modules[{idx}].instances[{j}].scale invalid/degenerate: {sc!r}")
                    if "customData" in inst:
                        cd = inst["customData"]
                        if not isinstance(cd, list) or not all(is_finite_number(x) for x in cd):
                            err("BAD_TRANSFORM", f"modules[{idx}].instances[{j}].customData invalid")

    for box_field in ("solidEquipment", "collisionBoxes"):
        if box_field in manifest:
            boxes = manifest[box_field]
            if not isinstance(boxes, list):
                err("BAD_TRANSFORM", f"{box_field} is not a list")
                continue
            for j, box in enumerate(boxes):
                if not isinstance(box, dict):
                    err("BAD_TRANSFORM", f"{box_field}[{j}] is not an object")
                    continue
                if not is_vec3(box.get("center")):
                    err("BAD_TRANSFORM", f"{box_field}[{j}].center invalid")
                ext = box.get("extent")
                if not is_vec3(ext) or any(x <= 0 for x in ext):
                    err("BAD_TRANSFORM", f"{box_field}[{j}].extent invalid/non-positive: {ext!r}")
                if "rotation" in box and not is_vec3(box["rotation"]):
                    err("BAD_TRANSFORM", f"{box_field}[{j}].rotation invalid")
                if "yaw" in box and not is_finite_number(box["yaw"]):
                    err("BAD_TRANSFORM", f"{box_field}[{j}].yaw invalid")

    if "lamps" in manifest:
        lamps = manifest["lamps"]
        if not isinstance(lamps, list):
            err("BAD_TRANSFORM", "lamps is not a list")
        else:
            for j, lp in enumerate(lamps):
                if not isinstance(lp, dict):
                    err("BAD_TRANSFORM", f"lamps[{j}] is not an object")
                    continue
                for vfield in ("centre", "direction", "rgb"):
                    if not is_vec3(lp.get(vfield)):
                        err("BAD_TRANSFORM", f"lamps[{j}].{vfield} invalid")
                for nfield in ("cd", "radius", "width", "height"):
                    if not is_finite_number(lp.get(nfield)) or lp[nfield] < 0:
                        err("BAD_TRANSFORM", f"lamps[{j}].{nfield} invalid")


def verify(
    evidence_dir: Path,
    step: str,
    release_dir: Path,
    zones: list[str] | None = None,
    port: str = "haven",
    height: int = 1080,
    client_build: Path | None = None,
    staged_root: Path | None = None,
    expected_helm_modules: int = 58,
) -> dict:
    errors: list[dict] = []
    warnings: list[str] = []
    checks: list[dict] = []

    def add_err(code: str, target: str, detail: str):
        errors.append({"code": code, "target": target, "detail": detail})

    if not zones:
        parts = step.split("-")[1:]
        zones = parts if parts else []
    if not zones:
        add_err("BAD_ARGS", step, "no zones specified or parsed from step name")
        return {"passed": False, "errors": errors, "warnings": warnings, "checks": checks}

    # Check duplicate requested zones
    if len(set(zones)) != len(zones):
        add_err("DUPLICATE_PACK_ID", "zones", f"duplicate zone in requested list: {zones}")

    # Load baseline release static.json and client/build.json
    static_path = release_dir / "static.json"
    if not static_path.exists():
        add_err("MISSING_INPUT", str(static_path), "release static.json not found")
        return {"passed": False, "errors": errors, "warnings": warnings, "checks": checks}
    static_rec = load_json(static_path)

    build_path = client_build or (evidence_dir / "client/build.json")
    if not build_path.exists():
        add_err("MISSING_INPUT", str(build_path), "client build.json not found")
        return {"passed": False, "errors": errors, "warnings": warnings, "checks": checks}
    build_rec = load_json(build_path)

    run_dir = evidence_dir / step / port / str(height)
    mounted_path = run_dir / "mounted.json"
    phase_path = run_dir / "phase-108.json"
    for req_name, req_path in (("mounted.json", mounted_path), ("phase-108.json", phase_path)):
        if not req_path.exists():
            add_err("MISSING_INPUT", req_name, f"missing receipt: {req_path.name}")
            return {"passed": False, "errors": errors, "warnings": warnings, "checks": checks}

    mounted = load_json(mounted_path)
    phase = load_json(phase_path)

    # 1. Validate mounted.json paths & before == after
    before = mounted.get("before")
    after = mounted.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        add_err("BAD_RECEIPT", "mounted.json", "before/after must be dicts")
        return {"passed": False, "errors": errors, "warnings": warnings, "checks": checks}

    for side_name, mapping in (("before", before), ("after", after)):
        for k, h in mapping.items():
            ok, reason = check_safe_relpath(k, ALLOWED_MOUNT_PREFIXES)
            if not ok:
                add_err("PATH_TRAVERSAL", f"mounted.{side_name}:{k}", reason)
            if not isinstance(h, str) or not SHA256_RE.match(h):
                add_err("BAD_HASH", f"mounted.{side_name}:{k}", f"invalid sha256: {h!r}")

    if before != after:
        diff_keys = sorted(set(before) ^ set(after) | {k for k in set(before) & set(after) if before[k] != after[k]})
        add_err("BEFORE_AFTER_MISMATCH", "mounted.json", f"keys changed across run: {diff_keys}")
    checks.append({"name": "mounted_before_equals_after", "pass": before == after})

    # 2. Protected cockpit & EXE files
    expected_protected = {k: static_rec["hashes"][k] for k in (FLIGHT_KEY, *HELM_PAK_KEYS)}
    expected_protected[EXE_KEY] = build_rec["sha256"]
    for k, exp_sha in expected_protected.items():
        if k not in before or k not in after:
            add_err("COCKPIT_PROTECTED_MISSING", k, "protected cockpit/exe key missing from mounted.json")
        else:
            if before[k] != exp_sha or after[k] != exp_sha:
                add_err("COCKPIT_PROTECTED_MODIFIED", k, f"expected {exp_sha}, got before={before[k]} after={after[k]}")
        if staged_root is not None:
            p = staged_root / k
            if not p.exists():
                add_err("COCKPIT_PROTECTED_MISSING", f"staged:{k}", "protected file missing on disk")
            else:
                got = sha256_file(p)
                if got != exp_sha:
                    add_err("COCKPIT_PROTECTED_MODIFIED", f"staged:{k}", f"disk sha {got} != expected {exp_sha}")

    # 3. Per-zone spec.json, cooked.json, pack files, expected manifest & container keys
    expected_pack_keys: dict[str, dict] = {}
    expected_total_interior = 0
    for zone in zones:
        if not zone or zone[0] not in PACKS:
            add_err("BAD_ZONE", zone, f"unknown zone prefix {zone!r}")
            continue
        pack_name, pack_num = PACKS[zone[0]]
        zdir = evidence_dir / zone
        spec_p = zdir / "spec.json"
        cooked_p = zdir / "cooked.json"
        if not spec_p.exists() or not cooked_p.exists():
            add_err("MISSING_INPUT", zone, "missing spec.json or cooked.json")
            continue
        spec = load_json(spec_p)
        cooked = load_json(cooked_p)

        exp_container = f"K01{pack_name}Native_{pack_num}_P"
        exp_root = f"/Game/K01{pack_name}Native"
        if spec.get("container") != exp_container:
            add_err("WRONG_PACK_SAME_COUNT", f"{zone}:spec.container",
                    f"expected {exp_container}, got {spec.get('container')!r}")
        if spec.get("root") != exp_root:
            add_err("WRONG_PACK_SAME_COUNT", f"{zone}:spec.root",
                    f"expected {exp_root}, got {spec.get('root')!r}")

        spec_mods = spec.get("modules", [])
        cooked_mods = cooked.get("modules")
        if len(spec_mods) != cooked_mods:
            add_err("MODULE_COUNT_MISMATCH", zone, f"spec has {len(spec_mods)} modules, cooked has {cooked_mods}")

        # Validate spec module asset paths & bounds
        for idx, m in enumerate(spec_mods):
            asset = m.get("asset", "")
            if not isinstance(asset, str) or not asset.startswith(exp_root + "/") or ".." in asset:
                add_err("PATH_TRAVERSAL", f"{zone}:spec.modules[{idx}]", f"asset {asset!r} outside {exp_root}/")
            if "bounds" in m:
                b = m["bounds"]
                if not (isinstance(b, list) and len(b) == 2 and is_vec3(b[0]) and is_vec3(b[1])) or any(
                    b[0][i] > b[1][i] for i in range(3)
                ):
                    add_err("BAD_TRANSFORM", f"{zone}:spec.modules[{idx}].bounds", f"invalid bounds: {b!r}")

        cooked_files = cooked.get("files", {})
        exp_file_names = {f"{exp_container}.{ext}" for ext in ("pak", "utoc", "ucas")}
        if set(cooked_files.keys()) != exp_file_names:
            add_err("CONTAINER_MISSING", f"{zone}:cooked.files",
                    f"expected {sorted(exp_file_names)}, got {sorted(cooked_files.keys())}")

        for fname, fsha in cooked_files.items():
            ok, reason = check_safe_relpath(f"WayfarerCandidate/Content/Paks/{fname}", ("WayfarerCandidate/Content/Paks/",))
            if not ok:
                add_err("PATH_TRAVERSAL", f"{zone}:cooked.files:{fname}", reason)
                continue
            mkey = f"WayfarerCandidate/Content/Paks/{fname}"
            if mkey not in before:
                add_err("CONTAINER_MISSING", mkey, f"container file missing from mounted.json before")
            elif before[mkey] != fsha:
                add_err("CONTAINER_SHA_MISMATCH", mkey, f"mounted {before[mkey]} != cooked {fsha}")
            # Verify pack artifact on disk if present
            disk_pack = zdir / "pack" / fname
            if disk_pack.exists():
                actual_sha = sha256_file(disk_pack)
                if actual_sha != fsha:
                    add_err("CONTAINER_SHA_MISMATCH", f"pack:{zone}/{fname}", f"disk {actual_sha} != cooked {fsha}")
            if staged_root is not None:
                st_p = staged_root / mkey
                if not st_p.exists():
                    add_err("CONTAINER_MISSING", f"staged:{mkey}", "container file missing in staged root")
                elif sha256_file(st_p) != fsha:
                    add_err("CONTAINER_SHA_MISMATCH", f"staged:{mkey}", f"staged sha != cooked {fsha}")

        manifest_rel_content = f"Vessels/K01/interior-{pack_name.lower()}.json"
        manifest_key = f"WayfarerCandidate/Content/{manifest_rel_content}"
        if manifest_key not in before:
            add_err("MANIFEST_MISSING", manifest_key, "zone manifest missing from mounted.json")

        expected_pack_keys[zone] = {
            "manifest": manifest_rel_content,
            "manifestKey": manifest_key,
            "modules": cooked_mods,
            "container": exp_container,
        }
        expected_total_interior += int(cooked_mods or 0)

    # 4. Validate optional staged_root interior-*.json manifests (transforms, duplicate IDs, SHA)
    if staged_root is not None:
        vdir = staged_root / "WayfarerCandidate/Content/Vessels/K01"
        staged_manifests = sorted(vdir.glob("interior-*.json")) if vdir.exists() else []
        seen_staged_ids: set[str] = set()
        for mf in staged_manifests:
            rel = mf.relative_to(staged_root).as_posix()
            ok, reason = check_safe_relpath(rel, ("WayfarerCandidate/Content/Vessels/K01/",))
            if not ok:
                add_err("PATH_TRAVERSAL", f"staged:{rel}", reason)
            if rel in before:
                disk_sha = sha256_file(mf)
                if disk_sha != before[rel]:
                    add_err("MANIFEST_SHA_MISMATCH", f"staged:{rel}", f"disk {disk_sha} != mounted {before[rel]}")
            else:
                add_err("UNEXPECTED_PACK", f"staged:{rel}", "staged interior-*.json not recorded in mounted.json")
            try:
                mdata = load_json(mf)
            except Exception as exc:
                add_err("BAD_SCHEMA", f"staged:{rel}", f"json parse error: {exc}")
                continue
            mid = mdata.get("id") or mf.stem
            if mid in seen_staged_ids:
                add_err("DUPLICATE_PACK_ID", f"staged:{rel}", f"duplicate pack id '{mid}'")
            seen_staged_ids.add(mid)
            validate_manifest_transforms(mdata, f"staged:{rel}", errors)

    # 5. Validate mounted.json requested / observed vs expected
    req_map = mounted.get("requested", {})
    obs_map = mounted.get("observed", {})
    exp_counts = {z: info["modules"] for z, info in expected_pack_keys.items()}
    if req_map != exp_counts:
        code = "WRONG_PACK_SAME_COUNT" if len(req_map) == len(exp_counts) and sum(req_map.values()) == sum(exp_counts.values()) else "MISSING_PACK"
        add_err(code, "mounted.requested", f"expected {exp_counts}, got {req_map}")
    if obs_map != exp_counts:
        code = "WRONG_PACK_SAME_COUNT" if len(obs_map) == len(exp_counts) and sum(obs_map.values()) == sum(exp_counts.values()) else "MISSING_PACK"
        add_err(code, "mounted.observed", f"expected {exp_counts}, got {obs_map}")

    # 6. Validate phase-108.json observer report
    if not phase.get("passed") or not phase.get("actualPackagedClient"):
        add_err("OBSERVER_FAILED", "phase-108.json",
                f"passed={phase.get('passed')} actualPackagedClient={phase.get('actualPackagedClient')}")
    pm = phase.get("presentationMetrics", {})
    if not pm.get("passed"):
        add_err("OBSERVER_FAILED", "phase-108.presentationMetrics", f"presentationMetrics.passed={pm.get('passed')}")
    if pm.get("modules") != expected_helm_modules:
        add_err("OBSERVER_HELM_COUNT", "phase-108.presentationMetrics.modules",
                f"expected {expected_helm_modules}, got {pm.get('modules')}")
    if pm.get("interiorModules") != expected_total_interior:
        add_err("OBSERVER_INTERIOR_COUNT", "phase-108.presentationMetrics.interiorModules",
                f"expected {expected_total_interior}, got {pm.get('interiorModules')}")
    if pm.get("missing"):
        add_err("OBSERVER_MISSING_ASSETS", "phase-108.presentationMetrics.missing", f"non-empty missing: {pm.get('missing')}")

    packs_list = pm.get("interiorPacks", [])
    if not isinstance(packs_list, list):
        add_err("BAD_RECEIPT", "phase-108.interiorPacks", "interiorPacks is not a list")
        packs_list = []

    seen_obs_ids: set[str] = set()
    obs_by_id: dict[str, dict] = {}
    for idx, pk in enumerate(packs_list):
        if not isinstance(pk, dict):
            add_err("BAD_RECEIPT", f"phase-108.interiorPacks[{idx}]", "pack entry is not an object")
            continue
        pid = pk.get("id", "")
        mf_path = pk.get("manifest", "")
        ok, reason = check_safe_relpath(mf_path, ("Vessels/K01/",))
        if not ok:
            add_err("PATH_TRAVERSAL", f"phase-108.interiorPacks[{idx}].manifest", f"{mf_path!r}: {reason}")
        if pid in seen_obs_ids:
            add_err("DUPLICATE_PACK_ID", f"phase-108.interiorPacks[{idx}]", f"duplicate observed pack id '{pid}'")
        seen_obs_ids.add(pid)
        obs_by_id[pid] = pk
        if not pk.get("mounted"):
            add_err("OBSERVER_FAILED", f"phase-108.interiorPacks[{pid}]", "mounted is false")
        if pk.get("missingAssets"):
            add_err("OBSERVER_MISSING_ASSETS", f"phase-108.interiorPacks[{pid}]", f"missingAssets={pk['missingAssets']}")
        if pk.get("mountedModules") != pk.get("expectedModules"):
            add_err("MODULE_COUNT_MISMATCH", f"phase-108.interiorPacks[{pid}]",
                    f"mountedModules={pk.get('mountedModules')} != expectedModules={pk.get('expectedModules')}")
        if int(pk.get("mountedInstances", 0)) < int(pk.get("mountedModules", 0)):
            add_err("MODULE_COUNT_MISMATCH", f"phase-108.interiorPacks[{pid}]",
                    f"mountedInstances={pk.get('mountedInstances')} < mountedModules={pk.get('mountedModules')}")

    exp_id_set = set(expected_pack_keys.keys())
    obs_id_set = set(obs_by_id.keys())
    if obs_id_set != exp_id_set:
        if len(obs_id_set) == len(exp_id_set):
            add_err("WRONG_PACK_SAME_COUNT", "phase-108.interiorPacks",
                    f"same pack count ({len(exp_id_set)}) but wrong pack IDs: expected {sorted(exp_id_set)}, got {sorted(obs_id_set)}")
        else:
            missing_ids = sorted(exp_id_set - obs_id_set)
            extra_ids = sorted(obs_id_set - exp_id_set)
            if missing_ids:
                add_err("MISSING_PACK", "phase-108.interiorPacks", f"missing pack IDs: {missing_ids}")
            if extra_ids:
                add_err("UNEXPECTED_PACK", "phase-108.interiorPacks", f"unexpected pack IDs: {extra_ids}")

    for pid, info in expected_pack_keys.items():
        pk = obs_by_id.get(pid)
        if not pk:
            continue
        if pk.get("manifest") != info["manifest"]:
            add_err("WRONG_PACK_SAME_COUNT", f"phase-108.interiorPacks[{pid}].manifest",
                    f"expected {info['manifest']}, got {pk.get('manifest')}")
        if pk.get("mountedModules") != info["modules"]:
            add_err("MODULE_COUNT_MISMATCH", f"phase-108.interiorPacks[{pid}].mountedModules",
                    f"expected {info['modules']}, got {pk.get('mountedModules')}")

    passed = len(errors) == 0
    return {
        "passed": passed,
        "step": step,
        "zones": zones,
        "helmModules": pm.get("modules"),
        "interiorModules": pm.get("interiorModules"),
        "observedPackIds": sorted(obs_id_set),
        "errorCount": len(errors),
        "errorCodes": sorted({e["code"] for e in errors}),
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, help="Path to K01Interior1029 evidence directory")
    parser.add_argument("--step", required=True, help="Step name, e.g. first-M01-H01")
    parser.add_argument("--release", required=True, help="Path to desktop release dir (e.g. normal-r34)")
    parser.add_argument("--zone", action="append", default=[], help="Expected zone ID(s); defaults to parsing --step")
    parser.add_argument("--port", default="haven")
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--client-build", default="", help="Optional path to client/build.json")
    parser.add_argument("--staged-root", default="", help="Optional path to staged client root for on-disk manifest/pak verification")
    parser.add_argument("--json-out", default="", help="Optional path to write verification JSON result")
    args = parser.parse_args(argv)

    result = verify(
        evidence_dir=Path(args.evidence),
        step=args.step,
        release_dir=Path(args.release),
        zones=args.zone or None,
        port=args.port,
        height=args.height,
        client_build=Path(args.client_build) if args.client_build else None,
        staged_root=Path(args.staged_root) if args.staged_root else None,
    )
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

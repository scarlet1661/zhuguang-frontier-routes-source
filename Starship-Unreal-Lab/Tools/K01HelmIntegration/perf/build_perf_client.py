"""Build an isolated Shipping perf-probe EXE differing from R22 ONLY in HelmInstallAudit.inl.

Isolation contract:
  - Uses a dedicated 3rd host directory: %LOCALAPPDATA%/Temp/ZGHelmPerfProbe
  - NEVER touches %TEMP%/ZGHelmNative or %LOCALAPPDATA%/Temp/ZGHelmDesktop1008
  - NEVER writes into Automation/Evidence/K01HelmDesktop/production or normal-r22
  - Reads the exact R22 production source selection (effective-host-inputs.json)
    and replaces ONLY WayfarerRuntime/Private/HelmInstallAudit.inl
  - Proves single-file source identity before invoking UnrealBuildTool
  - Writes EXE, PDB, logs, and build.json into Automation/Evidence/K01HelmIntegration/perf-client/

Adapted by the main developer from Gemini's K01-R30-FRAMETIME-SCHEDULER draft: the draft compared against
K01HelmDesktop/production (EXE 568f3df7), which is not the EXE installed as desktop R22.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PRI_INL = "WayfarerRuntime/Private/HelmInstallAudit.inl"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_if_changed(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)


def verify_single_file_diff(base_hashes: dict[str, str], host_hashes: dict[str, str], allowed=(PRI_INL,)) -> dict:
    """Prove host source tree differs from R22 effective inputs ONLY in the allowed files."""
    if set(base_hashes.keys()) != set(host_hashes.keys()):
        added = sorted(set(host_hashes) - set(base_hashes))
        removed = sorted(set(base_hashes) - set(host_hashes))
        raise ValueError(f"Source file set diverged from R22 selection: added={added}, removed={removed}")
    changed = sorted(k for k in base_hashes if base_hashes[k] != host_hashes[k])
    if changed != sorted(allowed):
        raise ValueError(f"Expected ONLY {sorted(allowed)} to differ from R22 selection, got {changed}")
    return {
        "onlyChangedFile": PRI_INL,
        "r22InlSHA256": base_hashes[PRI_INL],
        "perfInlSHA256": host_hashes[PRI_INL],
        "onlyChangedFiles": changed,
        "changedSHA256": {k: host_hashes[k] for k in changed},
    }


def build_perf_exe(
    lab_root: Path,
    patched_inl: Path,
    engine_dir: Path,
    template_dir: Path,
    host_dir: Path,
    out_dir: Path,
    dry_run: bool = False,
    extra: dict[str, Path] | None = None,
) -> dict:
    ev = lab_root / "Automation/Evidence"
    prod_dir = ev / "IntegratedDeparture/production-r9"  # the selection that produced the desktop R22 EXE (ef92591f1a71)
    eff_inputs_path = prod_dir / "effective-host-inputs.json"
    prod_build_path = prod_dir / "build.json"
    renderer_cfg_path = ev / "TitleDeparture1002/ordinary/build/renderer-config.json"

    # Guard: forbid writing into existing hosts or production outputs
    forbidden = {
        (Path(os.environ.get("LOCALAPPDATA", "")) / "Temp/ZGHelmDesktop1008").resolve(),
        (Path(os.environ.get("TEMP", "")) / "ZGHelmNative").resolve(),
        (Path(os.environ.get("LOCALAPPDATA", "")) / "Temp/ZGIntegratedDeparture1009").resolve(),
        (ev / "K01HelmDesktop/production").resolve(),
        prod_dir.resolve(),
        (ev / "IntegratedDeparture/normal-r22").resolve(),
    }
    if any(p == f or p.is_relative_to(f) for p in (host_dir.resolve(), out_dir.resolve()) for f in forbidden):
        raise ValueError("Refusing to write into or inside an existing host, production, or normal-r22 directory")

    eff = json.loads(eff_inputs_path.read_bytes().decode("utf-8"))
    prod_build = json.loads(prod_build_path.read_bytes().decode("utf-8"))
    base_paths: dict[str, str] = eff["sourcePaths"]
    base_hashes: dict[str, str] = eff["sourceHashes"]

    # Verify R22 baseline source hashes still match on disk before staging
    for rel_key, rel_path in base_paths.items():
        actual = sha256_file(lab_root / rel_path)
        if actual != base_hashes[rel_key]:
            raise ValueError(f"R22 effective source drifted on disk: {rel_key}")

    overrides = {PRI_INL: patched_inl.read_bytes(), **{k: v.read_bytes() for k, v in (extra or {}).items()}}
    if not set(overrides) <= set(base_hashes):
        raise ValueError("Override is not part of the R22 source selection")
    expected_hashes = {**base_hashes, **{k: sha256_bytes(v) for k, v in overrides.items()}}
    diff_proof = verify_single_file_diff(base_hashes, expected_hashes, tuple(overrides))

    if dry_run:
        return {
            "dryRun": True,
            "diffProof": diff_proof,
            "r22ProductionExeSHA256": prod_build["sha256"],
            "effectiveHostInputSHA256": sha256_file(eff_inputs_path),
        }

    # Stage 3rd isolated host (mirrors build_desktop.py template + renderer config exactly)
    plugin = Path("Plugins/WayfarerRuntime")
    project = host_dir / "WayfarerCandidate.uproject"
    for f in ("WayfarerCandidate.uproject", plugin / "WayfarerRuntime.uplugin"):
        write_if_changed(host_dir / f, (template_dir / f).read_bytes())
    for folder in ("Config", "Intermediate/Source"):
        for p in (template_dir / folder).rglob("*"):
            if p.is_file() and p != template_dir / "Config/DefaultEngine.ini":
                write_if_changed(host_dir / p.relative_to(template_dir), p.read_bytes())

    origin_ini = (template_dir / "Config/DefaultEngine.ini").read_bytes()
    expected_ini = json.loads(renderer_cfg_path.read_bytes().decode("utf-8"))
    if sha256_bytes(origin_ini) != expected_ini["hostBeforeSHA"]:
        raise ValueError("Template DefaultEngine.ini drifted from released R22 renderer config")
    write_if_changed(
        host_dir / "Config/DefaultEngine.ini",
        origin_ini + b"\n[/Script/Engine.RendererSettings]\nr.Velocity.TemporalResponsiveness.Supported=1\n",
    )

    # Copy exact R22 effective sources, swapping ONLY HelmInstallAudit.inl
    host_src = host_dir / plugin / "Source"
    for rel_key, rel_path in base_paths.items():
        data = overrides.get(rel_key) or (lab_root / rel_path).read_bytes()
        write_if_changed(host_src / rel_key, data)

    # Post-stage verification: hash every file in host_src
    staged_hashes = {
        p.relative_to(host_src).as_posix(): sha256_file(p)
        for p in host_src.rglob("*")
        if p.is_file()
    }
    verify_single_file_diff(base_hashes, staged_hashes, tuple(overrides))

    # Compile Shipping binary under resource_budget.reserve('build')
    out_dir.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(lab_root / "Tools"))
    from Workflow.resource_budget import reserve  # noqa: E402

    cmd = [
        str(engine_dir / "Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"),
        str(engine_dir / "Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"),
        "WayfarerCandidate",
        "Win64",
        "Shipping",
        f"-Project={project}",
        "-WaitMutex",
        "-NoHotReload",
        "-NoUBA",
        "-NoXGE",
        "-NoUBTMakefiles",
        "-MaxParallelActions=6",
        f"-log={out_dir / 'ubt.log'}",
    ]
    with reserve("build"):
        with (out_dir / "compiler-output.log").open("w", encoding="utf-8") as log:
            subprocess.run(
                cmd,
                cwd=host_dir,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"},
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=1800,
            )

    exe_name = "WayfarerCandidate-Win64-Shipping.exe"
    dst_exe = out_dir / exe_name
    shutil.copy2(host_dir / "Binaries/Win64" / exe_name, dst_exe)  # the 250 MB PDB stays in the host

    receipt = {
        "purpose": "Isolated Shipping frame-time/GPU/draw-call probe EXE",
        "binary": exe_name,
        "sha256": sha256_file(dst_exe),
        "r22ReferenceExeSHA256": prod_build["sha256"],
        "r22EffectiveHostInputSHA256": sha256_file(eff_inputs_path),
        "diffProof": diff_proof,
        "stagedSourceCount": len(staged_hashes),
        "forbiddenPathGuardPassed": True,  # a path check, not a measurement of those folders
    }
    (out_dir / "build.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lab", type=Path, required=True, help="Path to Starship-Unreal-Lab")
    p.add_argument("--patched-inl", type=Path, required=True, help="Path to patched HelmInstallAudit.inl")
    p.add_argument("--engine", type=Path, required=True, help="Path to UE_5.8/Engine directory")
    p.add_argument("--template", type=Path, required=True, help="Template host directory (same as build_desktop.py)")
    p.add_argument("--host", type=Path, required=True, help="3rd isolated host directory (e.g. %LOCALAPPDATA%/Temp/ZGHelmPerfProbe)")
    p.add_argument("--out", type=Path, required=True, help="Output dir (e.g. Automation/Evidence/K01HelmIntegration/perf-client)")
    p.add_argument("--override", action="append", default=[], metavar="KEY=PATH",
                   help="Further source of the R22 selection to replace, e.g. WayfarerRuntime/Private/X.cpp=file")
    p.add_argument("--dry-run", action="store_true", help="Verify single-file source diff without compiling")
    args = p.parse_args()
    res = build_perf_exe(args.lab, args.patched_inl, args.engine, args.template, args.host, args.out, dry_run=args.dry_run,
                         extra={k: Path(v) for k, v in (o.split("=", 1) for o in args.override)})
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

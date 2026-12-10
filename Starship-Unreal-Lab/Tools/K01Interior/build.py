"""Build only the isolated interior client from the recorded production input set."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
PERF = LAB / "Tools/K01HelmIntegration/perf"
OUT = LAB / "Automation/Evidence/K01Interior1029"
TEMP = Path(os.environ["LOCALAPPDATA"]) / "Temp"
sys.path.insert(0, str(PERF))
from build_perf_client import build_perf_exe

if __name__ == "__main__":
    source = HERE / "runtime"
    result = build_perf_exe(
        LAB, source / "HelmInstallAudit.inl", Path("C:/Program Files/Epic Games/UE_5.8/Engine"),
        TEMP / "WayfarerPackaging/20261031-182805-0c5b8b53",
        TEMP / "ZGHelmPerfProbe", OUT / "client",
        dry_run="--check" in sys.argv,
        extra={
            "WayfarerRuntime/Public/WayfarerCabinPresentation.h": source / "WayfarerCabinPresentation.h",
            "WayfarerRuntime/Private/WayfarerKestrelHelm.cpp": source / "WayfarerKestrelHelm.cpp",
            "WayfarerRuntime/Private/WayfarerCargoPresentation.cpp": PERF / "WayfarerCargoPresentation.nofloat.cpp",
            "WayfarerRuntime/Private/WayfarerLighting.cpp": source / "WayfarerLighting.cpp",
        })
    print(result["diffProof"]["onlyChangedFiles"], result.get("sha256"))

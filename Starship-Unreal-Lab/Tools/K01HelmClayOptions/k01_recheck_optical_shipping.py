"""Verify Gemini's rebuilt optical baseline without writing into the submitted package."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

author=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
quick_fit = len(sys.argv) == 4 and sys.argv[3] == "--quick-fit"
runner = "run_flightdeck_shipping.py" if quick_fit else "run_prod_finish_shipping.py"
spec=importlib.util.spec_from_file_location("gemini_k01_capture",author/runner)
tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)
tool.ROOT=out
tool.SHIP_CLONE=out/"staging"/"Windows"
tool.CAPTURES_DIR=out/"captures"
if tool.SHIP_CLONE.exists() and not (tool.SHIP_CLONE/"WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe").is_file():
    raise RuntimeError("Incomplete local clone; inspect before resuming")
if not tool.SHIP_CLONE.resolve().is_relative_to(out):
    raise ValueError("Clone target outside review directory")
original_run=subprocess.run
def hidden_run(cmd,*args,**kwargs):
    if os.name=="nt":
        kwargs["creationflags"]=kwargs.get("creationflags",0)|subprocess.CREATE_NO_WINDOW
    return original_run(cmd,*args,**kwargs)
tool.subprocess.run=hidden_run
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Workflow"))
from resource_budget import acceptance_session

def wait_for_unrelated_clients(max_wait_sec=300):
    # acceptance_session already parked the approved artist's Blender at an
    # image boundary. TraceServer merely collects traces and never renders.
    query="""Get-CimInstance Win32_Process -Filter "Name='blender.exe' OR Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe' OR Name='WayfarerCandidate-Win64-Shipping.exe'" -ErrorAction Stop |
    Where-Object { -not ($_.Name -eq 'blender.exe' -and $_.CommandLine -match 'Tools[\\\\/]Workflow[\\\\/]blender_frame_boundary[.]py') } | Select-Object -ExpandProperty Name"""
    until=time.monotonic()+max_wait_sec
    while True:
        scan=hidden_run(["powershell","-NoProfile","-Command",query],capture_output=True,text=True,check=True)
        if not scan.stdout.strip():return
        if time.monotonic()>=until:raise TimeoutError("Working render or engine still active: "+scan.stdout.strip())
        time.sleep(3)
tool.check_gpu_idle=wait_for_unrelated_clients
exe,meta=tool.stage_clone()
if not exe.is_relative_to(out) or meta["private_shipping_exe_sha256"]!=tool.sha256_file(exe):
    raise ValueError("Isolated executable differs from submitted binary")
fixture_roots=tool.SHIP_CLONE/"WayfarerCandidate/Automation/Verification"
# The author's runner removes only the random fixture it creates each time.
if not fixture_roots.resolve().is_relative_to(out):
    raise ValueError("Unexpected fixture location")
report={"ticket":"ZG-ART-K01-PRODUCTION-MATERIAL-CLIENT","testedRevision":"prior optical foundation, recompiled centre occlusion fix","nativeLineCockpitInstalled":False,"privateExeSHA256":meta["private_shipping_exe_sha256"],"runs":[]}
if quick_fit:
    report.update(ticket="ZG-ART-K01-FLIGHTDECK-OPERATING-CLIENT",testedRevision="line cockpit in K01 at its original seat",nativeLineCockpitInstalled=True)
with acceptance_session():
    for height in ((720,) if quick_fit else (720,1080)):
        run=tool.run_resolution(exe,height)
        report["runs"].append(run)
        report_name = "trial.json" if quick_fit else "pass2.json"
        (out/report_name).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
        print(height,run["exit_code"],run["phase_108_passed"],run["loaded_meshes"],len(run["pngs"]),flush=True)
        verified = run["mounted"] and len(run["pngs"]) == 5 if quick_fit else run["two_operable_states_verified"]
        if run["exit_code"] or not run["phase_108_passed"] or run["personal_save_accessed"] or not verified:
            raise RuntimeError("Inspect the recorded isolated pass before retry")

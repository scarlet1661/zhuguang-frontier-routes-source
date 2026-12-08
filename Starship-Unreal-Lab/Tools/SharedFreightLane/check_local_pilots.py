"""Start the shipped two-pilot launcher with two offscreen Shipping clients and disposable saves."""
from contextlib import ExitStack
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch
import zipfile

from build import LAB, OUT, runtime


def check(stage=None,evidence=None):
    evidence = evidence or OUT / "local-pilots"
    evidence.mkdir(parents=True,exist_ok=True)
    runtime.prepare()
    with runtime.background_scope(evidence, task="Local two-pilot Shipping startup"), runtime.acceptance_session(), runtime.reserve("texture"), ExitStack() as stack:
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="Two Pilots QA ", dir=LAB / "Builds")))
        if stage is None:
            with zipfile.ZipFile(OUT / "LAN/Wayfarer-Freight-LAN.zip") as kit:
                kit.extractall(root)
        else:
            base=Path(stage["root"])
            for key in stage["hashes"]:
                item=Path(key)
                assert not item.is_absolute() and not {"..","saved","playerdata","userdata"} & {s.lower() for s in item.parts}
                if len(item.parts)>1 and item.suffix.lower()!=".pdb":
                    runtime.exact_link(base/item,root/item)
        sys.path.insert(0, str(root / "server"))
        spec = importlib.util.spec_from_file_location("packaged_local_pilots", root / "server/local_pilots.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        shipping = root / "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
        binary_hash = runtime.digest(shipping)
        expected=stage["hashes"][shipping.relative_to(root).as_posix()] if stage is not None else json.loads((OUT / "isolated.json").read_bytes())["sha256"]
        assert binary_hash == expected
        clients, requests, errors = [], [], []
        pilot_profiles=[]
        actual_popen = subprocess.Popen
        launched = threading.Event()
        def offscreen(command, **kwargs):
            if stage is not None:
                profile=profiles[len(clients)]
                assert " -WayfarerDesktopProfile " in command and f'-UserDir="{profile}"' in command
                pilot_profiles.append(profile.relative_to(root).as_posix())
            proc = actual_popen(command + " -RenderOffScreen -unattended -nosplash -nosound -NoAudio -NoCrashDialog",
                                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS, **kwargs)
            clients.append(proc)
            if len(clients) == 2:
                launched.set()
            return proc
        def record(request, code="-", size="-"):
            requests.append((request.path, code, request.client_address))
        def start():
            try:
                launcher.run(root)
            except BaseException as exc:
                errors.append(str(exc))
                launched.set()
        profiles = [root / "LocalPilots" / p for p in ("Pilot-A", "Pilot-B")]
        def evidence_files():
            return [[p.relative_to(profile).as_posix() for p in profile.rglob("*") if p.is_file()] for profile in profiles]
        with patch.object(launcher.subprocess, "Popen", offscreen), patch.object(launcher.LocalRequests, "log_request", record):
            thread = threading.Thread(target=start, daemon=True)
            thread.start()
            try:
                if not launched.wait(20) or errors:
                    raise RuntimeError(("client startup", errors))
                try:
                    launcher.run(root)
                except OSError as exc:
                    if exc.winerror != 10048:
                        raise
                else:
                    raise AssertionError("a second host could claim the active profiles")
                deadline = time.monotonic() + 100
                while True:
                    boots = {addr for path, code, addr in requests if path == "/v1/bootstrap" and code == 200}
                    files = evidence_files()
                    if len(boots) >= 2 and all(files):
                        break
                    if any(p.poll() is not None for p in clients) or time.monotonic() > deadline:
                        raise RuntimeError(("Shipping startup", [p.poll() for p in clients], requests, files))
                    time.sleep(.25)
                receipt = dict(exeSha256=binary_hash, physicalComputers=1, shippingClients=len(clients),
                               offscreen=True, packageAudit=False, distinctBootstrapConnections=len(boots),
                               profileFiles=dict(zip(("Pilot-A", "Pilot-B"), files)), duplicateHostRefused=True)
                if stage is not None:
                    receipt["ordinaryProfileDirectories"]=pilot_profiles
            finally:
                for p in clients:
                    if p.poll() is None:
                        p.terminate()
                thread.join(25)
                if thread.is_alive() or errors:
                    raise RuntimeError(("host shutdown", errors))
        # Both clients have gone. The production launcher must have released its port.
        with launcher.LocalHost(("127.0.0.1", 18746), launcher.LocalRequests):
            receipt["releasedPortAfterBothClientsClosed"] = True
        runtime.write(evidence / "startup.json", receipt)
        print(json.dumps(receipt, ensure_ascii=False), flush=True)
        return receipt


if __name__ == "__main__":
    check()

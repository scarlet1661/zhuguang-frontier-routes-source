"""Read the player list and external GPU counters. This module never launches a client."""
import datetime,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
from package import OUT,LAB,guard,write

def measure():
    status=dict(approvedForCapture=False,players=[],samples=[],continuousIdleSeconds=0,limits={"externalPercent":15,"seconds":20})
    meter=guard.GpuLoad()
    try:
        started=time.monotonic()
        idle_since=None
        while time.monotonic()-started<75:
            guard.require_no_authorization(guard.processes(),OUT/"gate-authorization.json")
            status["players"]=guard.player_activity(guard.processes())
            sample=meter.sample()
            status["samples"].append(sample)
            if status["players"] or (LAB/"Automation/stop-shipping-acceptance").exists():
                status["reason"]="player_or_stop";break
            if sample["externalBusyPercent"]<=15:
                now=time.monotonic()
                if idle_since is None:idle_since=now
                status["continuousIdleSeconds"]=now-idle_since
                if status["continuousIdleSeconds"]>=20:
                    status.update(approvedForCapture=True,reason="idle");break
            else:
                idle_since=None;status["continuousIdleSeconds"]=0
            time.sleep(1)
        else:status["reason"]="busy_gpu"
    finally:
        meter.close()
        status["at"]=datetime.datetime.now().astimezone().isoformat()
        write(OUT/"gpu-gate.json",status)
    return status["approvedForCapture"]

if __name__=="__main__":print("GPU capture eligible" if measure() else "Deferred; measurement only.")

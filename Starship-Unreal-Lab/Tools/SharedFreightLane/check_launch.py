"""Exercise the portable host and the exact HTTP preflight used by the Windows join launcher."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib import request
import zipfile

def check(kit,ip):
    with TemporaryDirectory() as tmp,zipfile.ZipFile(kit) as z:
        root=Path(tmp)
        for name in ("server/entry_gateway.py","server/freight_lane.py","server/freight_receipts.py",
                     "server/lane_order_api.py","server/host.py","LAN-Join.cmd"):
            z.extract(name,root)
        with subprocess.Popen([sys.executable,"-u","server/host.py"],cwd=root,stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                proc.stdin.write((ip+"\n").encode("ascii"));proc.stdin.flush()
                opener=request.build_opener(request.ProxyHandler({}))
                for _ in range(30):
                    if proc.poll() is not None:raise RuntimeError(proc.stdout.read())
                    try:
                        with opener.open(f"http://{ip}:18746/v1/bootstrap",timeout=.4) as reply:
                            boot=json.load(reply);break
                    except OSError:time.sleep(.1)
                else:raise TimeoutError(ip)
                # Run through the same PowerShell statements (including network/version checks);
                # stop before starting a visible interactive game window in this unattended check.
                line=z.read("LAN-Join.cmd").decode("ascii").split(' -Command "',1)[1].split("; $user=",1)[0]
                line=line.replace("(Read-Host 'Host LAN IPv4').Trim()",repr(ip))
                subprocess.run(["powershell.exe","-NoProfile","-Command",line],creationflags=subprocess.CREATE_NO_WINDOW,check=True)
                assert boot["laneProtocol"]==boot["freightReceiptProtocol"]==1
                print(json.dumps({"gateway":boot,"address":ip,"port":18746,"windowsJoinPreflight":True}))
            finally:
                proc.terminate();proc.wait(timeout=10)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("kit",type=Path);p.add_argument("ip");args=p.parse_args();check(args.kit,args.ip)

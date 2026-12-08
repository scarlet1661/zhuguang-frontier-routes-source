"""Exercise only the development loopback gateway in a disposable Shipping client."""
import ctypes
import socket
import struct
import threading
import time
import uuid
import os
import tempfile
import shutil
import subprocess
from http.server import ThreadingHTTPServer
from pathlib import Path
from review import LAB, OUT, SEED, r
import sys
sys.path.insert(0,str(LAB/'Server'))
from entry_gateway import EntryHandler


def remote_is_gateway(guard,pid,port):
    # The project observer already checks the four TCP/UDP tables. For this one
    # local run also match the remote address and port of every owned TCPv4 row.
    rows=guard.endpoints(pid)
    if any(x['protocol']!='tcp' or x['ipv']!=4 for x in rows):
        return False
    size=guard.W.DWORD()
    read=guard.ip.GetExtendedTcpTable
    rc=read(None,ctypes.byref(size),False,2,5,0)
    for _ in range(4):
        buf=ctypes.create_string_buffer(max(size.value,4))
        rc=read(buf,ctypes.byref(size),False,2,5,0)
        if rc!=122:break
    if rc!=0:raise OSError(rc)
    data=buf.raw
    for i in range(struct.unpack_from('<I',data)[0]):
        row=data[4+24*i:4+24*(i+1)]
        if struct.unpack_from('<I',row,20)[0]!=pid:continue
        if (row[4:8]!=socket.inet_aton('127.0.0.1') or row[12:16]!=row[4:8]
            or struct.unpack_from('>H',row,16)[0]!=port):return False
    return True


def check():
    requests=[]
    class Observed(EntryHandler):
        def log_message(self,*_):pass
        def do_GET(self):
            requests.append((self.client_address[0],self.path))
            super().do_GET()
    spec=r.load(OUT/'isolated.json')
    root=Path(spec['root']); rel=Path(spec['exe']).relative_to(root)
    destination=OUT/'shipping/gateway'
    destination.mkdir(exist_ok=True,parents=True)
    with ThreadingHTTPServer(('127.0.0.1',0),Observed) as service:
        port=service.server_port
        t=threading.Thread(target=service.serve_forever,kwargs={'poll_interval':.1},daemon=True);t.start()
        try:
            with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='QA-EntryGateway-') as temporary:
                staging=Path(temporary)
                for name in spec['hashes']:
                    path=Path(name)
                    assert not path.is_absolute() and '..' not in path.parts and not any(x.lower() in ('saved','playerdata','userdata') for x in path.parts)
                    if len(path.parts)>1 and path.suffix!='.pdb':r.exact_link(root/path,staging/path)
                ident=uuid.uuid4().hex
                fixture=staging/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
                user=fixture/'UserData'
                (user/'Saved/Config/Windows').mkdir(parents=True)
                shutil.copyfile(SEED,fixture/'view-checkpoint.json')
                args=[str(staging/rel),'-WayfarerPackageAudit','-WayfarerAuditPhase=69','-WayfarerAuditId='+ident,
                      '-UserDir='+str(user),'-RenderOffScreen','-unattended','-windowed','-ForceRes','-ResX=1280','-ResY=720',
                      '-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver',
                      '-WayfarerViewRead','-WayfarerViewSeat','-WayfarerViewSpace','-WayfarerEntryProbe',f'-WayfarerGatewayPort={port}']
                guard=r.game.guard.guard
                assert guard.normal_token(guard.kernel.GetCurrentProcess())
                with r.background_scope(destination,task='Probe local gateway from Shipping'),r.acceptance_session(),r.reserve('texture'):
                    with (destination/'client.log').open('wb') as log:
                        p=subprocess.Popen(args,cwd=staging,stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                        try:
                            end=time.monotonic()+130
                            while p.poll() is None:
                                assert time.monotonic()<end and not (LAB/'Automation/stop-shipping-acceptance').exists()
                                assert guard.normal_token(guard.W.HANDLE(int(p._handle))) and not guard.windows(p.pid)
                                assert remote_is_gateway(guard,p.pid,port)
                                guard.require_no_authorization(guard.processes(),destination/'authorization.json',p.pid)
                                time.sleep(.16)
                        finally:
                            if p.poll() is None:p.kill();p.wait()
                assert p.returncode==0
                shutil.copyfile(fixture/'phase-69.json',destination/'phase-69.json')
                record=r.load(destination/'phase-69.json')
                assert record['passed'] and record['actualPackagedClient'] and record['presentationMetrics']['gateway']=='ready',record
                assert requests==[('127.0.0.1','/v1/bootstrap')],requests
                r.write(destination/'receipt.json',dict(binary=r.digest(root/rel),http=200,requests=requests,metrics=record['presentationMetrics']))
        finally:
            service.shutdown();t.join()


if __name__=='__main__':
    r.prepare()
    check()


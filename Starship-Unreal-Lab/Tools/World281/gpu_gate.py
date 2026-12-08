import time
from verify import OUT,LAB,G,W
meter=G.GpuLoad();samples=[];idle=None;start=time.monotonic();allowed=False;players=[]
try:
    while time.monotonic()-start<30:
        ps=G.processes();players=G.player_activity(ps)
        # Normal standalone programs also count as player activity.
        players += [dict(pid=p,name=n) for p,n in ps.items() if n in ('wayfarer.exe','wayfarer-win64-shipping.exe','wayfarerlab-win64-shipping.exe','逐光.exe')]
        s=meter.sample();samples.append(s);G.require_no_authorization(ps,OUT/'gpu-authorization.json')
        if players or (LAB/'Automation/stop-shipping-acceptance').exists():break
        now=time.monotonic()
        if s['externalBusyPercent']<=15:
            if idle is None:idle=now
            if now-idle>=20:allowed=True;break
        else:idle=None
        time.sleep(1)
finally:
    meter.close();r=dict(approved=allowed,players=players,samples=samples,requiredIdleSeconds=20);W(OUT/'gpu-gate.json',r)
    print(dict(approved=allowed,players=players,externalBusyPercent=samples[-1]['externalBusyPercent'] if samples else None))

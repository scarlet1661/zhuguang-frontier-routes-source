"""Explore real UI in one offscreen observation build. No window or device automation."""
from rig import *
def run(version,tag,profile,height='720',hz='4'):
    with Cockpit(version,tag,profile,int(height),int(hz)) as c:
        n=0
        def post(ok):
            tmp=c.target/'reply.tmp'
            store(tmp,dict(index=n,result=ok,time=now(),current=c.latest))
            for attempt in range(8):
                try:tmp.replace(c.target/'reply.json');break
                except PermissionError:
                    if attempt==7:raise
                    time.sleep(.01)
        post('ready')
        while True:
            req=c.target/'ask.json'
            while not req.exists():
                c.check()
                time.sleep(.04)
            actions=load(req);req.unlink()
            n+=1
            try:
                for a in actions:
                    if isinstance(a,(float,int)):time.sleep(a)
                    elif isinstance(a,list):
                        if a[0]=='hold':
                            c.action('down',a[1])
                            try:time.sleep(a[2])
                            finally:c.action('up',a[1])
                        elif a[0]=='turn':c.action('look',x=a[1],y=a[2])
                        elif a[0]=='wait':c.wait(lambda s:s[a[1]]==a[2],a[3],a[1])
                        elif a[0]=='click':c.click(a[1])
                        elif a[0]=='snap':c.image(a[1],c.latest['time']+.05)
                        else:raise ValueError(a)
                    elif a=='quit':post('exit');return
                    elif a=='state':c.action('state')
                    elif a=='hangar':c.action('state','hangar')
                    else:c.key(a)
                time.sleep(.15)
                post('ok')
            except Exception as err:post(str(err)[:420])
if __name__=='__main__':run(*sys.argv[1:])

"""One isolated client. A synthetic controller only. Never talks to the running player or the OS input stack."""
from isolate import *
import mmap, struct, time, importlib, subprocess, uuid, contextlib, re, threading, traceback
from collections import deque
import numpy as np
from PIL import Image
sys.path.insert(0,str(LAB/'Tools'))
from World277.owned import Owned
from Workflow.resource_budget import reserve,acceptance_session
guard=importlib.import_module('Verify-ShippingRuntime')
BLOCK=LAB/'Automation/stop-shipping-acceptance'
VFR=9
AFR=192
PCM=65536
START=1<<20
VID=START+AFR*PCM
PIX=1920*1080*4
def capture_layout(build):
    count=build.get('videoSlots',VFR)
    if not build['observer'] or count not in (9,48):raise ValueError('unexpected capture layout')
    return count,VID+count*(PIX+64)
S=struct.Struct('<IIII d')
def ident(v):
    if not re.fullmatch('[a-z0-9-]{1,48}',v):raise ValueError(v)
    return v
def read_u(b,at):return struct.unpack_from('<I',b,at)[0]
def put(b,at,v):struct.pack_into('<I',b,at,v)
def now():return time.perf_counter()
def new(run,profile):
    target=OUT/'tests'/ident(run)
    user=OUT/'profiles'/ident(profile)
    for path in (target,user):
        if path!=path.resolve():raise ValueError('Must be an isolation directory')
    target.mkdir(exist_ok=False,parents=True)
    user.mkdir(exist_ok=True,parents=True)
    return target,user
def paths(v):
    root=OUT/(ident(v)+'-fixture')
    manifest=load(root/'build.json')
    exe=root/manifest['binary']
    assert digest(exe)==manifest['sha256']
    return root,exe
def video_pixels(data,w,h,fmt):
    buf=np.frombuffer(data,dtype=np.uint8).reshape(h,w,4)
    if fmt==1:return buf
    if fmt==3:return buf[:,:,[2,1,0,3]]
    if fmt==2:
        vals=buf.view('<u4').reshape(h,w)
        dst=np.empty_like(buf)
        for i,bits in enumerate((22,12,2)):dst[:,:,i]=vals>>bits
        dst[:,:,3]=255
        return dst
    raise ValueError(fmt)
@contextlib.contextmanager
def instance(v,look=''):
    _,binary=paths(v)
    from crossing import iteration
    if iteration(v)>=170:
        import runtime59
        with runtime59.instance(v,binary,look)as pair:yield pair
        return
    ref=load(OUT/'H86-private.json')
    # Explicit read-only content selection. Scratch tree contains no old executable, save or log.
    with TemporaryDirectory(prefix='run-',dir=OUT) as folder:
        root=Path(folder)
        from return_light import relight,KEY
        changed={}
        for key,h in ref['hashes'].items():
            if key==EXE or key.endswith('.pdb') or not key.startswith(('Engine/','WayfarerCandidate/')):continue
            (root/key).parent.mkdir(exist_ok=True,parents=True)
            if key==KEY and look:
                assert digest(ROOT/key)==h
                with (root/key).open('xb') as out:out.write(relight(ROOT,look))
                changed[key]=digest(root/key)
            elif not key.startswith(('Engine/','WayfarerCandidate/Content/')):shutil.copyfile(ROOT/key,root/key)
            else:os.link(ROOT/key,root/key)
        (root/EXE).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(binary,root/EXE)
        hashes={**ref['mounted'],**changed,EXE:digest(binary)}
        import district
        for key,(src,h) in district.additions(v).items():
            assert key not in ref['hashes']
            os.link(src,root/key)
            hashes[key]=h
        verify(root,hashes)
        try:yield root,hashes
        finally:verify(root,hashes)
class Cockpit:
    def __init__(self,v,run,profile,height=720,hz=2,live=False,perf=False,timeout=2100,look=None,*,width=None):
        self.look=look if look is not None else load(paths(v)[0]/'inputs.json').get('returnLight','')
        self.width=height*16//9 if width is None else width
        self.frame_bytes=PIX
        if width is not None:
            match=re.fullmatch(r'crossing([0-9]{3,4})',v)
            if (not match or int(match[1])<399 or type(width) is not int or
                    type(height) is not int or not 400<=width<=2560 or not 200<=height<=1080):
                raise ValueError('unsupported capture dimensions')
            if width>1920:self.frame_bytes=2560*1080*4
        self.target,self.user=new(run,profile)
        self.version=v
        self.height=height
        self.fps=hz
        self.timeout=timeout
        self.start=now()
        self.perf=perf
        self.live=live
        self.vcap,cap_bytes=capture_layout(load(paths(v)[0]/'inputs.json'))
        cap_bytes+=self.vcap*(self.frame_bytes-PIX)
        self.vm=mmap.mmap(-1,cap_bytes,tagname=(u:='{'+str(uuid.uuid4()).upper()+'}'))
        self.uid=u
        put(self.vm,0,0x4B303146);put(self.vm,36,hz);put(self.vm,76,int(perf))
        self.cont=contextlib.ExitStack()
        self.observed=0
        self.lastFrame=(0.,0,0,0,0,b'')
        self.pcmFrames=0
        self.deferred={}
        self.pcmBlocks=0
        self.vskip=0
        self.ask=0
        self.lastStatus=0
        self.latest={}
        self.timeline=[]
        self.liveLabel={}
        self.metrics=[]
        self.statePackets={}
        self.ever={}
        self.guardCount=0
        self.stamps=[]
        self.channels=self.rate=None
        self.wav=None
        self.audioPeak=0.
        self.audioMaxGap=0.
        self.sync=False
        self.encoder=None
        self.pid=0
        self.exception=None
        self.forcedStop=False
        self.checking=True
        self.listener=None
        self.queue=deque()
        self.stop=threading.Event()
    def guard_loop(self):
        try:
            while not self.stop.is_set():
                if BLOCK.exists() or now()-self.start>self.timeout:raise RuntimeError('Stop or timeout')
                guard.processes()
                self.owned.discover(guard._last_process_metadata)
                for pid,(handle,_) in self.owned.active().items():
                    if guard.windows(pid) or not guard.normal_token(handle):
                        raise RuntimeError(f'Visible window or elevated child {pid}')
                self.guardCount+=1
                self.stop.wait(.35)
        except BaseException:
            self.exception=traceback.format_exc()
            self.forcedStop=True;self.owned.stop()
    def launch(self):
        if not __debug__ or BLOCK.exists() or not guard.normal_token(guard.kernel.GetCurrentProcess()):raise RuntimeError('Need ordinary background token')
        self.cont.enter_context(acceptance_session())
        self.cont.enter_context(reserve('cook'))
        root,hashes=self.cont.enter_context(instance(self.version,self.look))
        self.startedWith=hashes
        args=[str(root/EXE),'-NoEpicPortal','-UserDir='+str(self.user),'-WayfarerDesktopProfile',
            '-RenderOffScreen','-windowed','-ForceRes','-ResX='+str(self.width),'-ResY='+str(self.height),
            '-unattended','-nosplash','-NoCrashDialog','-notraceserver','-FirstHaulTest='+self.uid]
        if getattr(self,'stern_pose401',False):
            if self.version not in ('crossing401','crossing402') or self.joint_port is not None:
                raise ValueError('local T0023 observer only')
            args.append('-FirstHaulStern401')
        if self.frame_bytes!=PIX:args.append('-FirstHaulWide')
        if self.version in ('orbit66','orbit67'):
            if self.dock_profile not in (0,1,2,3):raise ValueError('dock study profile')
            args.append('-DockStudy='+str(self.dock_profile))
        d=load(paths(self.version)[0]/'inputs.json')
        self.settings=dict(host=root.name,exe=hashes[EXE],programme=d['gameSourceHash'],mounts=hashes,
            args=[s for s in args[1:] if not s.startswith('-FirstHaulTest')],user=str(self.user),
            existing=[p.name for p in self.user.rglob('campaign-unreal*.json')],screenCaptured=False,osInput=False)
        store(self.target/'start.json',self.settings)
        self.start=now()
        self.p=subprocess.Popen(args,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL)
        self.pid=self.p.pid;self.owned=Owned(self.pid)
        self.guardian=threading.Thread(target=self.guard_loop,daemon=True);self.guardian.start()
        self.listener=threading.Thread(target=self.monitor,daemon=True);self.listener.start()
        try:
            self.wait(lambda a:bool(a),150,'first playable frame')
            if 'startupFailure' in self.latest:
                raise RuntimeError('Startup rejected: '+self.latest['startupFailure'])
        except (TimeoutError,RuntimeError):
            # Startup-error Slate is displayed before gameplay instrumentation
            # attaches. Keep its last game buffer, never a desktop capture.
            if 'startupFailure' in self.latest:
                self.forcedStop=True;self.owned.stop()
            if self.fps and self.lastFrame[1]>0 and not self.latest:
                self.save_frame('boot-failure',self.lastFrame)
            raise
        return self
    def check(self):
        if self.exception:raise RuntimeError(self.exception)
        if self.p.poll() is not None:raise RuntimeError(f'game exit {self.p.returncode}')
    def wait(self,pred,timeout=30,reason='wait for game'):
        til=now()+timeout
        while now()<til:
            s=self.latest
            if pred(s):return s
            self.check()
            time.sleep(.009)
        raise TimeoutError((reason,self.latest.get('stage'),self.latest.get('ack'),self.vm[:80].hex()))
    def action(self,op,value='',**more):
        self.check()
        self.ask+=1
        raw=json.dumps(dict(op=op,value=value,**more),ensure_ascii=False,separators=(',',':')).encode()
        if len(raw)>14000:raise ValueError('command')
        self.vm[1024:1024+len(raw)]=raw;put(self.vm,20,len(raw));put(self.vm,16,self.ask)
        til=now()+8
        while now()<til:
            if self.ask in self.statePackets:
                s=self.statePackets.pop(self.ask)
                self.timeline.append(dict(time=s['time'],op=op,value=value,ack=s['ack'],**more))
                if op=='state':self.deferred['state-%03d.json'%self.ask]=s
                if s['ack']!=op:raise ValueError((op,value,s['ack']))
                return s
            self.check()
            if op=='exit' and read_u(self.vm,68)==self.ask:return {}
            time.sleep(.004)
        raise TimeoutError((op,self.ask,read_u(self.vm,72)))
    def click(self,label):
        b,=[w for w in self.latest['menu'] if w['on'] and w['text']==label]
        return self.action('click',label,index=b['i'])
    def key(self,k):return self.action('key',k)
    def image(self,name,after=0.):
        if not self.fps:raise ValueError('no recording')
        self.wait(lambda _:self.lastFrame[0]>after,30,'waiting for a frame')
        return self.save_frame(name,self.lastFrame)
    def save_frame(self,name,frame):
        t,seq,w,h,f,data=frame
        path=self.target/(ident(name)+'.png')
        Image.fromarray(video_pixels(data,w,h,f)[:,:,2::-1]).save(path,compress_level=2)
        evt=dict(photo=name,time=t,seq=seq,hash=digest(path))
        if seq in self.liveLabel:evt['manifestTick']=self.liveLabel[seq]
        self.timeline.append(evt)
        return path
    def monitor(self):
        b=self.vm
        vFrames=aFrames=0
        try:
            while self.p.poll() is None or self.stop.is_set()==False:
                seq=read_u(b,12)
                if seq!=self.lastStatus:
                    at=16384+(seq&1)*245760
                    raw=b[at+4:at+4+read_u(b,at)]
                    if seq!=read_u(b,12):continue
                    st=json.loads(raw)
                    if st['id']>self.observed:
                        self.observed=st['id']
                        self.statePackets[st['id']]=st
                        put(b,80,st['id'])
                    self.latest=st
                    self.lastStatus=seq
                    self.metrics.append({k:v for k,v in st.items() if k not in ('data','menu','words')})
                count=read_u(b,64)
                if count-len(self.stamps)>16383:raise RuntimeError('timing ring full')
                for j in range(len(self.stamps)+1,count+1):
                    at=524288+(j%16384)*32
                    if read_u(b,at+24)!=j:raise RuntimeError('clock sequence')
                    self.stamps.append(struct.unpack_from('<ddd',b,at))
                aCount=read_u(b,8)
                if aCount-aFrames>=AFR:raise RuntimeError('mixer overrun')
                for j in range(aFrames+1,aCount+1):
                    at=START+(j%AFR)*PCM
                    tag,n,channels,rate,stamp=S.unpack_from(b,at)
                    if tag!=j or n<1 or n*4+64>PCM:raise ValueError((j,tag,n))
                    d=b[at+64:at+64+4*n]
                    if read_u(b,at)!=j:raise RuntimeError('torn sample')
                    self.on_pcm(d,channels,rate,stamp)
                    aFrames=j
                count=read_u(b,4)
                if count-vFrames>=self.vcap:self.vskip+=count-vFrames-self.vcap+1;vFrames=count-self.vcap+1
                for j in range(vFrames+1,count+1):
                    at=VID+(j%self.vcap)*(self.frame_bytes+64)
                    tag,w,h,fmt,stamp=S.unpack_from(b,at)
                    if tag!=j or not (400<=w<=self.frame_bytes//4320 and 200<=h<=1080):
                        raise RuntimeError('video overrun or invalid frame dimensions')
                    state,stored,x,flags,when=struct.unpack_from('<IifId',b,at+24)
                    frame=b[at+64:at+64+4*w*h]
                    if read_u(b,at)!=j:raise RuntimeError('torn frame')
                    if state and 0<when<=stamp:
                        self.liveLabel[j]=dict(frame=state,stock=stored,along=x,busy=bool(flags&1),
                                               freight=bool(flags&2),engaged=bool(flags&4),time=when)
                    self.lastFrame=(stamp,j,w,h,fmt,frame)
                    if self.live:self.encoder.put_frame(self.lastFrame)
                    vFrames=j
                if not self.p.poll() is None:break
                time.sleep(.003 if self.live else .006)
        except BaseException:
            self.exception=traceback.format_exc()
    def on_pcm(self,data,channels,rate,stamp):
        if self.rate is None:self.rate=rate;self.channels=channels;self.t0=stamp
        if (rate,channels)!=(self.rate,self.channels):raise ValueError('mixer format changed')
        self.pcmFrames+=len(data)//(4*channels)
        self.pcmBlocks+=1
        self.audioPeak=max(self.audioPeak,float(np.max(np.abs(np.frombuffer(data,dtype='<f4')))))
        self.t1=stamp
        if self.live:self.encoder.put_sound(data,channels,rate,stamp)
    def shutdown(self):
        closing=time.perf_counter()
        quittal=closing
        ended=None
        timed_out=False
        try:
            if self.pid and self.p.poll() is None:
                if self.latest and not self.exception and 'startupFailure' not in self.latest:
                    # Let existing readbacks drain without queueing another GPU copy
                    # on the same frame as teardown. No change to the test duration,
                    # quit command, exit code checks or timeout.
                    put(self.vm,36,0)
                    try:self.action('exit')
                    except RuntimeError:
                        if self.p.poll() is None:raise
                quittal=time.perf_counter()
                try:self.p.wait(max(0.,45.-(quittal-closing)))
                except subprocess.TimeoutExpired:
                    timed_out=True
                    if self.p.poll() is None:
                        self.forcedStop=True;self.owned.stop();self.p.wait(10)
        finally:
            if self.pid:
                if self.p.poll() is None:self.forcedStop=True;self.owned.stop();self.p.wait(15)
                ended=time.perf_counter()
                timed_out=timed_out or ended-closing>=45.
                self.stop.set()
                self.guardian.join(5)
                if self.listener:self.listener.join(10)
                self.owned.close()
                for file,record in self.deferred.items():store(self.target/file,record)
                store(self.target/'events.json',self.timeline)
                store(self.target/'samples.json',self.metrics)
                if self.stamps:np.save(self.target/'frameclock.npy',np.array(self.stamps))
                diagnostics=dict(pid=self.pid,normalWindowChecks=self.guardCount,exit=self.p.returncode,
                    closeSeconds=round(time.perf_counter()-closing,3),closeTimeout=timed_out,forcedStop=self.forcedStop,
                    signalSeconds=round(quittal-closing,3),gameExitSeconds=round(ended-quittal,3),
                    observerFinishSeconds=round(time.perf_counter()-ended,3),
                    observerStage=read_u(self.vm,32),ack=read_u(self.vm,68),requested=self.ask,
                    origin=struct.unpack_from('<d',self.vm,24)[0],videoFrames=read_u(self.vm,4),skipped=self.vskip,videoSlots=self.vcap,
                    lastLayout=[read_u(self.vm,i) for i in range(40,64,4)],mixerFrames=self.pcmFrames,
                    rate=self.rate,channels=self.channels,peak=self.audioPeak,exception=self.exception)
                self.closeReport=diagnostics
                store(self.target/'end.json',diagnostics);print(diagnostics,flush=True)
            try:
                self.cont.close()
            finally:
                self.vm.close()
                if self.encoder:self.encoder.finish()
    def __enter__(self):
        try:return self.launch()
        except BaseException:
            self.shutdown()
            raise
    def __exit__(self,t,e,b):
        self.shutdown()
        if e is not None:return
        end=self.closeReport
        if end['closeTimeout']:raise TimeoutError('game did not close naturally in 45 seconds')
        if end['forcedStop']:raise RuntimeError('forced shutdown')
        if end['ack']!=end['requested']:raise RuntimeError(('missing command acknowledgement',end['ack'],end['requested']))
        if self.exception or self.p.returncode:raise RuntimeError(self.exception or self.p.returncode)

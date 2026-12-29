"""Capture only this game's BGRA swap chain and master output. Keep the wall clock at 1x."""
from rig import *
import contextlib,queue
from native_timing import RATE, LIMIT, schedule, timing_filter, interruptions, probe, endpoints, validate
class NativeMovie:
    def __init__(self,path,hz,labels=None):
        if not 1<=hz<=60 or not float(hz).is_integer():raise ValueError('invalid capture cadence')
        self.root=path; self.hz=int(hz);self.ticks=[];self.labels=labels
        self.temp=[path/k for k in ('render.f32','native.f32','frames.mp4','pending.mp4')]
        for f in self.temp+[path/k for k in ('continuous.mp4','capture.json','capture-log.txt','clock-map.npz','levels.npy')]:
            if f.resolve()!=f or f.exists():raise FileExistsError(f)
        self.log=None
        self.audio=[];self.images=[];self.delivery=[]
        self.ff=None;self.issue=None
        self.mix=(path/'render.f32').open('xb')
        self.raw=path/'frames.mp4'
        self.encoded=path/'continuous.mp4'
        # Bound latency: a full queue is an explicit failure, never a stalled monitor.
        self.blocks=queue.Queue(72)
        self.task=threading.Thread(target=self.worker,daemon=True);self.task.start()
    def put_frame(self,f):
        if self.issue:raise RuntimeError(self.issue)
        try:self.blocks.put_nowait(f)
        except queue.Full as exc:
            self.issue='encoder queue overrun'
            raise RuntimeError(self.issue) from exc
    def put_sound(self,data,channels,rate,stamp):
        if (channels,rate)!=(2,RATE) or not len(data) or len(data)%8:raise ValueError('master format')
        self.audio.append((stamp,self.mix.tell()//8,len(data)//8))
        self.mix.write(data)
    def open(self,w,h,fmt):
        self.first=(w,h,fmt)
        src={1:'bgra',2:'x2bgr10le',3:'rgba'}[fmt]
        self.log=(self.root/'capture-log.txt').open('xb')
        self.ff=subprocess.Popen(['ffmpeg','-hide_banner','-v','warning','-nostats',
            '-f','rawvideo','-pix_fmt',src,'-s',f'{w}x{h}','-r',str(self.hz),'-i','pipe:0',
            '-filter_threads','3','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-an','-c:v','h264_nvenc','-preset','p4','-tune','hq','-rc','vbr','-cq','17','-b:v','0',
            '-bf','0','-video_track_timescale',str(self.hz*1000),'-g',str(self.hz*2),'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-f','mp4',str(self.raw)],creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,
            stderr=self.log,stdout=subprocess.DEVNULL)
    def worker(self):
        try:
            previous=None;tick=0
            while True:
                f=self.blocks.get()
                if f is None:break
                t,seq,w,h,fmt,data=f
                if self.ff is None:self.open(w,h,fmt)
                if (w,h,fmt)!=self.first:raise ValueError('Viewport changed size')
                self.images.append((t,seq))
                if previous is None:
                    previous=(t,seq,data)
                    continue
                end,nxt=schedule(self.images[0][0],tick,previous[0],t,self.hz)
                for n in range(tick,end):
                    self.ff.stdin.write(previous[2])
                    self.delivery.append(previous[:2])
                    self.ticks.append(n)
                tick=nxt
                previous=(t,seq,data)
            if previous:
                self.ff.stdin.write(previous[2])
                self.delivery.append(previous[:2])
                self.ticks.append(tick)
        except BaseException:self.issue=traceback.format_exc()
        finally:
            try:
                if self.ff:
                    try:self.ff.stdin.close()
                    finally:
                        try:self.ff.wait(30)
                        except subprocess.TimeoutExpired:
                            self.ff.kill();self.ff.wait()
                            raise
            except Exception:self.issue=traceback.format_exc()
            finally:
                if self.log:self.log.close()
    def align(self):
        # The device sends blocks in bursts. Calculate one robust anchor for each interval
        # between genuine long stalls. Leave audio samples themselves unchanged.
        points=np.array(self.audio)
        stamps,index=points[:,0],points[:,1].astype(int)
        start=self.images[0][0];limit=round(RATE*(self.ticks[-1]+1)/self.hz)
        drift=stamps-index/48000.
        cuts=[0]
        for j in np.flatnonzero(np.diff(drift)>.145)+1:
            if j-cuts[-1]<6:continue
            if np.median(drift[j:j+22])-np.median(drift[max(0,j-22):j])>.1:cuts.append(int(j))
        cuts.append(len(stamps))
        with contextlib.ExitStack() as stack:
            indata=np.memmap(self.root/'render.f32',mode='r',dtype='<f4')
            stack.callback(indata._mmap.close)
            indata=indata.reshape(-1,2)
            aligned=np.memmap(self.root/'native.f32',mode='w+',dtype='<f4',shape=(limit,2))
            stack.callback(aligned._mmap.close)
            sections=[]
            for a,b in zip(cuts,cuts[1:]):
                pos=index[a]
                count=(index[b] if b<len(index) else len(indata))-pos
                seg=drift[a:b]
                anchor=float(np.median(seg))
                target=int(pos+round((anchor-start)*48000))
                leaving=max(0,-target); end=min(count,limit-target)
                if end>leaving:aligned[target+leaving:target+end]=indata[pos+leaving:pos+end]
                sections.append(dict(anchor=anchor,errP95ms=round(float(np.percentile(abs(seg-anchor),95))*1000,3),
                                      start=target,count=int(count)))
            power=[]
            for a in range(0,limit,4800):
                pcm=aligned[a:a+4800]
                power.append([a/48000,float(abs(pcm).max()),float(np.mean(pcm[:,0]**2)),float(np.mean(pcm[:,1]**2))])
            aligned.flush()
        np.save(self.root/'levels.npy',np.array(power))
        return sections,power
    def finish(self):
        info={'accepted':False,'rate':self.hz}
        try:
            self.mix.close()
            if self.task.is_alive():self.blocks.put(None,timeout=15)
            self.task.join(60)
            if self.task.is_alive():raise TimeoutError('recorder still draining')
            if self.issue:raise RuntimeError(self.issue)
            if not self.ff or self.ff.returncode:raise RuntimeError('No recording, check capture-log.txt')
            if not self.audio or len(self.images)<2:raise RuntimeError('Incomplete game streams')
            source=np.asarray(self.images)
            pts=np.asarray(self.delivery)
            mixer=np.asarray(self.audio)
            duration=(self.ticks[-1]+1)/self.hz
            errors=np.abs(pts[:,0]-source[0,0]-np.asarray(self.ticks)/self.hz)
            clock=self.root/'frameclock.npy'
            frames=np.load(clock) if clock.exists() else np.empty((0,3))
            holes=interruptions(source,frames,self.hz)
            info.update(renderer=self.first,frames=len(pts),distinct=int(len(np.unique(pts[:,1]))),
                clockStart=source[0,0],clockEnd=source[-1,0],source=len(source),duration=duration,
                clockError95ms=round(float(np.percentile(errors,95)*1000),3),
                maxCaptureGapMs=round(float(np.diff(source[:,0]).max())*1000,3),
                sound='UE master 48000 Hz stereo, no desktop input',interruptions=holes,
                clock='clock-map.npz',heldTicks=self.ticks[-1]+1-len(pts),
                cfrRepeats=len(pts)-int(len(np.unique(pts[:,1]))))
            traces=dict(source=source,delivery=pts,ticks=self.ticks,mixer=mixer)
            if self.labels is not None:
                cols='frame time stock along busy freight engaged'.split()
                traces['labels']=np.array([[self.labels.get(seq,{}).get(k,np.nan) for k in cols]
                                          for _,seq in self.images])
                info['labelColumns']=cols
            np.savez_compressed(self.root/'clock-map.npz',**traces)
            if any(h['reject'] for h in holes):raise ValueError('source samples missing; see interruptions')
            end=self.root/'end.json'
            if end.exists():
                flags=json.loads(end.read_bytes())
                if flags['skipped'] or flags['exception'] or flags['exit'] or flags['lastLayout'][4]:
                    raise ValueError('incomplete isolated run')
            sections,energy=self.align()
            info.update(peak=max(m[1] for m in energy),audioIntervals=sections)
            if not info['peak']>0:raise ValueError('silent game')
            last=0
            for s in sections:
                if s['start']+s['count']<=0 or s['start']>=duration*RATE:continue
                if s['start']-last>RATE*LIMIT or (last and last-s['start']>RATE*LIMIT):
                    raise ValueError('master discontinuity')
                last=s['start']+s['count']
            if duration*RATE-last>RATE*LIMIT:raise ValueError('missing master tail')
            candidate=self.temp[-1]
            subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-i',str(self.raw),
                '-f','f32le','-ar','48000','-ac','2','-i',str(self.root/'native.f32'),'-c:v','copy',
                *timing_filter(self.ticks),'-c:a','aac','-b:a','224k','-movflags','+faststart',str(candidate)],
                check=True,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,timeout=180)
            verify_mux(candidate,traces,info)
            info.update(sha256=digest(candidate),accepted=True)
            candidate.rename(self.encoded)
        except Exception as error:
            info.update(accepted=False,error=type(error).__name__+': '+str(error))
            raise
        finally:
            try:store(self.root/'capture.json',info)
            finally:
                if not self.task.is_alive():
                    for path in self.temp:
                        if path.resolve()!=path:raise RuntimeError('capture target changed')
                        path.unlink(missing_ok=True)

def verify_mux(candidate,traces,info):
    """Validate the actual offline container before it receives the delivery name."""
    source,pts,mixer=(traces[k]for k in ('source','delivery','mixer'))
    duration,sections=info['duration'],info['audioIntervals']
    streams,v,a=probe(candidate)
    np.savez_compressed(candidate.parent/'clock-map.npz',**traces,video=v,audio=a)
    if (int(streams[0]['nb_frames'])!=len(pts) or int(streams[1]['channels'])!=2
        or int(streams[1]['sample_rate'])!=RATE
        or any(abs(float(s['duration'])-duration)>=.05 for s in streams)):
        raise ValueError('stream count, format or duration')
    info.update(mux=streams,videoPeakMs=validate(v,a,info["rate"],traces["ticks"],source,pts))
    marks=endpoints(candidate,candidate.parent/'native.f32',v,source,pts,mixer,sections)
    info.update(endpoints=marks)
    if any(e['errorMs']>LIMIT*1000 or e['score']<.55 for e in marks):
        raise ValueError('unverified master synchronization')

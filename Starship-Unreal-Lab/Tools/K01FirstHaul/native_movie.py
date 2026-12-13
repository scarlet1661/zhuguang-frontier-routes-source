"""Capture only this game's BGRA swap chain and master output. Keep the wall clock at 1x."""
from rig import *
import queue
class NativeMovie:
    def __init__(self,path,hz):
        self.root=path; self.hz=hz
        self.audio=[];self.images=[];self.delivery=[]
        self.ff=None;self.issue=None
        self.mix=(path/'render.f32').open('xb')
        self.raw=path/'frames.mp4'
        self.encoded=path/'continuous.mp4'
        # A long engine-load frame may require many identical samples in
        # the final stream. Keep draining the readback while NVENC catches up.
        self.blocks=queue.Queue(72)
        self.task=threading.Thread(target=self.worker,daemon=True);self.task.start()
    def put_frame(self,f):
        if self.issue:raise RuntimeError(self.issue)
        self.blocks.put(f,timeout=2)
    def put_sound(self,data,channels,rate,stamp):
        assert (channels,rate)==(2,48000)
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
            '-bf','2','-g',str(self.hz*2),'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-f','mp4',str(self.raw)],creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,
            stderr=self.log,stdout=subprocess.DEVNULL)
    def worker(self):
        try:
            previous=None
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
                # Choose the closest actual frame at each sample instant. Never speed up the run.
                while self.images[0][0]+len(self.delivery)/self.hz < (t+previous[0])*.5:
                    self.ff.stdin.write(previous[2])
                    self.delivery.append(previous[:2])
                previous=(t,seq,data)
            if previous:
                self.ff.stdin.write(previous[2])
                self.delivery.append(previous[:2])
        except BaseException:self.issue=traceback.format_exc()
        finally:
            if self.ff:
                self.ff.stdin.close()
                self.ff.wait(30)
                self.log.close()
    def align(self):
        # The device sends blocks in bursts. Calculate one robust anchor for each interval
        # between genuine long stalls. Leave audio samples themselves unchanged.
        points=np.array(self.audio)
        stamps,index=points[:,0],points[:,1].astype(int)
        start=self.images[0][0];limit=round(48000*len(self.delivery)/self.hz)
        drift=stamps-index/48000.
        cuts=[0]
        for j in np.flatnonzero(np.diff(drift)>.145)+1:
            if j-cuts[-1]<6:continue
            if np.median(drift[j:j+22])-np.median(drift[max(0,j-22):j])>.1:cuts.append(int(j))
        cuts.append(len(stamps))
        indata=np.memmap(self.root/'render.f32',mode='r',dtype='<f4').reshape(-1,2)
        aligned=np.memmap(self.root/'native.f32',mode='w+',dtype='<f4',shape=(limit,2))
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
        del aligned,indata
        np.save(self.root/'levels.npy',np.array(power))
        return sections,power
    def finish(self):
        self.mix.close()
        if self.task.is_alive():self.blocks.put(None,timeout=10)
        self.task.join(60)
        if self.issue:raise RuntimeError(self.issue)
        if not self.ff or self.ff.returncode:raise RuntimeError('No recording, check capture-log.txt')
        if not self.audio:raise RuntimeError('No master submix')
        sections,energy=self.align()
        framepts=np.array(self.images)[:,0]
        pts=np.array(self.delivery)
        error=pts[:,0]-framepts[0]-np.arange(len(pts))/self.hz
        info=dict(renderer=self.first,frames=len(pts),distinct=int(len(np.unique(pts[:,1]))),
            clockStart=framepts[0],clockEnd=framepts[-1],source=len(framepts),duration=len(pts)/self.hz,
            rate=self.hz,clockError95ms=round(float(np.percentile(abs(error),95)*1000),3),
            maxCaptureGapMs=round(float(np.diff(framepts).max())*1000,2),
            sound='UE master 48000 Hz stereo, no desktop input',peak=max(m[1] for m in energy),audioIntervals=sections)
        store(self.root/'capture.json',info)
        assert info['peak']>0,'silent game'
        subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-i',str(self.raw),
            '-f','f32le','-ar','48000','-ac','2','-i',str(self.root/'native.f32'),'-c:v','copy',
            '-c:a','aac','-b:a','224k','-movflags','+faststart',str(self.encoded)],check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL)
        v=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
              'stream=codec_name,nb_frames,width,height,sample_rate,channels,duration',
              '-of','json',str(self.encoded)],creationflags=subprocess.CREATE_NO_WINDOW))['streams']
        assert len(v)==2 and int(v[0]['nb_frames'])==info['frames'] and int(v[1]['channels'])==2
        assert all(abs(float(e['duration'])-info['duration'])<.05 for e in v)
        store(self.root/'capture.json',{**info,'mux':v,'sha256':digest(self.encoded)})
        for path in (self.raw,self.root/'render.f32',self.root/'native.f32'):
            assert path.resolve().parent==self.root
            path.unlink()

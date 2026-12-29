"""Wall-time ledger for the offscreen UE recorder. No desktop or player I/O."""
import json
import subprocess
import numpy as np

RATE = 48000
LIMIT = .100

def schedule(start, tick, before, after, hz):
    """Nearest presentation on a CFR grid. A real pause has one longer PTS interval."""
    if after <= before:
        raise ValueError('non-increasing swap clock')
    if after-before > LIMIT:
        end = max(tick+1, round((before-start)*hz)+1)
        # Never synthesize another picture across a discontinuity.
        return end, max(end, round((after-start)*hz))
    end = max(tick, int(np.ceil(((after-start)+(before-start))*.5*hz)))
    return end, end

def timing_filter(ticks):
    # NVENC uses no B frames. Remux exact display and decode times without re-encoding.
    spans = [(int(i),int(n)) for i,n in enumerate(np.diff(ticks)-1) if n]
    if not spans:
        return []
    if len(spans)>128 or any(n<1 for _,n in spans):
        raise ValueError('fragmented capture')
    def expr(test):
        return ''.join(f'+{n*1000}*{test}(N\\,{i})' for i,n in spans)
    return ['-bsf:v','setts=ts=TS'+expr('gt')+':duration=DURATION'+expr('eq')]

def interruptions(images, frameclock, hz):
    """Report every discontinuity; overlapping clocks are not proof of causation."""
    rows=[]
    if not len(images):return rows
    src=np.asarray(images)
    frames=frameclock[:,0] if len(frameclock) else np.empty(0)
    dt=np.diff(frames)
    for i in np.flatnonzero((np.diff(src[:,0])>.05)|(np.diff(src[:,1])!=1)):
        a,b=src[i:i+2,0]
        hop=int(src[i+1,1]-src[i,1]-1)
        left,right=np.searchsorted(frames,[a-.050,b+.050])
        j=max(0,left-1)
        k=min(len(dt),right)
        longest=float(np.max(dt[j:k],initial=0))
        within=int(np.searchsorted(frames,b)-np.searchsorted(frames,a))
        kind='outside-hud' if j>=k else 'overlap' if longest>.05 else 'capture-only'
        # A source hole cannot be certified on the basis of a nearby unrelated stall.
        overlap=np.maximum(0,np.minimum(frames[j+1:k+1],b)-np.maximum(frames[j:k],a))
        covered=float(np.max(overlap,initial=0))
        missing=bool(hop or (b-a>LIMIT and (longest<.05 or b-a-covered>max(.05,1/hz))))
        rows.append(dict(after=int(src[i,1]),start=round(float(a-src[0,0]),6),
                         ms=round(float(b-a)*1e3,3),sequenceLost=hop,gameTicks=within,
                         gamePeakMs=round(longest*1000,3),sharedMs=round(covered*1000,3),
                         kind=kind,reject=missing))
    return rows

def probe(path):
    raw=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'stream=index,codec_name,codec_type,nb_frames,width,height,sample_rate,channels,duration,start_time:packet=stream_index,pts_time,duration_time',
        '-of','json',str(path)],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=90))
    streams=raw['streams']
    if len(streams)!=2 or [s['codec_type'] for s in streams]!=['video','audio']:
        raise ValueError('unexpected tracks')
    packets=[np.asarray(sorted((float(p['pts_time']),float(p['duration_time']))
             for p in raw['packets'] if p['stream_index']==s['index'])) for s in streams]
    return streams,*packets

def wave_delay(needle, hay, expected, radius):
    """Match a native master passage with decoded AAC; normalized derivative correlation."""
    a=max(0,expected-radius)
    b=min(len(hay),expected+len(needle)+radius)
    # Match the attack band, not the high frequencies discarded by AAC.
    def attack(samples):
        smooth=np.convolve(np.asarray(samples,dtype=float),np.ones(6)/6.,'valid')
        return smooth[6:]-smooth[:-6]
    x=attack(needle)
    y=attack(hay[a:b])
    m=len(x)
    if m<100 or len(y)<m or x@x<1e-12:
        raise ValueError('no audible reference')
    n=1<<(len(x)+len(y)-2).bit_length()
    corr=np.fft.irfft(np.fft.rfft(y,n)*np.fft.rfft(x[::-1],n),n)[m-1:len(y)]
    power=np.r_[0.,np.cumsum(y*y)]
    score=corr/np.sqrt((x@x)*np.maximum(1.e-20,power[m:]-power[:-m]))
    best=int(np.argmax(score))
    return int(a+best-expected), round(float(score[best]),5)

def endpoints(path, native, vpts, src, pts, mixer, sections):
    # Only decode a short window at each end. Do not keep a second PCM copy.
    length=native.stat().st_size//8
    n=min(RATE*3,length)
    size=min(RATE//3,n//3)
    if size<100:raise ValueError('recording too short')
    result=[]
    for head,offset,idx in [('head',0,0),('tail',length-n,-1)]:
        data=subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error',
            '-i',str(path),'-map','0:a:0','-af',f'atrim=start_sample={offset}:end_sample={offset+n}',
            '-ac','2','-ar',str(RATE),'-f','f32le','pipe:1'],timeout=60,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        decoded=np.frombuffer(data,'<f4').reshape(-1,2)
        with native.open('rb') as f:
            f.seek(offset*8)
            ref=np.fromfile(f,dtype='<f4',count=n*2).reshape(-1,2)
        # Closest audible reference; never call matched silence a sound check.
        possible=[]
        for pos in range(0,n-size+1,max(1,size//2)):
            block=ref[pos:pos+size]
            energy=np.mean(np.diff(block,axis=0)**2,axis=0)
            if energy.max()>1e-13:possible.append((pos,int(np.argmax(energy))))
        if not possible:raise ValueError('silent '+head)
        pos,ch=possible[0 if head=='head' else -1]
        lag,score=wave_delay(ref[pos:pos+size,ch],decoded[:,ch],pos,round(.18*RATE))
        center=offset+pos+size//2
        mark=src[0,0]+center/RATE
        nearby=mixer[np.abs(mixer[:,0]-mark)<.4]
        if len(nearby)<2:raise ValueError('missing master clock at '+head)
        anchor=next((s['anchor'] for s in sections if s['start']<=center<s['start']+s['count']),None)
        if anchor is None:raise ValueError('no master reference for '+head)
        drift=float(np.median(nearby[:,0]-nearby[:,1]/RATE)-anchor)
        video=float(vpts[idx,0]-(pts[idx,0]-src[0,0]))
        result.append(dict(which=head,at=round((offset+pos)/RATE,4),score=score,lagSamples=lag,
            videoMs=round(video*1000,3),mixerMs=round(drift*1000,3),
            errorMs=round(abs(lag/RATE-drift-video)*1000,3)))
    return result

def validate(v,a,hz,ticks,source,pts):
    if not len(a) or len(v)!=len(ticks):raise ValueError('missing mux packets')
    expected=np.asarray(ticks)/hz
    if (np.max(np.abs(v[:,0]-expected))>.00001 or np.max(abs(np.diff(a[:,0])-a[:-1,1]))>.00005
            or abs(a[0,0])>.025 or abs(a[-1].sum()-(expected[-1]+1/hz))>.025):
        raise ValueError('muxed packet time discontinuity')
    error=abs(v[:,0]-(pts[:,0]-source[0,0]))
    if error.max()>LIMIT:raise ValueError('video is outside the sync budget')
    return round(float(error.max())*1000,3)

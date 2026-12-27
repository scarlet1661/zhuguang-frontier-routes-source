"""Trace the save boundary of one dock gesture. Only its private campaign directory.
No changes to persistence. No window messages, hook or file-content monitoring.
"""
import ctypes as C
from ctypes import wintypes as W
import re, struct, sys, threading, time, uuid
from dock_trial305 import Cockpit, Trial, open_save, checkpoint, SLOT, store, load, menu
from cadence316 import stamp

def trace(directory, basename, finished, ready, rows, problems):
    api=C.WinDLL('kernel32',use_last_error=True)
    create=api.CreateFileW
    create.argtypes=(W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE)
    create.restype=W.HANDLE
    collect=api.ReadDirectoryChangesW
    collect.argtypes=(W.HANDLE,C.c_void_p,W.DWORD,W.BOOL,W.DWORD,C.POINTER(W.DWORD),C.c_void_p,C.c_void_p)
    collect.restype=W.BOOL
    close=api.CloseHandle
    close.argtypes=(W.HANDLE,)
    h=create(str(directory),1,7,None,3,0x02000000,None)
    if h in (None,C.c_void_p(-1).value):
        problems.append(C.get_last_error());ready.set();return
    try:
        buf=C.create_string_buffer(8192);n=W.DWORD()
        ready.set()
        while not finished.is_set():
            ok=collect(h,buf,len(buf),False,1|8|16,C.byref(n),None,None)
            at=stamp()
            if not ok or not n.value:
                problems.append(C.get_last_error());break
            pos=0
            while pos<n.value:
                following,kind,size=struct.unpack_from('<III',buf,pos)
                name=buf.raw[pos+12:pos+12+size].decode('utf-16-le')
                if name.startswith(basename):
                    suffix=name[len(basename):]
                    rows.append((at,kind,suffix.split('-')[0] or 'slot'))
                if not following:break
                pos+=following
    except Exception as exc:
        problems.append(str(exc))
    finally:
        close(h)

def press(version,mode):
    assert re.fullmatch('crossing[0-9]{3,4}',version) and mode in ('unload','load')
    label='press'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(label,mode,flush=True)
    c=Cockpit(version,label,label,1080,0,timeout=110)
    port=checkpoint(c,mode);path=c.user/SLOT
    assert path.parent.is_relative_to(c.user) and path.parent.resolve()==path.parent and path.is_file()
    tag=c.user/('watch-end-'+uuid.uuid4().hex)
    stop=path.parent/tag.name
    results=[];errors=[];ready=threading.Event();finished=threading.Event()
    unload=mode=='unload'
    with c:
        t=Trial(c);t.port=port
        initial=open_save(t)
        assert initial['dock']==port and initial['sit'] and not initial['busy']
        t.hit('F1',.55)
        t.hit('F3',.62)
        t.hit('F1',.57)
        t.hit('F3',.62)
        if not unload and not any('一键装货'in s for s in menu(t.pull())):
            t.hit('F2',.54)
            if not any('一键装货'in s for s in menu(t.pull())):t.hit('委托2',.54)
        key='卸货并结算'if unload else '一键装货'
        action,=[a for a in t.pull()['menu']if a['on'] and a['text'].startswith(key)]
        worker=threading.Thread(target=trace,args=(path.parent,path.name,finished,ready,results,errors),daemon=True)
        worker.start()
        try:
            assert ready.wait(2) and not errors
            t.pause(.25)
            t0=stamp()
            c.action('click',action['text'],index=action['i'])
            t1=stamp()
            t.pause(.55)
            a=t.mark('charged')
            assert a['busy'] and a['credits']==(1130 if unload else 0) and a['pending']==12
            assert a['data']['paid']==(['BR-001']if unload else [])
            scopes=c.action('state','entry294')['slices']
        finally:
            finished.set()
            with stop.open('xb'):pass
            worker.join(3)
            stop.unlink()
        assert not worker.is_alive() and not errors,(worker.is_alive(),errors)
        assert results
        c.deferred['press.json']=dict(version=version,mode=mode,request=t0,ack=t1,events=results,slices=scopes)
        for k in list(c.deferred):
            if k.startswith('state-'):del c.deferred[k]
    fin=load(c.target/'end.json')
    assert fin['exit']==0 and not fin['closeTimeout'] and not fin['videoFrames']
    print(label,round(1e3*(t1-t0),2),[(round(1e3*(s-t0),2),k,q)for s,k,q in results if s>=t0][:26],flush=True)

if __name__=='__main__':press(*sys.argv[1:])

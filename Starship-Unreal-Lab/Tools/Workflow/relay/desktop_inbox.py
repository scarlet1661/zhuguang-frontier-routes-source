"""Project-only Claude Desktop inbox. Runs as a child of the bound Code chat."""
import hashlib, json, msvcrt, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import orders
from orders import w

SESSION = 'ddc05744-9e06-4105-9b13-4ff6d34dcd4b'
TITLE = '逐光 · 主工程开发'
REGISTRY = Path.home()/'.claude/sessions'
APP = Path.home()/'AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/claude-code-sessions'
BOX = w.OUT/'desktop'
CALL = 'C:/Users/A/AppData/Local/Programs/Python/Python313/python.exe -B -X utf8 Tools/Workflow/relay/desktop_inbox.py'
SOCKET = 'CLAUDE_CODE_MESSAGING_SOCKET'
TOKEN = 'CLAUDE_CODE_MESSAGING_TOKEN'


def target():
    # Never choose by recency or title alone, and never read a session key from disk.
    cfg = w.read(Path.home()/'.claude.json')['oauthAccount']
    identity = cfg['accountUuid']+'|'+cfg['organizationUuid']
    if hashlib.sha256(identity.encode()).hexdigest() != 'be14aa9cbdc95dc3e497fb6392b718961a9719549320fbd58f4bb0eaf8623bc7' or cfg.get('hasExtraUsageEnabled') is not False:
        raise ValueError('请检查个人账号和额外用量设置')
    meta = w.read(APP/cfg['accountUuid']/cfg['organizationUuid']/('local_'+SESSION+'.json'))
    if (meta.get('cliSessionId') != SESSION or meta.get('title') != TITLE or meta.get('isArchived')
            or Path(meta['cwd']).resolve() != w.LAB or meta.get('permissionMode') != 'auto'):
        raise ValueError('主工程会话标识、项目或自动审查状态不符')
    found = []
    for p in REGISTRY.glob('*.json'):
        try:
            row = w.read(p)
        except (OSError, ValueError):
            continue
        if (row.get('sessionId') == SESSION and row.get('entrypoint') == 'claude-desktop'
                and row.get('hostSessionId') == 'local_'+SESSION and Path(row['cwd']).resolve() == w.LAB
                and row.get('messagingSocketPath') and row.get('peerProtocol') == 1
                and row.get('pid') and p.stem==str(row['pid']) and session_alive(row['pid'],row)):
            found.append(row)
    if len(found)!=1: raise ValueError('未发现唯一的桌面主工程会话')
    return found[0],meta['model']


def endpoint(row):
    addr = os.environ.get(SOCKET,'').removeprefix('uds:')
    if not (addr.startswith('\\\\.\\pipe\\LOCAL\\cc-msg-') and addr==row['messagingSocketPath'] and os.environ.get(TOKEN)):
        raise ValueError('请从主工程聊天启动收件。外部进程不可代替桌面会话')
    return addr


def ticket_path(ticket):
    if not orders.ORDER_ID.fullmatch(ticket): raise ValueError('工单编号不合法')
    return BOX/'jobs'/(ticket+'.json')


def queue(ticket, kind, prompt, *, images=None, src=None, resume=False):
    path=ticket_path(ticket)
    row=dict(ticket=ticket,kind=kind,prompt=prompt,images=images or {},session=SESSION)
    if src:
        job=w.read(src)
        orders.valid(job)
        if len(job['steps'])!=1 or job['steps'][0]['provider']!='claude' or job['id']!=ticket or src.stem!=ticket:
            raise ValueError('桌面收件仅接受一张完整的 Claude 工单')
        row.update(job=job,orderHash=orders.digest(src))
    if path.exists():
        old=w.read(path)
        if any(old.get(k)!=v for k,v in row.items()):raise ValueError('同编号工单内容变化，请使用新编号')
        return old['phase']
    journal=w.OUT/'orders'/ticket/'status.json'
    prior=w.read(journal) if journal.is_file() else {}
    if prior:
        if prior.get('phase')=='complete' and row.get('orderHash')==prior.get('orderHash'):return 'complete'
        if not (resume and kind=='art' and prior.get('phase')=='needs-review' and row.get('orderHash')==prior.get('orderHash')):
            raise ValueError('原单已在处理或不匹配，不重复发')
        row['previous']=prior
    if src:
        row['before']=prior.get('before') or orders.hashes(job['steps'][0])
    row.update(phase='desktop-queued',at=w.stamp())
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.'+str(os.getpid())+'.pending')
    try:
        w.write(tmp,row)
        os.rename(tmp,path)  # Windows refuses to replace another job.
    finally:tmp.unlink(missing_ok=True)
    return row['phase']


def enqueue(src,resume=False):
    return queue(src.stem,'art',w.read(src)['steps'][0]['prompt'],src=src,resume=resume)


def message(row):
    ticket=row['ticket']
    lines=['【Codex 派工 · '+ticket+'】'+('实拍互审' if row['kind']=='review' else '美术制作'),
           '在当前聊天先向玩家简报接单和接下来要做的事。重要节点写进度，遇阻写明原因。保持自动审查，禁止安装桌面、读取玩家存档、代替其他会话或另派工。']
    lines.append('在 Unreal 主工程目录确认本单收件，执行 '+CALL+' ack '+ticket)
    lines.append('先读 Docs/开发交接/当前.md 的共享交接段，按最新暂停范围和接续点执行。')
    if row.get('previous'):
        lines.append('上次因退出命令行登录中断。先核对原交付和检查结果，复用有效文件，只补缺项，禁止从头重做。')
    if row['kind']=='art':
        lines.append('原单相对路径以 '+str(w.ART)+' 为准，先确认工作路径。')
        lines.extend('验收文件 '+x['path'] for x in row['job']['steps'][0]['checks'])
    else:
        lines.append('只读审图，按顺序逐张用 Read 看原图。')
        lines.extend(str(w.ROOT/x) for x in row['images'])
    lines.extend([row['prompt'],'先在此对话报告实际结果，核对后从 Unreal 主工程目录执行以下回执指令，把引号内换成实际结论。无法交付时把 finish 改为 blocked。',CALL+' finish '+ticket+' "实际结论"'])
    return '\n'.join(lines)


def state(row,phase,**changes):
    row.update(phase=phase,at=w.stamp(),**changes)
    w.write(ticket_path(row['ticket']),row)
    if row['kind']=='art':
        keys=('at','phase','before','orderHash','model','session','reason')
        w.write(w.OUT/'orders'/row['ticket']/'status.json',dict({k:row[k] for k in keys if k in row},index=int(phase=='complete'),provider='claude',route='desktop'))


def send(addr,text):
    # Only the bound Desktop child receives these two environment variables.
    with open(addr,'r+b',buffering=0) as pipe:
        for item in (dict(type='auth',token=os.environ[TOKEN]),dict(type='user',message=dict(role='user',content=text))):
            data=(json.dumps(item,ensure_ascii=False)+'\n').encode('utf8')
            if pipe.write(data)!=len(data):raise IOError('桌面收件管道写入不完整')


def next_job():
    for path in sorted((BOX/'jobs').glob('ZG-*.json'),key=lambda p:p.stat().st_mtime_ns):
        row=w.read(path)
        if row['phase'] in ('desktop-sending','desktop-sent','desktop-working'):return row
    queued=[w.read(p) for p in (BOX/'jobs').glob('ZG-*.json')]
    return min((j for j in queued if j['phase']=='desktop-queued'),
               key=lambda j:j.get('dnsRetry',{}).get('ack',j['at']),default=None)


def session_alive(pid,registration=None):
    """A live PID can be an unrelated application after reboot.

    Ignore an older registration only with positive evidence that its
    process has terminated. Never remove or rewrite Claude's registry.
    """
    import ctypes
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.restype=ctypes.c_void_p
    handle=k.OpenProcess(0x100000|0x1000,False,pid)
    if not handle:
        return ctypes.get_last_error()!=87  # only ERROR_INVALID_PARAMETER is known missing
    try:
        ref=ctypes.c_void_p(handle)
        if k.WaitForSingleObject(ref,0)==0:return False
        if registration is None:
            try:registration=w.read(REGISTRY/(str(pid)+'.json'))
            except (OSError,ValueError):return True
        if registration.get('sessionId')!=SESSION:return True
        stamp=registration.get('startedAt')
        if not isinstance(stamp,(int,float)) or stamp<1e12:return True
        times=[ctypes.c_ulonglong() for _ in range(4)]
        if not k.GetProcessTimes(ref,*(ctypes.byref(t) for t in times)):return True
        created_ms=times[0].value//10000-11644473600000
        return created_ms<=stamp+1000
    finally:k.CloseHandle(ctypes.c_void_p(handle))


def can_resume(row,peer):
    return (row['phase']=='desktop-working' and row.get('pid') and row['pid']!=peer['pid']
            and not session_alive(row['pid']))


def dns_failure(row,peer):
    """Only an explicit terminal service error after ACK can release this job."""
    if (row.get('phase')!='desktop-working' or row.get('dnsRetry') or row.get('session')!=SESSION
            or peer.get('status')!='idle' or peer['pid']!=row.get('pid') or not row.get('ackAt')):
        return
    from datetime import datetime
    name=''.join(c if c.isascii() and c.isalnum() else '-' for c in str(w.LAB))
    log=Path.home()/'.claude/projects'/name/(SESSION+'.jsonl')
    try:
        with log.open('rb') as f:
            f.seek(max(0,os.fstat(f.fileno()).st_size-16384))
            line=json.loads(f.read().rstrip().split(b'\n')[-1])
        if (line.get('sessionId')==SESSION and line.get('isApiErrorMessage') is True
                and not line.get('isSidechain') and line.get('type')=='assistant'
                and line['message'].get('model')=='<synthetic>'
                and datetime.fromisoformat(line['timestamp'])>datetime.fromisoformat(row['ackAt'])
                and any('(ENOTFOUND)' in x.get('text','') for x in line['message']['content'])):
            return line['uuid']
    except (OSError,ValueError,KeyError,TypeError):
        return


def resume_dns(row,peer):
    failed=dns_failure(row,peer)
    if not failed or (BOX/'PAUSE').exists() or (w.OUT/'PAUSE').exists():return
    import socket
    try:
        with socket.create_connection(('api.anthropic.com',443),timeout=4):pass
    except OSError:return
    live,model=target()
    if model!=row['model'] or not listening(live) or not orders.desktop_only():return
    if dns_failure(row,live)!=failed or next_job()!=row:return
    state(row,'desktop-queued',dnsRetry=dict(failure=failed,ack=row['ackAt'],at=w.stamp()))
    return row['ticket']


def pump(row,peer,model):
    if not row or row['session']!=SESSION:return
    resume=can_resume(row,peer)
    if (row['phase']!='desktop-queued' and not resume) or peer.get('status')!='idle':return
    if (BOX/'PAUSE').exists() or (w.OUT/'PAUSE').exists():return
    if row['kind']=='art' and (row['ticket']!=row['job']['id'] or row['prompt']!=row['job']['steps'][0]['prompt']):
        raise ValueError('工单内容不符')
    budget,_=orders.quota_policy('claude')
    if budget.get('needsResetTime') or budget.get('waitUntil',0)>time.time():return
    if model!=(w.OPUS if budget.get('opusUntil',0)>time.time() else w.FABLE):return
    if any(orders.digest(w.ROOT/p)!=h for p,h in row['images'].items()):
        state(row,'needs-review',reason='送审图片已变化')
        return
    addr=endpoint(peer)
    if resume:
        row['interrupted']={'pid':row['pid'],'ack':row['at']}
    state(row,'desktop-sending',model=model,pid=peer['pid'])
    if resume:
        text=('【Codex 断点续办】'+row['ticket']+' 曾在本聊天接单，原进程已退出。仅核对已有成果并补齐剩余步骤，禁止重复制作或覆盖已有交付。'
              '先确认收件 '+CALL+' ack '+row['ticket']+'。原工单见 Automation/WorkRelay/desktop/jobs/'+row['ticket']+
              '.json。按原单交付，在本聊天显示实际进度和结论，然后执行 '+CALL+' finish '+row['ticket']+' "实际结论"。受阻时改用 blocked。')
    else:
        text=message(row)
        if row.get('dnsRetry'):
            text='原单在 DNS 故障后续办。复用已有产物，仅补未完成步骤。\n'+text
    send(addr,text)
    state(row,'desktop-sent')


def acknowledge(ticket):
    peer,model=target()
    endpoint(peer)
    row=w.read(ticket_path(ticket))
    if row['phase'] not in ('desktop-sent','desktop-working') or row['session']!=SESSION or row['model']!=model:
        raise ValueError('收件会话不一致')
    state(row,'desktop-working',pid=peer['pid'],ackAt=w.stamp())
    return '已确认收件'


def finish(ticket,answer,blocked=False):
    peer,model=target()
    endpoint(peer)
    row=w.read(ticket_path(ticket))
    if row['phase']=='complete':return '已收件'
    if row['phase'] not in ('desktop-sent','desktop-working','desktop-sending') or row['session']!=SESSION or model!=row['model']:
        raise ValueError('工单未发往当前主工程会话或模型变化')
    if not answer.strip() or answer.strip()=='实际结论':raise ValueError('缺少实际结论')
    if blocked:
        state(row,'needs-review',reason=answer)
        return '已记录阻塞'
    proof=dict(ticket=ticket,answer=answer,at=w.stamp(),session=SESSION,model=model,error=False,route='desktop')
    if row['kind']=='review':
        if any(orders.digest(w.ROOT/p)!=h for p,h in row['images'].items()): raise ValueError('图片指纹变化')
        w.write(w.OUT/'art-reviews'/(ticket+'.json'),dict(proof,images=row['images'],prompt=row['prompt']))
    else:
        files=orders.verify(row['job']['steps'][0],row['before'])
        home=w.OUT/'orders'/ticket
        w.write(home/(ticket+'.1-desktop-receipt.json'),proof)
        w.write(home/(ticket+'.1-verified.json'),dict(at=w.stamp(),files=files))
    choice = row['kind']=='art' and row['job']['steps'][0].get('playerChoice')
    state(row,'awaiting-player' if choice else 'complete',answer=answer)
    return '交稿已核对，待主开发验收'


def listen():
    BOX.mkdir(parents=True,exist_ok=True)
    with (BOX/'receiver.lock').open('a+b') as lock:
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return
        peer,_=target()
        endpoint(peer)
        marker=REGISTRY/(str(peer['pid'])+'.json')
        status=BOX/'listener.json'
        w.write(status,dict(pid=os.getpid(),desktop=peer['pid'],session=SESSION,started=w.stamp()))
        next_probe=0.
        try:
            while marker.exists() and session_alive(peer['pid']) and orders.desktop_only():
                if not (BOX/'PAUSE').exists():
                    job=next_job()
                    if job and (job['phase']=='desktop-queued' or can_resume(job,peer)):
                        now,model=target()
                        if now['pid']!=peer['pid']:break
                        pump(job,now,model)
                    elif (job and job['phase']=='desktop-working' and not job.get('dnsRetry')
                          and not (w.OUT/'PAUSE').exists() and time.monotonic()>=next_probe):
                        next_probe=time.monotonic()+60
                        now,_=target()
                        if now['pid']!=peer['pid']:break
                        resume_dns(job,now)
                time.sleep(4)
        except Exception as exc:
            w.write(status,dict(stopped=w.stamp(),error=type(exc).__name__,line=__import__('traceback').extract_tb(exc.__traceback__)[-1].lineno))
            raise
        else:w.write(status,dict(stopped=w.stamp()))


def listening(peer):
    record=BOX/'listener.json'
    receipt=w.read(record) if record.is_file() else {}
    return (receipt.get('session')==SESSION and receipt.get('desktop')==peer['pid'] and
            receipt.get('pid') and session_alive(receipt['pid']) and session_alive(peer['pid']))


def start():
    if not orders.desktop_only():raise ValueError('桌面派工未开启')
    peer,_=target()
    endpoint(peer)
    if listening(peer):return '收件已启动'
    keep={'SYSTEMROOT','USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','PATH',SOCKET,TOKEN}
    subprocess.Popen([sys.executable,'-I','-B','-X','utf8',str(HERE),'listen'],cwd=w.LAB,
        creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        env={k:v for k,v in os.environ.items() if k.upper() in keep})
    return '收件启动请求已提交'


if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='start':print(start())
    elif cmd=='listen':listen()
    elif cmd=='resume-dns':
        print(resume_dns(next_job() or {},target()[0]) or '未发现满足条件的中断')
    elif cmd in ('finish','blocked','ack'):
        print(acknowledge(*args) if cmd=='ack' else finish(*args,blocked=cmd=='blocked'))
        if orders.desktop_only(): print(start())
        if cmd=='ack':
            sys.path.insert(0,str(HERE.parent.parent))
            from claude_session_rules import changes
            if update := changes(False):
                print(update)
            if (BOX/'PAUSE').exists() or (w.OUT/'PAUSE').exists():
                print('新派工已暂停，按玩家最新指示处理。')
    elif cmd=='resume':print(enqueue(Path(args[0]),True))
    elif cmd=='status':
        row=next_job()
        try:
            peer,model=target()
            print(TITLE,peer.get('status','初始化中'),model,'收件在线' if listening(peer) else '收件未启动')
        except (ValueError,KeyError,OSError) as exc:
            print(TITLE,'离线或会话条件不符，保留队列',type(exc).__name__)
        if row:
            interrupted=row['phase']=='desktop-working' and row.get('pid') and not session_alive(row['pid'])
            print(row['ticket'],'desktop-interrupted' if interrupted else row['phase'])
    else:raise SystemExit('start | status | resume <工单> | finish/blocked <工单号> <结论>')


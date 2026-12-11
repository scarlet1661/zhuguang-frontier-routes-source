"""Finite, explicitly queued Wayfarer orders. No inference to pick or poll a job."""
import errno
import base64
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import worker as w

INBOX = w.PRIVATE_PROFILE.parent / 'approved'
QUOTA = w.OUT / 'quota.json'
ORDER_ID = re.compile(r'ZG-[A-Za-z0-9-]{1,72}\Z')
GEMDIR = w.ROOT / '交付包/Antigravity-逐光美术'
CONTACT = ('Never touch other projects, personal saves or the desktop release. '
           'Stop when user art selection is needed. Never start another order yourself.')


def artifact(provider, relative):
    root = (w.ART if provider == 'claude' else GEMDIR).resolve()
    path = (root / relative).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError('Delivery outside its provider project')
    return path


def valid(job):
    if not ORDER_ID.fullmatch(job['id']) or job['id'] == w.TICKET or not job['steps']:
        raise ValueError('Invalid order')
    for step in job['steps']:
        if step['provider'] not in ('claude','gemini') or not step['prompt'].strip() or not step['checks']:
            raise ValueError('Missing provider, instructions or acceptance check')
        if 'autoReview' in step and (step['provider'] != 'claude' or type(step['autoReview']) is not bool):
            raise ValueError('autoReview is a boolean option for a personal Claude work order')
        for check in step['checks']:
            artifact(step['provider'],check['path'])
            if check['kind'] not in ('sha256','manifest','json') or (
                    check['kind']=='sha256' and not re.fullmatch('[0-9a-f]{64}',check.get('expected',''))) or (
                    check['kind']=='json' and not check.get('fields')):
                raise ValueError('Invalid acceptance check')


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def hashes(step):
    result = {}
    for check in step['checks']:
        path = artifact(step['provider'], check['path'])
        result[check['path']] = digest(path) if path.is_file() else None
    return result


def verify(step, before):
    after = hashes(step)
    for check in step['checks']:
        p = artifact(step['provider'], check['path'])
        h = after[check['path']]
        if h is None or (check.get('requireChange',True) and h==before.get(check['path'])):
            raise ValueError('Missing or unchanged delivery: ' + check['path'])
        if check['kind']=='sha256' and h!=check['expected']:
            raise ValueError('Wrong digest: ' + check['path'])
        if check['kind']=='json':
            data=w.read(p)
            if any(k not in data or data[k]!=v for k,v in check['fields'].items()):
                raise ValueError('JSON acceptance mismatch: ' + check['path'])
        if check['kind']=='manifest':
            seen=set()
            lines=p.read_text(encoding='utf-8-sig').splitlines()
            if not lines:
                raise ValueError('Empty manifest')
            for line in lines:
                match=re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)',line)
                if not match:
                    raise ValueError('Malformed manifest')
                member=(p.parent/match[2]).resolve()
                if not member.is_relative_to(p.parent) or member in seen or not member.is_file() or digest(member)!=match[1].lower():
                    raise ValueError('Manifest member mismatch: '+match[2])
                seen.add(member)
    return after


def notify(label):
    # Static WinRT call; order text is passed as data, never as PowerShell source.
    cmd = """$null=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];
    $x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(0x04);
    $x.GetElementsByTagName('text').Item(0).InnerText=$env:WAYFARER_NOTICE;
    $n=[Windows.UI.Notifications.ToastNotification,Windows.UI.Notifications,ContentType=WindowsRuntime]::new($x);
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Microsoft.Windows.PowerShell').Show($n)"""
    env=dict(os.environ,WAYFARER_NOTICE='逐光 · '+label)
    return subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],env=env,
                          capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW).returncode


def quota_policy(provider):
    state=w.read(QUOTA) if QUOTA.exists() else {}
    entry=state.get(provider,{})
    return entry, state


def quota_rejected(provider, model, kind, reset):
    entry, all_entries=quota_policy(provider)
    phase, payload=w.limit_action(model,kind,reset)
    if phase=='claude-ready':
        entry={'opusUntil':payload['opusUntil']}
    elif phase=='needs-quota-time':
        entry={'needsResetTime': True,'reason':kind[:160], **({'opusUntil':entry['opusUntil']} if 'opusUntil' in entry else {})}
    else:
        entry.update(waitUntil=payload['resetAt'])
    all_entries[provider]=entry
    w.write(QUOTA,all_entries)
    return entry


def desktop_only():
    return (w.OUT/'desktop'/'enabled').is_file()


def claude_run(prompt,model,auto_review=False,review_images=()):
    if desktop_only():
        raise RuntimeError('静默端已停用，工单必须发到桌面主工程会话')
    cfg=w.read(w.PRIVATE_PROFILE/'.claude.json').get('oauthAccount',{})
    if cfg.get('hasExtraUsageEnabled') is not False:
        raise ValueError('Claude 订阅超额用量状态未确认关闭')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('ANTHROPIC_','ANTIGRAVITY_'))
         and k.upper()!='CLAUDE_CODE_OAUTH_TOKEN'}
    env['CLAUDE_CONFIG_DIR']=str(w.PRIVATE_PROFILE)
    base=dict(cwd=w.ART,env=env,capture_output=True,encoding='utf-8',errors='replace',
              creationflags=subprocess.CREATE_NO_WINDOW)
    cli=str(w.claude_command())
    auth=subprocess.run([cli,'auth','status','--json'],timeout=30,**base)
    info=json.loads(auth.stdout or '{}')
    if not(info.get('loggedIn') and info.get('authMethod')=='claude.ai' and info.get('subscriptionType')=='max'
           and info.get('apiProvider')=='firstParty'):
        raise ValueError('Claude 需要逐光专用 Max 登录')
    args=[cli,'-p','--verbose','--output-format','stream-json','--model',model]
    if review_images:
        session=w.ART_REVIEW_SESSION
        exists=any((w.PRIVATE_PROFILE/'projects').glob('*/'+session+'.jsonl'))
        args+=['--resume' if exists else '--session-id',session,'--name','逐光 · 美术互审',
               '--input-format','stream-json','--tools','','--strict-mcp-config',
               '--permission-mode','dontAsk','--disable-slash-commands']
        blocks=[]
        for image in review_images:
            media={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg'}[image.suffix.lower()]
            blocks.append({'type':'text','text':image.name})
            blocks.append({'type':'image','source':{'type':'base64','media_type':media,
                           'data':base64.b64encode(image.read_bytes()).decode('ascii')}})
        blocks.append({'type':'text','text':prompt})
        prompt=json.dumps({'type':'user','message':{'role':'user','content':blocks}})+'\n'
    else:
        args+=['--resume',w.CSESSION]
    if auto_review:
        args+=['--permission-mode','auto','--permission-prompts','none']
    if model==w.OPUS:
        args+=['--effort','high']
    r=subprocess.run(args,input=prompt,**base)
    rows=[]
    for line in r.stdout.splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    answer=next((x for x in reversed(rows) if x.get('type')=='result'),{})
    models=[x['message'].get('model') for x in rows if x.get('type')=='assistant' and 'message' in x]
    rates=[x.get('rate_limit_info',{}) for x in rows if x.get('type')=='rate_limit_event']
    init=next((x for x in rows if x.get('type')=='system' and x.get('subtype')=='init'),{})
    return {'answer':answer.get('result','') or (r.stderr.strip()[-500:] if r.returncode else ''),'model':next((m for m in models if m not in (None,'<synthetic>')),None),
            'permissionMode':init.get('permissionMode'),'permissionDenials':len(answer.get('permission_denials') or []),
            'session':answer.get('session_id'),'rates':rates,'usage':answer.get('usage'),
            'error':bool(r.returncode or not answer or answer.get('is_error'))}


def tick(order_file):
    # A direct Gemini dispatch can run while the personal art order holds orders.lock.
    # Serialize Gemini sends from both entry points, then read the latest journal.
    job=w.read(order_file)
    if any(step['provider']=='gemini' for step in job['steps']):
        with (w.OUT/'gemini-send.lock').open('a+b') as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:
                if exc.errno in (errno.EACCES,errno.EAGAIN):
                    return
                raise
            return _tick(order_file,job)
    return _tick(order_file,job)


def _tick(order_file,job):
    valid(job)
    if job['id']!=order_file.stem:
        raise ValueError('Order identity does not match approved filename')
    home=w.OUT/'orders'/job['id']
    path=home/'status.json'
    st=w.read(path) if path.exists() else {'index':0,'phase':'ready','orderHash':digest(order_file)}
    if st['orderHash']!=digest(order_file):
        raise ValueError('Approved order changed')
    def mark(phase,**kwargs):
        st.update(phase=phase,at=w.stamp(),**kwargs)
        w.write(path,st)
    if st['phase']=='sending':
        raise ValueError('派发时进程中断，需核对原会话回执，避免重复发送')
    if st['phase'] not in ('ready','gemini-sent','waiting-quota'):
        return
    step=job['steps'][st['index']]
    provider=step['provider']
    entry,_=quota_policy(provider)
    ident=f"{job['id']}.{st['index']+1}"
    if st['phase'] in ('ready','waiting-quota'):
        if entry.get('needsResetTime') or entry.get('waitUntil',0)>time.time():
            return
        if provider=='gemini':
            for active in (w.OUT/'orders').glob('*/status.json'):
                if active!=path:
                    other=w.read(active)
                    if other.get('provider')=='gemini' and other.get('phase') in ('sending','gemini-sent'):
                        return
            if not (w.OUT/'gemini-overages-never.confirmed').exists() or not w.idle():
                return
            w.probe()
        expected='\n'.join('- '+check['path'] for check in step['checks'])
        delivery_root=w.ART if provider=='claude' else GEMDIR
        prompt=(step['prompt']+f'\n交付根目录：{delivery_root}\n工单会逐项读取以下相对路径：\n{expected}\n'
                +CONTACT+f'\n完成后请在最后一行写 {ident} DONE。'
                f'需要玩家选方案时在最后一行写 {ident} CHOICE，并附候选图位置。')
        model=w.G_MODEL if provider=='gemini' else (w.OPUS if entry.get('opusUntil',0)>time.time() else w.FABLE)
        mark('sending',provider=provider,model=model,before=hashes(step),
             offset=w.TRANSCRIPT.stat().st_size if provider=='gemini' else None)
        if provider=='gemini':
            resp=w.agentapi('send-message','--as-user','--model='+model,w.GEMINI,prompt)
            payload=json.loads(resp.stdout or '{}')
            if resp.returncode or payload.get('error'):
                err=str(payload.get('error') or resp.stderr)
                if re.search('quota|rate.limit|exhausted',err,re.I):
                    q=quota_rejected(provider,model,err,w.deadline(err))
                    mark('waiting-quota',quota=q)
                    if q.get('needsResetTime'): notify(ident+' 需要额度重置时间')
                else:
                    mark('needs-review',reason=err[:240])
                return
            mark('gemini-sent')
            return
        rec=claude_run(prompt,model,auto_review=True) if step.get('autoReview') else claude_run(prompt,model)
        w.write(home/(ident+'-receipt.json'),rec)
        if rec['error']:
            rejected=next((x for x in reversed(rec['rates']) if x.get('status')=='rejected'),{})
            if rejected or re.search(r'usage.limit|rate.limit|quota|limit.hit',rec['answer'],re.I):
                kind=' '.join([str(rejected.get('rateLimitType','')),rec['answer'][:160]])
                if rejected.get('rateLimitType') in ('five_hour','seven_day'):
                    kind=rejected['rateLimitType']
                q=quota_rejected(provider,model,kind,w.deadline(rejected.get('resetsAt') or rec['answer']))
                mark('waiting-quota',quota=q)
                if q.get('needsResetTime'): notify(ident+' 需要额度重置时间')
                return
            raise ValueError('Claude: '+rec['answer'][:180])
        if rec['session']!=w.CSESSION or rec['model']!=model:
            raise ValueError('Claude session or model mismatch')
        content=rec['answer']
    else:
        content=None
        seen_input=False
        finished_response=False
        with w.TRANSCRIPT.open('rb') as f:
            f.seek(st['offset'])
            for line in f:
                try: row=json.loads(line)
                except ValueError: continue
                text=str(row.get('content',''))
                if row.get('type')=='USER_INPUT':
                    seen_input=ident in text
                    continue
                if not seen_input: continue
                if 'ERROR' in row.get('type',''):
                    if re.search('quota|rate.limit|exhausted',text,re.I):
                        q=quota_rejected(provider,w.G_MODEL,text,w.deadline(text))
                        mark('waiting-quota',quota=q)
                        if q.get('needsResetTime'): notify(ident+' 需要额度重置时间')
                        return
                    raise ValueError('Gemini: '+text[:180])
                if row.get('type')=='PLANNER_RESPONSE' and text and not row.get('tool_calls'):
                    finished_response=True
                if row.get('source')=='MODEL' and row.get('type')=='PLANNER_RESPONSE' and ident in text:
                    if text.strip().endswith((ident+' DONE',ident+' CHOICE')):
                        if row.get('model')!=w.G_MODEL: raise ValueError('Unexpected Gemini response model')
                        content=text
                        w.write(home/(ident+'-receipt.json'),{k:row.get(k) for k in
                                ('content','model','step_index','input_tokens','output_tokens','cache_read_tokens')})
                        break
        if content is None:
            if finished_response and w.idle():
                raise ValueError('Gemini 已空闲，缺本工单的完成或选型标记')
            return
    if content.strip().endswith(ident+' CHOICE') or step.get('playerChoice'):
        proof=verify(step,st['before'])
        w.write(home/(ident+'-verified.json'),{'at':w.stamp(),'files':proof})
        mark('awaiting-player')
        notify(ident+' 的方案图已交，请选方案')
        return
    if not content.strip().endswith(ident+' DONE'):
        raise ValueError('No completion receipt')
    proof=verify(step,st['before'])
    w.write(home/(ident+'-verified.json'),{'at':w.stamp(),'files':proof})
    mark('complete' if st['index']+1==len(job['steps']) else 'ready',index=st['index']+1)


def gemini_only(order):
    return all(step['provider']=='gemini' for step in w.read(order)['steps'])


def serve_gemini():
    while True:
        if not (w.OUT/'PAUSE').exists():
            for order in sorted(INBOX.glob('ZG-*.json')):
                if ORDER_ID.fullmatch(order.stem) and gemini_only(order):
                    service_order(order)
        time.sleep(20)


def serve():
    INBOX.mkdir(parents=True,exist_ok=True)
    # Use the app-supplied session connection even while Claude is rendering.
    threading.Thread(target=serve_gemini, name='wayfarer-gemini', daemon=True).start()
    with (w.OUT/'orders.lock').open('a+b') as lock:
        # The app can launch the new sidecar before releasing its predecessor.
        while True:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES,errno.EAGAIN):
                    raise
                time.sleep(20)
        w.write(w.OUT/'listener.json', {'pid':os.getpid(),'started':w.stamp(),'project':w.PROJECT})
        while True:
            if not (w.OUT/'PAUSE').exists():
                for order in sorted(INBOX.glob('ZG-*.json')):
                    if not ORDER_ID.fullmatch(order.stem) or gemini_only(order): continue
                    service_order(order)
            time.sleep(20)


def service_order(order):
    if desktop_only() and not gemini_only(order):
        return
    try:
        tick(order)
    except Exception as exc:
        status=w.OUT/'orders'/order.stem/'status.json'
        prior=w.read(status) if status.is_file() else {}
        if prior.get('phase')!='needs-review':
            w.write(status,{**prior,'phase':'needs-review','at':w.stamp(),'reason':str(exc)[:300]})
            notify(order.stem+' 的交付需要核对')


def enqueue(src):
    job=w.read(src)
    valid(job)
    if desktop_only() and any(s['provider']=='claude' for s in job['steps']):
        import desktop_inbox
        print(desktop_inbox.enqueue(src))
        return
    path=INBOX/(job['id']+'.json')
    INBOX.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.'+str(os.getpid())+'.pending')
    shutil.copyfile(src,tmp)
    try: os.rename(tmp,path)  # Windows: atomic publish; cannot overwrite an existing order.
    finally: tmp.unlink(missing_ok=True)


def approved_single(src, provider):
    job=w.read(src)
    valid(job)
    if len(job['steps']) != 1 or job['steps'][0]['provider'] != provider:
        raise ValueError('Expected one step for '+provider)
    order=INBOX/(job['id']+'.json')
    try:
        enqueue(src)
    except FileExistsError:
        if digest(order) != digest(src):
            raise ValueError('Approved order already exists with different contents')
    status=w.OUT/'orders'/job['id']/'status.json'
    return order,status


def dispatch_gemini(src):
    order,status=approved_single(src,'gemini')
    if not (w.OUT/'PAUSE').exists():
        tick(order)
    print(w.read(status)['phase'] if status.is_file() else 'queued without acknowledgement')


def dispatch_personal(src):
    """Use the shared queue lock even when Antigravity is closed."""
    if desktop_only():
        import desktop_inbox
        print(desktop_inbox.enqueue(src))
        return
    order,status=approved_single(src,'claude')
    with (w.OUT/'orders.lock').open('a+b') as lock:
        while True:
            if (w.OUT/'PAUSE').exists():
                print('Queued; project dispatch is paused')
                return
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES,errno.EAGAIN):
                    raise
            if status.is_file() and w.read(status)['phase'] not in ('ready','waiting-quota'):
                print(w.read(status)['phase'])
                return
            time.sleep(2)
        tick(order)
        print(w.read(status)['phase'])


if __name__=='__main__':
    commands={'enqueue':enqueue,'dispatch-personal':dispatch_personal,'dispatch-gemini':dispatch_gemini}
    if len(sys.argv)!=3 or sys.argv[1] not in commands:
        raise SystemExit('orders.py enqueue|dispatch-personal|dispatch-gemini <approved-work-order.json>')
    commands[sys.argv[1]](Path(sys.argv[2]))

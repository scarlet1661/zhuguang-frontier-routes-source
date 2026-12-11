"""Project-bound Antigravity sidecar. Never select a session by recency."""
import json
import hashlib
import msvcrt
import os
import re
import sqlite3
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import unquote

ROOT = Path('C:/Users/A/Documents/ChatGPT/游戏')
LAB = ROOT / 'Starship-Unreal-Lab'
ART = ROOT / 'Starship-Interior'
OUT = LAB / 'Automation/WorkRelay'
PROJECT = 'c9482cd3-b27f-4a29-a09c-851972bf38c6'
GEMINI = 'e7e31391-1ce7-4dd2-bb89-eba22d6ba060'
AG = Path('C:/Users/A/AppData/Local/Programs/antigravity/resources/bin/language_server.exe')
G_MODEL = 'gemini-4-neon-medium'
FABLE = 'claude-fable-5-2'
OPUS = 'claude-opus-5-5'
GROOT = Path.home() / '.gemini/antigravity'
TRANSCRIPT = GROOT / 'brain' / GEMINI / '.system_generated/logs/transcript.jsonl'
DB = GROOT / 'conversation_summaries.db'
TICKET = 'ZG-RELAY-001'
STATE = OUT / 'state.json'
CSESSION = str(uuid.uuid5(uuid.NAMESPACE_URL, 'wayfarer-work-relay/claude/main'))
ART_REVIEW_SESSION = str(uuid.uuid5(uuid.NAMESPACE_URL, 'wayfarer-work-relay/claude/art-review'))
DATA = ROOT / '交付包/Antigravity-逐光美术/K01-换船首显完整PSO缓存优化'
PRIVATE_PROFILE = Path.home() / 'AppData/Local/WayfarerRelay/ClaudeProfile'


def read(path):
    return json.loads(path.read_bytes())


def stamp():
    return datetime.now(timezone.utc).isoformat()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.' + str(os.getpid()) + '.writing')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def agentapi(*args):
    return subprocess.run([str(AG), 'agentapi', *args], cwd=LAB, capture_output=True,
                          encoding='utf-8', errors='replace', timeout=30,
                          creationflags=subprocess.CREATE_NO_WINDOW)


def probe():
    result = agentapi('get-conversation-metadata', GEMINI)
    data = json.loads(result.stdout or '{}')
    def find(node):
        if isinstance(node, dict):
            if 'rootConversationId' in node and 'projectId' in node:
                return node
            for value in node.values():
                if found := find(value):
                    return found
        return None
    meta = find(data)
    if not meta or result.returncode or meta['projectId'] != PROJECT or meta['rootConversationId'] != GEMINI:
        raise RuntimeError('Antigravity project or conversation identity not confirmed')
    if not any(unquote(uri).lower().rstrip('/') == unquote(ROOT.as_uri()).lower() for uri in meta['workspaceUris']):
        raise RuntimeError('Antigravity workspace mismatch')
    write(OUT / 'sidecar.json', {'pid': os.getpid(), 'code': result.returncode,
          'verifiedAt': stamp(), 'project': PROJECT, 'conversation': GEMINI, 'workspace': str(ROOT)})


def save(state, phase, **extra):
    state.update(phase=phase, changed=stamp(), **extra)
    write(STATE, state)
    with (OUT / 'events.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps({'ticket': state['ticket'], 'phase': phase, 'at': state['changed']}) + '\n')


def claude_command():
    home = Path.home() / 'AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/claude-code'
    return max(home.glob('*/*/claude.exe'), key=lambda p: tuple(int(x) for x in p.parents[1].name.split('.')))


def deadline(value):
    if isinstance(value, (int, float)):
        return value / 1000 if value > 1e12 else value
    match = re.search(r'\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)', str(value))
    if match:
        return datetime.fromisoformat(match[0].replace('Z', '+00:00')).timestamp()
    match = re.search(r'(?:retry|try again|resets?|refresh(?:es)?|resume)(?:\s+using this model)?\s+in\s+((?:\d+\s*(?:days?|hours?|minutes?|seconds?|[dhms])\s*[, ]*\s*)+)', str(value), re.I)
    if match:
        units={'d':86400,'h':3600,'m':60,'s':1}
        seconds=sum(int(n)*units[u[0].lower()] for n,u in re.findall(r'(\d+)\s*([dhms][a-z]*)',match[1],re.I))
        return time.time()+seconds
    match = re.search(r'\b(\d{1,2}/\d{1,2}/\d{4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?\s*[AP]M)\b',str(value),re.I)
    if match:
        value = match[1]+' '+match[2].upper()
        return datetime.strptime(value,'%m/%d/%Y %I:%M:%S %p' if match[2].count(':')==2 else '%m/%d/%Y %I:%M %p').timestamp()
    return None


def limit_action(model, kind, reset):
    if model == FABLE and 'fable' in kind.lower() and reset and reset > time.time():
        return 'claude-ready', {'opusUntil': reset, 'notice': 'Fable 限额，暂用 Opus 5.5 High'}
    if reset and reset > time.time():
        return ('gemini-quota' if model == G_MODEL else 'claude-quota'), {'resetAt': reset}
    return 'needs-quota-time', {'notice': kind[:180], 'providerModel': model}


def claude(state):
    if (OUT/'desktop'/'enabled').is_file():
        raise RuntimeError('旧命令行派工已停用')
    private = (OUT/'claude-login.confirmed').exists()
    config = PRIVATE_PROFILE/'.claude.json' if private else Path.home()/'.claude.json'
    cfg = read(config).get('oauthAccount',{}) if config.is_file() else {}
    if cfg.get('hasExtraUsageEnabled') is not False:
        save(state, 'needs-billing-setting', notice='Claude 订阅的额外用量开关未确认关闭')
        return
    cmd = str(claude_command())
    opts = dict(cwd=ART, encoding='utf-8', errors='replace', capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW)
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('ANTHROPIC_', 'ANTIGRAVITY_'))
           and k.upper() not in {'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_CONFIG_DIR'}}
    if private:
        env['CLAUDE_CONFIG_DIR'] = str(PRIVATE_PROFILE)
    auth = subprocess.run([cmd,'auth','status','--json'], env=env, timeout=30, **opts)
    acc = json.loads(auth.stdout or '{}')
    if not(acc.get('loggedIn') and acc.get('authMethod')=='claude.ai' and acc.get('apiProvider')=='firstParty'
           and acc.get('subscriptionType')=='max'):
        save(state, 'needs-account', notice='请登录《逐光》绑定的 Claude 个人订阅账号')
        return
    model = OPUS if state.get('opusUntil', 0) > time.time() else FABLE
    runs = read(DATA / 'summary_abba.json')['runs']
    slices = [(50 if r['psoCacheBytes']==21679 else 66,r['k01MaxPostFrameMs']) for r in runs if r['psoCacheBytes'] in (21679,25485)]
    old = [Decimal(str(v)) for k,v in slices if k==50]
    new = [Decimal(str(v)) for k,v in slices if k==66]
    assert len(old) == len(new) == 2, slices
    expected = str(((sum(old)-sum(new))/2).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
    prompt = (f'逐光小工单 {TICKET}。普通客户端四次换船最慢帧（毫秒）：{slices}。'
              '求 50 项缓存均值减去 66 项缓存均值，最后再四舍五入至两位小数。'
              f'只回一行 {TICKET} DELTA=数值。不要调用工具或写文件。')
    profile = PRIVATE_PROFILE if private else Path.home()/'.claude'
    existed = any((profile / 'projects').glob('*/' + CSESSION + '.jsonl'))
    args = [cmd,'-p','--verbose','--output-format','stream-json','--tools','','--strict-mcp-config',
            '--permission-mode','dontAsk','--max-turns','1','--model',model,
            '--resume' if existed else '--session-id', CSESSION]
    if model == OPUS:
        args.extend(['--effort','high'])
    save(state, 'claude-in-flight', model=model, claudeSession=CSESSION)
    r = subprocess.run(args, input=prompt, env=env, timeout=240, **opts)
    events = []
    for line in r.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    result = next((e for e in reversed(events) if e.get('type')=='result'), {})
    rates = [e.get('rate_limit_info',{}) for e in events if e.get('type')=='rate_limit_event']
    models = [e['message'].get('model') for e in events if e.get('type')=='assistant' and 'message' in e]
    answer = result.get('result','').strip()
    proof = dict(session=result.get('session_id'), requested=model, models=models, answer=answer[:500],
                 usage=result.get('usage'), rates=rates, exit=r.returncode, timestamp=stamp())
    write(OUT / ('claude-' + model + '.json'), proof)
    if result.get('is_error') or r.returncode or not result:
        rejected = next((i for i in reversed(rates) if i.get('status')=='rejected'), {})
        if rejected or re.search(r'rate.limit|usage.limit|quota|limit.hit', answer, re.I):
            kind = rejected.get('rateLimitType') or answer
            phase, extra = limit_action(model, kind, deadline(rejected.get('resetsAt') or answer))
            save(state, phase, **extra)
        else:
            save(state, 'needs-operator', notice=(answer or r.stderr or 'missing CLI result')[:260])
        return
    if (proof['session'] != CSESSION or model not in models or
        answer != TICKET + ' DELTA=' + expected):
        save(state, 'needs-review', notice='Claude 回执、模型或两组均值差未通过本地核对')
        return
    if (OUT/'gemini-receipt-inputs.json').exists() and state.get('claudePendingAuth'):
        save(state, 'complete', verifiedDeltaMs=expected, claudePendingAuth=False, notice='两端回执均通过')
    else:
        save(state, 'gemini-ready', verifiedDeltaMs=expected)


def idle():
    with sqlite3.connect(DB.as_uri()+'?mode=ro', uri=True, timeout=3) as db:
        row = db.execute('SELECT project_id,status,not_fully_idle,killed FROM conversation_summaries '
                         'WHERE conversation_id=?',(GEMINI,)).fetchone()
    return bool(row and row[0] == PROJECT and row[1] == 'CASCADE_RUN_STATUS_IDLE' and not row[2] and not row[3])


def gemini(state):
    if not (OUT / 'gemini-overages-never.confirmed').is_file() or not idle():
        return
    probe()
    receipt = read(DATA / 'operable-proof/operable_proof_receipt.json')
    image = receipt['captures']['journalOpen']
    actual = hashlib.sha256((DATA / 'operable-proof' / image['file']).read_bytes()).hexdigest()
    assert actual == image['sha256'] and receipt['journalFirstVisibleFrameTimed'] is False
    follow = state.get('geminiStep') == 'inputs'
    prompt = (f'逐光工单 {TICKET}。'
              '你交的同档回执里 journalOpen 是按键后截图，journalFirstVisibleFrameTimed=false。'
              '请判断它能否证明日志打开，以及能否量出打开首帧耗时。为节省额度，不运行命令，'
              f'只回复一行：{TICKET} OPEN=YES或NO FIRST_FRAME=YES或NO。')
    if follow:
        prompt = (f'逐光工单 {TICKET} 已核对第一段，现在自动续派最后一段证据复核。'
                  '换船最慢帧的四个原始样本为：旧缓存 215.76、229.76，新缓存 115.64、120.71 ms。'
                  '先求两组均值之差，末步才四舍五入到两位。不要运行工具。仅回一行 '
                  f'{TICKET} DELTA=数值')
    save(state, 'gemini-in-flight', transcriptOffset=TRANSCRIPT.stat().st_size, geminiSession=GEMINI,
         geminiModel=G_MODEL, sentAt=stamp())
    result = agentapi('send-message','--as-user','--model='+G_MODEL,GEMINI,prompt)
    try:
        ack = json.loads(result.stdout or '{}')
    except ValueError:
        ack = {}
    if result.returncode or ack.get('error'):
        message = str(ack.get('error') or result.stderr)[:400]
        if re.search(r'quota|exhausted|rate.limit',message,re.I):
            phase, extra = limit_action(G_MODEL, message, deadline(message))
            save(state, phase, **extra)
        else:
            save(state, 'needs-operator', notice=message)
    else:
        write(OUT / ('gemini-delivery-inputs.json' if follow else 'gemini-delivery.json'), dict(ticket=TICKET, sent=state['sentAt'],
              conversation=GEMINI, model=G_MODEL, ack=ack))


def check_gemini(state):
    with TRANSCRIPT.open('rb') as f:
        f.seek(state['transcriptOffset'])
        rows = []
        for line in f:
            try:
                rows.append(json.loads(line))
            except (UnicodeError,ValueError):
                continue
    receipt = read(DATA / 'operable-proof/operable_proof_receipt.json')
    expected = TICKET + ' OPEN=YES FIRST_FRAME=' + ('YES' if receipt['journalFirstVisibleFrameTimed'] else 'NO')
    follow = state.get('geminiStep') == 'inputs'
    if follow:
        runs = read(DATA/'summary_abba.json')['runs']
        def group(size):
            return [Decimal(str(r['k01MaxPostFrameMs'])) for r in runs if r['psoCacheBytes']==size]
        old,new=group(21679),group(25485)
        assert len(old)==len(new)==2
        expected=TICKET+' DELTA='+str(((sum(old)-sum(new))/2).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))
    for row in rows:
        content = str(row.get('content','')).strip()
        if row.get('type') == 'ERROR_MESSAGE' and re.search(r'quota|rate.limit|exhausted',content,re.I):
            phase, extra = limit_action(G_MODEL, content, deadline(content))
            save(state, phase, **extra)
            return
        if row.get('source') != 'MODEL' or row.get('type') != 'PLANNER_RESPONSE' or TICKET not in content:
            continue
        if row.get('model') != G_MODEL or content.strip('`').strip() != expected:
            save(state, 'needs-review', notice='Gemini 实际模型或证据结论不符')
            return
        write(OUT / ('gemini-receipt-inputs.json' if follow else 'gemini-receipt.json'), {k:row.get(k) for k in
              ('created_at','step_index','model','content','input_tokens','output_tokens','cache_read_tokens')})
        if state.get('claudePendingAuth') and not follow:
            save(state, 'gemini-ready', geminiStep='inputs', notice='第一段回执核对通过，已排入下一段')
        else:
            save(state, 'awaiting-claude-login' if state.get('claudePendingAuth') else 'complete',
                 notice='Gemini 证据核对通过')
        return


def run(sidecar):
    OUT.mkdir(parents=True, exist_ok=True)
    if sidecar:
        probe()
    while True:
        if (OUT / 'PAUSE').exists():
            return
        with (OUT/'dispatch.lock').open('a+b') as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                if not sidecar:
                    return
                time.sleep(5)
                continue
            if not STATE.exists():
                if not (OUT/'pilot-approved').is_file():
                    return
                state={'ticket':TICKET}
                save(state,'claude-ready')
            state=read(STATE)
            if state['ticket']!=TICKET:
                raise RuntimeError('Unknown ticket')
            phase=state['phase']
            if phase=='claude-ready':
                claude(state)
            elif phase=='gemini-ready' and sidecar:
                gemini(state)
            elif phase=='gemini-in-flight':
                check_gemini(state)
            elif phase=='needs-operator' and state.get('notice','').startswith('Failed to authenticate: OAuth session expired'):
                next_phase = 'awaiting-claude-login' if state.get('claudePendingAuth') else 'gemini-ready'
                save(state,next_phase,claudePendingAuth=True,notice='Claude 登录需修复')
            elif phase=='awaiting-claude-login':
                marker=OUT/'claude-login.confirmed'
                if marker.exists() and state.get('lastLoginAttempt')!=marker.stat().st_mtime_ns:
                    save(state,'claude-ready',lastLoginAttempt=marker.stat().st_mtime_ns)
            elif phase in ('claude-quota','gemini-quota'):
                if time.time()>=state['resetAt']:
                    save(state, phase.replace('quota','ready'))
            elif phase not in ('gemini-ready',):
                return
        if not sidecar:
            return
        time.sleep(10)


if __name__ == '__main__':
    try:
        sidecar='--claude-only' not in sys.argv
        run(sidecar)
        if sidecar and STATE.exists() and read(STATE)['phase']=='complete':
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            import orders
            orders.serve()
    except Exception as exc:
        write(OUT/'worker-error.json', {'at':stamp(), 'error':str(exc)[:500]})
        raise

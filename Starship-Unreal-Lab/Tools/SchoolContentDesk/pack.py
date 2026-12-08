"""Package the desktop extension and exercise the packaged stdio entry in a disposable user profile."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DESK = ROOT/'交付包/学校Claude-内容工单'
OUT = DESK/'逐光工单-内容制作.mcpb'
for name in ('草稿','待审'):
    (DESK/name).mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT.with_suffix('.tmp'), 'w', zipfile.ZIP_DEFLATED) as archive:
    for name in ('manifest.json','server/index.js'):
        archive.write(HERE/name,name)
node = shutil.which("node")
with tempfile.TemporaryDirectory(prefix='zg-content-desk-') as temp:
    profile = Path(temp)
    app = profile/'extension'
    with zipfile.ZipFile(OUT.with_suffix('.tmp')) as archive:
        assert archive.testzip() is None
        archive.extractall(app)
    desk = profile/'Documents/ChatGPT/游戏/交付包/学校Claude-内容工单'
    (desk/'工单').mkdir(parents=True)
    shutil.copyfile(DESK/'工单/ZG-TEXT-001.json',desk/'工单/ZG-TEXT-001.json')
    for name in ('草稿','待审'):
        (desk/name).mkdir()
    env = dict(os.environ,USERPROFILE=str(profile),HOME=str(profile))
    entry = str(app/'server/index.js')
    hello = {'jsonrpc':'2.0','id':0,'method':'initialize','params':{'protocolVersion':'2025-06-18'}}
    listing = {'jsonrpc':'2.0','id':1,'method':'tools/list'}
    for launch in ([node,entry],[node,'-e','require(process.argv[1])',entry]):
        check = subprocess.run(launch, env=env, text=True, encoding='utf-8', capture_output=True,
                               input=json.dumps(hello)+'\n'+json.dumps(listing)+'\n', timeout=6, check=True)
        messages = [json.loads(line) for line in check.stdout.splitlines()]
        manifest=json.loads((app/'manifest.json').read_bytes())
        assert [m['id'] for m in messages]==[0,1] and messages[0]['result']['serverInfo']['version']==manifest['version']
        assert {t['name'] for t in messages[1]['result']['tools']}=={t['name'] for t in manifest['tools']}
    proc = subprocess.Popen([node,'-e','require(process.argv[1])',entry], env=env, stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
    sequence=0
    def rpc(method,params=None):
        global sequence
        sequence+=1
        proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':sequence,'method':method,'params':params or {}})+'\n')
        proc.stdin.flush()
        reply=json.loads(proc.stdout.readline())
        assert reply['id']==sequence
        return reply['result']
    def tool(name,args=None,fail=False):
        result=rpc('tools/call',{'name':name,'arguments':args or {}})
        assert bool(result.get('isError'))==fail,result
        return result if fail else json.loads(result['content'][0]['text'])
    try:
        assert rpc('initialize',{'protocolVersion':'2025-06-18'})['serverInfo']['version']==manifest['version']
        first={'title':'地点设定','text':'第一段  \r\n\r\n第二段。\n'}
        saved=tool('save_manuscript',first)
        assert tool('save_manuscript',first)==saved
        assert (desk/saved['file']).read_bytes()==first['text'].encode()
        second=tool('save_manuscript',dict(first,text='第二稿'))
        assert second['sha256']!=saved['sha256'] and len(list((desk/'自由稿').glob('*/原文.md')))==2
        assert tool('read_manuscript',{'title':first['title']})['text']=='第二稿'
        assert tool('read_manuscript',{'title':first['title'],'sha256':saved['sha256']})['text']==first['text']
        tool('save_manuscript',dict(first,title='../改写其他目录'),fail=True)
        job=tool('read_content_order')
        stem={'id':job['brief']['id'],'revision':job['revision']}
        rows=[dict(key=f['key'],text='离线检验样文') for f in job['brief']['fields']]
        assert stem['id']=='ZG-TEXT-001' and len(rows)==11
        tool('save_content_draft',dict(stem,entries=rows[:2]))
        assert tool('read_content_order')['draft']==rows[:2]
        tool('submit_content',dict(stem,entries=rows[:2]),fail=True)
        tool('submit_content',dict(stem,revision='old',entries=rows),fail=True)
        tool('read_content_order',{'id':'../外部'},fail=True)
        receipt=tool('submit_content',dict(stem,entries=rows))
        assert receipt==tool('submit_content',dict(stem,entries=rows))
        assert tool('read_content_order')['status']=='暂无待写工单'
        assert tool('read_content_order',{'id':stem['id']})==receipt
        rows[0]['text']='其他模拟稿'
        tool('submit_content',dict(stem,entries=rows),fail=True)
        assert len(list((desk/'待审').glob('*/文稿.json')))==1
        disk=json.loads(next((desk/'待审').glob('*/文稿.json')).read_text(encoding='utf-8'))
        assert disk['contentSha256']==receipt['sha256'] and disk['entries'][0]['text']=='离线检验样文'
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
OUT.with_suffix('.tmp').replace(OUT)
print("MCPB verified: direct and module-loaded initialization and listing, read, draft recovery, stale and incomplete rejection, delivery, replay and immutable receipt")
print("sha256",hashlib.sha256(OUT.read_bytes()).hexdigest())

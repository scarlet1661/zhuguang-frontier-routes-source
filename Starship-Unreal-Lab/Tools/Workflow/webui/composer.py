"""Keep project deep links working without adding a project tab to the workbench."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

SOURCE = Path("C:/Users/A/Documents/ChatGPT/AI/integration/unified-chat/unified-chat.js")
ORIGINAL = "380f85dc75f2707198b0cf7c9fd7b35bc4b68737436121a7e86405110fbe36b8"


def patch(source):
    def change(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError("unexpected composer version: " + before[:65])
        source = source.replace(before, after)
    change("  function savePreferences() {", """  const projectModel='zhuguang-dev-api';
  const projectURL='/?models='+projectModel+'&zg=1';
  function projectPage(){
    return new URLSearchParams(location.search).get('zg')==='1' ||
      (location.pathname.startsWith('/c/') && sessionStorage.getItem('zg.dev.chat')===location.pathname);
  }
  if(projectPage()){mode=preferredMode='project';hasChosenMode=true;}
  function savePreferences() {
    if(mode==='project')return '';""")
    change("    const next=core.selectWorkflow", """    if(nextMode==='project'){
      if(mode==='project')return '';
      if(location.pathname!=='/' || document.getElementById('chat-input')?.innerText?.trim()){
        window.open(projectURL,'_blank','noopener');return '';
      }
      history.replaceState(history.state,'',projectURL);
      mode=preferredMode='project';hasChosenMode=true;return '';
    }
    if(mode==='project'){
      sessionStorage.removeItem('zg.dev.chat');
      if(location.pathname==='/')history.replaceState(history.state,'','/');
    }
    const next=core.selectWorkflow""")
    change("    const profile=kind==='chat'?core.chatProfile", """    if(kind==='project')return {model:projectModel,video:false,shortName:'GPT-6.2 Astra · 高',name:'逐光开发 · OpenAI API',description:'本机工程'};
    const profile=kind==='chat'?core.chatProfile""")
    change("    if(core.chatProfiles.some(p=>p.model===id)) {", """    if(id===projectModel){
      mode=preferredMode='project';hasChosenMode=true;nativeSyncEnabled=true;render();return;
    }
    if(core.chatProfiles.some(p=>p.model===id)) {""")
    change("    const strategy=root.querySelector('[data-chat-strategy]');\n    strategy.value",
           "    root.querySelector('.zg-workflow-label').hidden=mode!=='project';\n    const strategy=root.querySelector('[data-chat-strategy]');\n    strategy.value")
    change("    modeButtons = [...root.querySelectorAll('[data-mode]')];", """    const badge=document.createElement('span');badge.className='luc-summary zg-workflow-label';
    badge.textContent='GPT-6.2 Astra · 高 · 逐光工程';badge.hidden=true;root.append(badge);
    modeButtons = [...root.querySelectorAll('[data-mode]')];""")
    change("    if (!nativeSyncEnabled || !core.eligible(body))", """    if(mode==='project' && !body?.task && !body?.__task__){
      if(!body || body.model!==projectModel)throw new Error('逐光 API 模型尚未选中，请刷新工作栏。');
      const payload={...body,tool_ids:['zhuguang_workspace'],background_tasks:{title_generation:false,tags_generation:false,follow_up_generation:false}};
      if(/^\\/c\\/[a-zA-Z0-9-]+$/.test(location.pathname))sessionStorage.setItem('zg.dev.chat',location.pathname);
      const options={...init,body:JSON.stringify(payload)};
      return input instanceof Request ? priorFetch.call(this,new Request(input,options)) : priorFetch.call(this,input,options);
    }
    if (!nativeSyncEnabled || !core.eligible(body))""")
    change("      lastPath = location.pathname; mode = preferredMode;", """      if(mode==='project' && lastPath==='/' && location.pathname.startsWith('/c/'))sessionStorage.setItem('zg.dev.chat',location.pathname);
      if(mode==='project' && !projectPage())preferredMode='chat';
      lastPath = location.pathname; mode = projectPage()?'project':preferredMode;""")
    change(".luc-modes{display:flex;align-items:center;gap:2px}",".luc-modes{display:flex;flex-wrap:wrap;align-items:center;gap:2px}")
    return source


def deploy():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest()=="137442113b4abf59aa86cc0cfb2ecfc9f2a52a1c71a1545932f4b8228e129d7a":
        modified = data.replace(b"GPT-6.2 Sol", "GPT-6.2 Astra · 高".encode())
    elif b"const projectModel=" in data:
        modified = data
    else:
        if hashlib.sha256(data).hexdigest() != ORIGINAL:
            raise ValueError("composer changed; compare the live source first")
        modified = patch(data.decode().replace("\r\n","\n")).encode()
    old_tab = "['game','游戏重建'],['project','逐光 API']].map".encode()
    tabs = "['game','游戏重建']].map".encode()
    if old_tab in modified:
        modified = modified.replace(old_tab, tabs, 1)
    if modified.count(tabs) != 1:
        raise ValueError("unrecognized workbench tab list")
    new_hash = hashlib.sha256(modified).hexdigest()[:12]
    with tempfile.TemporaryDirectory() as d:
        js = Path(d) / "local-unified-chat.js"
        js.write_bytes(modified)
        subprocess.run(["node","--check",str(js)],check=True)
        live = subprocess.check_output(["docker","exec","open-webui","cat","/app/build/local-unified-chat.js"])
        if hashlib.sha256(live).hexdigest() not in (ORIGINAL,hashlib.sha256(data).hexdigest(),hashlib.sha256(modified).hexdigest()):
            raise ValueError("runtime composer is newer")
        index = Path(d) / "index.html"
        subprocess.run(["docker","cp","open-webui:/app/build/index.html",str(index)],check=True)
        html, n = re.subn(rb'(/local-unified-chat.js\?v=)[a-f0-9]+',lambda m:m[1]+new_hash.encode(),index.read_bytes())
        if n != 1:
            raise ValueError("no unique script entry")
        index.write_bytes(html)
        for p in (js,index):
            subprocess.run(["docker","cp",str(p),"open-webui:/app/build/"+p.name],check=True)
        if modified != data:
            SOURCE.write_bytes(modified)
    print("Installed composer",new_hash)


if __name__ == "__main__":
    deploy()

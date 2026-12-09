"""Install the scoped workspace using the existing local Open WebUI Docker image."""
import ast
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2] if sys.platform == "win32" else None
DATA = Path("C:/AI/KnowledgeBase")
MODEL = "zhuguang-dev-api"
TOOL = "zhuguang_workspace"
BASE = "gpt-6.2-astra"


def docker(*args):
    return subprocess.check_output(["docker", *args], encoding="utf-8").strip()


def start_workspace():
    secret = DATA / ".zhuguang-workspace-key"
    if not secret.exists():
        with secret.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(40))
    network = "zhuguang-tools"
    if network not in docker("network","ls","--format","{{.Name}}").splitlines():
        docker("network","create","--internal",network)
    if docker("network","inspect",network,"--format","{{.Internal}}") != "true":
        raise RuntimeError("expected a private Docker network")
    nets = json.loads(docker("inspect","open-webui","--format","{{json .NetworkSettings.Networks}}"))
    if network not in nets:
        docker("network","connect",network,"open-webui")
    name = "zhuguang-workspace"
    mounts = {"/project/runtime": LAB / "Plugins/WayfarerRuntime/Source",
              "/project/server": LAB / "Server", "/project/handoff": LAB / "Docs/开发交接",
              "/project/helm": LAB / "Tools/K01HelmIntegration", "/project/freight": LAB / "Tools/SharedFreightLane",
              "/project/guide/helm-assembly.json": LAB / "Automation/Evidence/K01HelmIntegration/craft-r22/assembly.json",
              "/project/guide/helm-fit.json": LAB / "Automation/Evidence/K01HelmIntegration/native-r22/installed-fit.json",
              "/project/guide/design.md": LAB / "Docs/总体策划.md",
              "/project/guide/rules.md": LAB.parent / "AGENTS.md",
              "/project/guide/preferences.md": LAB / "Docs/用户长期约定与设计意向.md",
              "/project/guide/start.md": LAB / "Docs/开发入口.md",
              "/project/guide/version.md": LAB / "Docs/当前版本.md",
              "/opt/zg.py": HERE / "workspace.py", "/run/zg-key": secret}
    args = []
    for target, source in mounts.items():
        if not source.exists():
            raise FileNotFoundError(source)
        ro = "" if target in ("/project/runtime","/project/server","/project/handoff","/project/helm","/project/freight") else ",readonly"
        args += ["--mount", f"type=bind,source={source},target={target}{ro}"]
    if name not in docker("ps","-a","--format","{{.Names}}").splitlines():
        image = docker("inspect","open-webui","--format","{{.Image}}")
        docker("run","-d","--name",name,"--network",network,"--restart","unless-stopped",
               "--read-only","--cap-drop","ALL","--security-opt","no-new-privileges",
               "--memory","128m","--pids-limit","24","--health-cmd",
               "python -c \"import socket; socket.create_connection(('127.0.0.1',8104),3).close()\"",
               *args,"--entrypoint","python",image,"-B","/opt/zg.py")
    else:
        configured = json.loads(docker("inspect", name, "--format", "{{json .Mounts}}"))
        if {m["Destination"] for m in configured} != set(mounts):
            raise RuntimeError("workspace container has different mounts")
        docker("restart", name)


def install_preset(code):
    methods = next(n for n in ast.parse(code).body if isinstance(n, ast.ClassDef)).body
    specs = []
    for method in methods:
        args = method.args.args
        fields = {p.arg: {"type": "integer" if p.annotation.id == "int" else "string"}
                  for p in args if p.arg not in ("self","__user__")}
        required = [p.arg for p in args[:len(args)-len(method.args.defaults)] if p.arg in fields]
        specs.append(dict(name=method.name,description=ast.get_docstring(method),
                          parameters=dict(type="object", properties=fields, required=required)))
    stamp = int(time.time())
    system = ("你在开发《逐光：边境航线》。进入工程先用 read_file 读 handoff/当前.md 和 guide/rules.md，按需要查 guide/preferences.md，"
              "按实际文件继续；runtime 为 Unreal 客户端插件源码，server 为货运服务端，handoff 为共用交接。"
              "有授权就用 edit_file 实际写入，写后重读。每次有效修改更新 handoff/当前.md 的改动、验证和下一步。"
              "Windows 客户端编译、GPU 实拍和发布留给 Codex，按实测区分已实现和已验证。")
    with sqlite3.connect("/app/backend/data/webui.db", timeout=15) as db:
        db.execute("begin immediate")
        # The official connection was set up for this project. Only its transport
        # changes; local providers and their credentials stay in their own slots.
        endpoints = json.loads(db.execute("select value from config where key='openai.api_base_urls'").fetchone()[0])
        index = next(i for i,u in enumerate(endpoints) if u.rstrip("/")=="https://api.openai.com/v1")
        configs = json.loads(db.execute("select value from config where key='openai.api_configs'").fetchone()[0])
        configs.setdefault(str(index),{})["api_type"]="responses"
        db.execute("update config set value=? where key='openai.api_configs'",(json.dumps(configs),))
        users = db.execute("select id from user where role='admin'").fetchall()
        if len(users) != 1:
            raise RuntimeError("requires the local owner's unique admin account")
        uid = users[0][0]
        for table, key in (("tool",TOOL),("model",MODEL)):
            row = db.execute(f"select user_id from {table} where id=?", (key,)).fetchone()
            if row and row[0] != uid:
                raise ValueError("occupied ID")
        db.execute("""insert into tool(id,user_id,name,content,specs,meta,created_at,updated_at,is_active)
            values(?,?,?,?,?,?,?,?,1) on conflict(id) do update set content=excluded.content,
            specs=excluded.specs,meta=excluded.meta,updated_at=excluded.updated_at,is_active=1""",
            (TOOL,uid,"逐光工程",code,json.dumps(specs),json.dumps({"description":"读写《逐光》源码和跨端交接"}),stamp,stamp))
        db.execute("""insert into model(id,user_id,base_model_id,name,params,meta,created_at,updated_at,is_active)
            values(?,?,?,?,?,?,?,?,1) on conflict(id) do update set base_model_id=excluded.base_model_id,
            params=excluded.params,meta=excluded.meta,updated_at=excluded.updated_at,is_active=1""",
            (MODEL,uid,BASE,"逐光开发 · OpenAI API",json.dumps(dict(system=system,function_calling="native",
                 custom_params={"reasoning":{"effort":"high"}})),
             json.dumps(dict(toolIds=[TOOL],description="GPT-6.2 Astra · 高推理 · 共享本机工程与进度")),stamp,stamp))


if __name__ == "__main__":
    if sys.platform == "linux":
        install_preset(sys.stdin.read())
    else:
        start_workspace()
        subprocess.run(["docker","cp",str(Path(__file__)),"open-webui:/tmp/zg-install.py"],check=True)
        try:
            subprocess.run(["docker","exec","-i","open-webui","python","/tmp/zg-install.py"],
                           input=(HERE/"tool.py").read_bytes(),check=True)
        finally:
            docker("exec","open-webui","rm","-f","/tmp/zg-install.py")
        print("逐光工程与工作区预设已安装")

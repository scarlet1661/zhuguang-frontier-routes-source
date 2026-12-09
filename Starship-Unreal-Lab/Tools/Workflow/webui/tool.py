"""title: 逐光工程
description: Read the live workspace and edit project text with version checks.
"""
import json
import re
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

MODEL_ID = "zhuguang-dev-api"


def webui_matches(query, user_id, db):
    term = query.strip().casefold()
    if len(term) > 120:
        raise ValueError("检索词最长 120 字")
    result = []
    for chat_id, raw in db.execute("select id,chat from chat where user_id=? and instr(chat,?)>0 order by updated_at desc",(user_id,MODEL_ID)):
        history = json.loads(raw).get("history") or {}
        nodes = history.get("messages",{})
        cursor = history.get("currentId")
        seen = set()
        while cursor in nodes and cursor not in seen:
            seen.add(cursor)
            answer = nodes[cursor]
            cursor = answer.get("parentId")
            if answer.get("role") != "assistant" or answer.get("model") != MODEL_ID:
                continue
            for item in (answer,nodes.get(cursor,{})):
                body = item.get("content")
                if not isinstance(body,str) or item.get("role") not in ("user","assistant"):
                    continue
                # WebUI can serialize tool output and intermediate thinking in display HTML.
                body = re.sub(r"<details\b.*?(?:</details>|$)|<think>.*?(?:</think>|$)","",body,flags=re.S|re.I)
                body = re.sub(r"(?i)(?:sk-|github_pat_|gh[pousr]_|AIza|Bearer\s+)[A-Za-z0-9_./+=-]{12,}|(?:api[_ -]?key|password|access[_ -]?token|密钥|密码)\s*[:=：]\s*[\"']?[^\s\"']{8,}", "[已隐去]",body)
                start = body.casefold().find(term)
                if start >= 0:
                    result.append(dict(chat=chat_id,role=item["role"],time=item.get("timestamp"),excerpt=body[max(0,start-90):start+280]))
                if len(result) == 8:
                    return result
    return result


def request(action, data, user):
    if not user or user.get("role") != "admin":
        return "此工具仅供本机管理员使用"
    token = Path("/app/backend/data/.zhuguang-workspace-key").read_text().strip()
    req = urllib.request.Request("http://zhuguang-workspace:8104/" + action,
        data=json.dumps(data).encode(), headers={"Authorization":"Bearer "+token,
        "Content-Type":"application/json"})
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with client.open(req, timeout=10) as response:
            return response.read().decode()
    except urllib.error.HTTPError as error:
        return error.read().decode()


class Tools:
    def project_context(self, __user__: dict = None) -> str:
        """读取最新共享交接、项目规则和注明采集时间的协作状态。"""
        return request("context", {}, __user__)

    def search_context(self, query: str = "", source: str = "codex", __user__: dict = None) -> str:
        """按关键词回查本项目来源：codex 为用户原话与最终答复，webui 为当前用户的逐光 API 对话。留空取最近记录；guide 按关键词查开发与验收文档。"""
        if source == "webui":
            if not __user__ or __user__.get("role") != "admin":
                return "此工具仅供本机管理员使用"
            with sqlite3.connect("file:/app/backend/data/webui.db?mode=ro",uri=True) as db:
                return json.dumps(webui_matches(query,__user__["id"],db),ensure_ascii=False)
        return request("search", {"query":query,"source":source}, __user__)

    def list_files(self, path: str = "", __user__: dict = None) -> str:
        """列出工程相对目录。空路径列出可用根。"""
        return request("list", {"path":path}, __user__)

    def read_file(self, path: str, start: int = 1, count: int = 100, __user__: dict = None) -> str:
        """读取 UTF-8 源码、规则或交接，返回行数、内容和当前 SHA-256。"""
        return request("read", {"path":path,"start":start,"count":count}, __user__)

    def edit_file(self, path: str, expected: str, old: str, new: str, __user__: dict = None) -> str:
        """用读到的 SHA-256 把唯一 old 片段替换为 new。新文件用 expected=new、old 为空。"""
        return request("edit", {"path":path,"expected":expected,"old":old,"new":new}, __user__)

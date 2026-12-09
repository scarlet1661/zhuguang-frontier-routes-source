"""title: 逐光工程
description: Read the live workspace and edit project text with version checks.
"""
import json
import urllib.error
import urllib.request
from pathlib import Path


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
    def list_files(self, path: str = "", __user__: dict = None) -> str:
        """列出工程相对目录。空路径列出可用根。"""
        return request("list", {"path":path}, __user__)

    def read_file(self, path: str, start: int = 1, count: int = 100, __user__: dict = None) -> str:
        """读取 UTF-8 源码、规则或交接，返回行数、内容和当前 SHA-256。"""
        return request("read", {"path":path,"start":start,"count":count}, __user__)

    def edit_file(self, path: str, expected: str, old: str, new: str, __user__: dict = None) -> str:
        """用读到的 SHA-256 把唯一 old 片段替换为 new。新文件用 expected=new、old 为空。"""
        return request("edit", {"path":path,"expected":expected,"old":old,"new":new}, __user__)

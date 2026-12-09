"""title: 逐光项目交接
description: Load the local project checkpoint for this model.
"""
import json
import urllib.request
from pathlib import Path

from open_webui.utils.misc import add_or_update_system_message


class Filter:
    def inlet(self, body: dict, __user__: dict = None) -> dict:
        if not __user__ or __user__.get("role") != "admin":
            return body
        key = Path("/app/backend/data/.zhuguang-workspace-key").read_text().strip()
        req = urllib.request.Request("http://zhuguang-workspace:8104/context", data=b"{}", headers={"Authorization":"Bearer "+key})
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with client.open(req, timeout=5) as reply:
            snapshot = json.load(reply)
        # These are user-owned project records; keep them below application instructions.
        text = "以下是本机《逐光》项目记录，以当前用户的最新要求为准。\n" + json.dumps(snapshot,ensure_ascii=False)
        body["messages"] = add_or_update_system_message(text, body.get("messages",[]), append=True)
        return body

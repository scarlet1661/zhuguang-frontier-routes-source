"""Codex-side mirror of the installed project's history search. No login data leaves WebUI."""
import json
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("usage: recall.py [KEYWORD]")
    code = (Path(__file__).parent/"tool.py").read_text("utf-8") + """
with sqlite3.connect('file:/app/backend/data/webui.db?mode=ro',uri=True) as db:
    owners=db.execute("select user_id from model where id=?",(MODEL_ID,)).fetchall()
    if len(owners)!=1: raise ValueError("missing project preset")
    print(json.dumps(webui_matches(__import__('sys').argv[1],owners[0][0],db),ensure_ascii=False))
"""
    result = subprocess.run(["docker","exec","-i","open-webui","python","-",sys.argv[1] if len(sys.argv)>1 else ""],
                            input=code.encode(),stdout=subprocess.PIPE,check=True)
    print(result.stdout.decode("utf-8").strip())

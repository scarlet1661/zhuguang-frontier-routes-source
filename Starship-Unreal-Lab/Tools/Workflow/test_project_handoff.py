"""Exercise handoffs without starting Claude, opening a game or using real chats."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import claude_session_rules as hooks
import project_handoff as shared
from opencode import recall
from history import public_text


class SharedContext(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.page = self.root/"current.md"
        self.page.write_text(f"{shared.START}\ncurrent only\n{shared.END}\nold status",encoding="utf8")
        self.enterContext(patch.object(shared,"PAGE",self.page))
        self.enterContext(patch.object(shared,"DESKTOP",self.root))
        self.enterContext(patch.object(hooks,"SEEN",self.root/"seen.json"))

    def test_session_resume_and_incremental_changes(self):
        self.enterContext(patch.object(shared,"latest_turns",return_value=[]))
        start = hooks.changes(True)
        self.assertIn("current only",start)
        self.assertNotIn("old status",start)
        self.assertEqual(hooks.changes(False),"")
        self.page.write_text(self.page.read_text(encoding="utf8").replace("current only","owner changed"),encoding="utf8")
        self.assertIn("owner changed",hooks.changes(False))
        self.assertEqual(hooks.changes(False),"")
        (self.root/"PAUSE").touch()
        self.assertIn('"paused": true',hooks.changes(False))
        self.assertIn("owner changed",hooks.changes(True))
        self.assertEqual(hooks.run({"session_id":"other"},"--changes"),"")

    def test_desktop_only_public_messages_incremental_paging(self):
        self.enterContext(patch.object(Path,"home",return_value=self.root))
        self.enterContext(patch.object(recall,"LAB",Path("test")))
        self.enterContext(patch.object(recall,"CLAUDE_INDEX",self.root/"visible.sqlite"))
        log = self.root/".claude/projects/test"/(recall.MAIN_CLAUDE+".jsonl")
        log.parent.mkdir(parents=True)
        long_text = "字"*4005
        base = dict(type="assistant",sessionId=recall.MAIN_CLAUDE,cwd="test",timestamp="01",
                    message=dict(role="assistant",stop_reason="end_turn",content=[
                        {"type":"thinking","thinking":"private"},{"type":"text","text":long_text}]))
        records = [base,dict(base,timestamp="02",isMeta=True),dict(base,timestamp="03",isSidechain=True),
                   dict(base,timestamp="04",cwd="unrelated"),dict(base,timestamp="05",sessionId="unrelated"),
                   dict(base,timestamp="06",message=dict(base["message"],content=[dict(type="tool_result",content="private")])),
                   dict(base,timestamp="07")]
        log.write_bytes("\n".join(json.dumps(x,ensure_ascii=False) for x in records).encode())
        self.assertEqual([r["time"] for r in recall.recall("claude","")],["01"])
        first = recall.read_turn("claude","01","assistant")
        last = recall.read_turn("claude","01","assistant",first["nextOffset"])
        self.assertEqual(first["text"]+last["text"],long_text)
        with log.open("ab") as f:
            f.write(b"\n")
        self.assertEqual([r["time"] for r in recall.recall("claude","")],["07","01"])
        self.assertEqual([r["time"] for r in recall.recall("claude","",before="07")],["01"])
        self.assertEqual(recall.recall("claude","private"),[])

    def test_context_packets_never_appear_as_player_decisions(self):
        def event(text):
            message = dict(type="message",role="user",content=[dict(type="input_text",text=text)])
            row = dict(timestamp="now",type="response_item",payload=message)
            return (json.dumps(row,separators=(",",":"))+"\n").encode()
        for text in ("<codex_internal_context source=auto>", "<external_codex_apps_selected>", "<heartbeat>"):
            self.assertIsNone(public_text(event(text)))
        self.assertEqual(public_text(event("本轮暂停")),("now","user","本轮暂停"))
        self.assertNotIn("0123456789",public_text(event("密码=0123456789"))[2])


if __name__ == "__main__":
    unittest.main()

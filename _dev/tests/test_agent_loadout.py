"""Agent Loadout: scan, switch, trash and server checks against a throwaway home folder."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "agent-loadout" / "scripts" / "console.py"

DRIVER = r'''
import importlib.util, json, sys, threading, urllib.request, urllib.error
sys.dont_write_bytecode = True
if "noyaml" in sys.argv: sys.modules["yaml"] = None
spec = importlib.util.spec_from_file_location("console", sys.argv[1])
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def one(name): return next(i for i in c.scan()["items"] if i["name"] == name)
out = {"errors": [a["error"] for a in c.scan()["agents"]]}
s = one("folded"); out["folded"] = s["description"]; out["uses"] = s["uses"]
out["h_off"] = one("h-off")["enabled"]; out["h_on"] = one("h-on")["enabled"]
before = c.HERMES.joinpath("config.yaml").read_bytes()
assert c.act(one("h-on")["id"], "disable")[0]; out["h_on_after"] = one("h-on")["enabled"]
assert c.act(one("h-on")["id"], "enable")[0]
out["hermes_same"] = c.HERMES.joinpath("config.yaml").read_bytes() == before
assert c.act(one("folded")["id"], "disable")[0]; out["off"] = one("folded")["state"]
assert c.act(one("folded")["id"], "enable")[0]
assert c.act(one("folded")["id"], "delete")[0]
out["gone"] = not any(i["name"] == "folded" for i in c.scan()["items"])
assert c.restore(c.list_trash()[0]["id"])[0]; out["back"] = one("folded")["enabled"]
out["summary"] = c.summary()
c.PORT = 0
srv = c.ThreadingHTTPServer(("127.0.0.1", 0), c.Handler); c.PORT = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{c.PORT}"; out["running"] = c.already_running(url)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def code(headers):
    try: return op.open(urllib.request.Request(url + "/api/scan", headers=headers)).status
    except urllib.error.HTTPError as e: return e.code
out["codes"] = [code({}), code({"Origin": "https://evil.example"}), code({"Host": "evil.example"})]
print(json.dumps(out))
'''


class AgentLoadoutTests(unittest.TestCase):
    def check(self, *flags):
        with tempfile.TemporaryDirectory(prefix="agent-loadout-test-") as tmp:
            home = Path(tmp)

            def put(rel, text):
                path = home / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")

            hermes = "AppData/Local/hermes" if os.name == "nt" else ".hermes"
            put(".claude/skills/folded/SKILL.md", "---\nname: folded\ndescription: >-\n  First line\n  second line.\n---\nbody\n")
            put(".claude/projects/p/s.jsonl", json.dumps({"timestamp": "2026-01-01T00:00:00Z", "message": {"content": [
                {"type": "tool_use", "name": "Skill", "input": {"skill": "folded"}}]}}) + "\n")
            for name in ("h-on", "h-off"):
                put(f"{hermes}/skills/{name}/SKILL.md", f"---\nname: {name}\ndescription: x\n---\n")
            put(f"{hermes}/config.yaml", "model: x\nskills:\n  disabled:\n    - h-off\nplugins:\n  enabled: []\n")
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, LOCALAPPDATA=str(home / "AppData/Local"))
            run = subprocess.run([sys.executable, "-c", DRIVER, str(SCRIPT), *flags], env=env, text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            out = json.loads(run.stdout.splitlines()[-1])
        self.assertEqual(out["errors"], [None] * 3)
        self.assertEqual(out["folded"], "First line second line.")
        self.assertEqual(out["uses"], 1)
        self.assertEqual((out["h_off"], out["h_on"], out["h_on_after"]), (False, True, False))
        self.assertTrue(out["hermes_same"] and out["gone"] and out["back"] and out["running"])
        self.assertEqual(out["off"], "off")
        self.assertEqual(out["codes"], [200, 403, 403])
        self.assertIn("h-on", out["summary"])

    def test_without_pyyaml(self):
        self.check("noyaml")

    def test_with_pyyaml(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML not installed")
        self.check()


if __name__ == "__main__":
    unittest.main()

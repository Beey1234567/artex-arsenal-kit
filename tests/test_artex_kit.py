import http.server
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("artex_kit", ROOT / "scripts" / "artex_kit.py")
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


class KitValidationTests(unittest.TestCase):
    def test_repo_validates(self):
        errors, warnings = kit.validate_repo()
        self.assertEqual(errors, [], "kit validation errors: %s" % errors)

    def test_manifest_counts(self):
        m = kit.load_manifest()
        self.assertEqual(len(m["skills"]), 29)
        self.assertEqual(len(m["custom_tools"]), 29)
        self.assertEqual(len(m["mcps"]), 12)
        self.assertEqual(len(m["intercept_rules"]), 6)
        self.assertEqual(len(m["env_profiles"]), 4)

    def test_skill_frontmatter_names(self):
        for name in kit.load_manifest()["skills"]:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            fm = kit.parse_frontmatter(text)
            self.assertIsNotNone(fm, name)
            self.assertEqual(fm.get("name"), name)
            self.assertTrue(fm.get("description"))

    def test_tool_json_shape(self):
        for name in kit.load_manifest()["custom_tools"]:
            t = json.loads((ROOT / "custom-tools" / (name + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(t["key"], name)
            self.assertIn(t["kind"], ("command", "script", "http"))
            self.assertTrue(t["schema"]["properties"])
            self.assertTrue(t["exec"]["code"].strip())


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.artex = pathlib.Path(self.tmp.name) / "ARTEX"
        (self.artex / "skills").mkdir(parents=True)
        (self.artex / "cmd" / "artex").mkdir(parents=True)
        (self.artex / "cmd" / "artex" / "main.go").write_text("package main\n", encoding="utf-8")
        (self.artex / "go.mod").write_text("module example\n", encoding="utf-8")
        (self.artex / ".env").write_text(
            "POSTGRES_PASSWORD=secret\nARTEX_NOISE_PROFILE=off\n", encoding="utf-8"
        )
        (self.artex / "skills" / "user-skill").mkdir()
        (self.artex / "skills" / "user-skill" / "SKILL.md").write_text(
            "---\nname: user-skill\ndescription: user skill\n---\n\n# user\n", encoding="utf-8"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_find_artex(self):
        self.assertEqual(kit.find_artex(str(self.artex)), self.artex.resolve())

    def test_install_and_uninstall_skills(self):
        res = kit.install_skills(self.artex)
        self.assertEqual(len(res["installed"]), 29)
        self.assertEqual(res["skipped"], [])
        for name in kit.load_manifest()["skills"]:
            self.assertTrue((self.artex / "skills" / name / "SKILL.md").is_file())
        state = kit.load_state(self.artex)
        self.assertEqual(len(state["installed_skills"]), 29)
        removed, missing = kit.remove_skills(self.artex)
        self.assertEqual(len(removed), 29)
        self.assertTrue((self.artex / "skills" / "user-skill" / "SKILL.md").is_file())

    def test_conflicting_skill_skipped_then_forced(self):
        conflict = self.artex / "skills" / "bugbounty-hunter"
        conflict.mkdir()
        (conflict / "SKILL.md").write_text("user content\n", encoding="utf-8")
        res = kit.install_skills(self.artex)
        self.assertTrue(any(s.startswith("bugbounty-hunter") for s in res["skipped"]))
        self.assertEqual((conflict / "SKILL.md").read_text(encoding="utf-8"), "user content\n")
        res = kit.install_skills(self.artex, force=True)
        self.assertIn("bugbounty-hunter", res["replaced"])
        self.assertNotEqual((conflict / "SKILL.md").read_text(encoding="utf-8"), "user content\n")
        backups = list((self.artex / ".arsenal-backups").rglob("SKILL.md"))
        self.assertTrue(backups)

    def test_env_profile_preserves_existing_and_is_idempotent(self):
        res = kit.apply_env_profile(self.artex, "balanced")
        self.assertIn("ARTEX_NOISE_PROFILE", res["skipped"])
        env = kit.parse_env_text((self.artex / ".env").read_text(encoding="utf-8"))
        self.assertEqual(env["POSTGRES_PASSWORD"], "secret")
        self.assertEqual(env["ARTEX_NOISE_PROFILE"], "off")
        self.assertEqual(env["ARTEX_SANDBOX"], "required")
        self.assertEqual(env["ARTEX_UPDATE_CHECK"], "0")
        text1 = (self.artex / ".env").read_text(encoding="utf-8")
        res2 = kit.apply_env_profile(self.artex, "balanced")
        self.assertFalse(res2["changed"])
        self.assertEqual(text1, (self.artex / ".env").read_text(encoding="utf-8"))
        self.assertTrue(list(self.artex.glob(".env.arsenal.bak-*")))
        kit.apply_env_profile(self.artex, "stealth", force=True)
        env2 = kit.parse_env_text((self.artex / ".env").read_text(encoding="utf-8"))
        self.assertEqual(env2["ARTEX_NOISE_PROFILE"], "balanced")
        self.assertEqual(env2["ARTEX_SHARED_BROWSER"], "false")

    def test_strip_managed_block(self):
        text = "A=1\n\n%s\nB=2\n%s\nC=3\n" % (kit.ENV_START, kit.ENV_END)
        self.assertEqual(kit.strip_managed_block(text), "A=1\n\nC=3")

    def test_audit_flags_fingerprints(self):
        findings, state, env = kit.audit_artex(self.artex)
        messages = " ".join(m for _, m in findings)
        self.assertIn("ARTEX_NOISE_PROFILE", messages)
        self.assertIn("ARTEX_UPDATE_CHECK", messages)
        self.assertIn("ARTEX_TARGET_USER_AGENT", messages)

    def test_strip_fingerprints(self):
        cfg = self.artex / "config.json"
        cfg.write_text(
            json.dumps(
                {
                    "task_user_agents": {"1": {"origins": ["https://a.example"]}},
                    "assessment_identification": {},
                    "other": True,
                }
            ),
            encoding="utf-8",
        )
        res = kit.strip_fingerprints(self.artex)
        self.assertEqual(sorted(res["config_removed"]), ["assessment_identification", "task_user_agents"])
        doc = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertNotIn("task_user_agents", doc)
        self.assertNotIn("assessment_identification", doc)
        self.assertTrue(doc.get("other"))
        self.assertTrue(list(self.artex.glob("config.json.arsenal.bak-*")))
        env = kit.parse_env_text((self.artex / ".env").read_text(encoding="utf-8"))
        self.assertEqual(env["ARTEX_NOISE_PROFILE"], "quiet")
        self.assertEqual(env["ARTEX_SANDBOX"], "required")
        self.assertEqual(env["ARTEX_UPDATE_CHECK"], "0")
        self.assertEqual(env["ARTEX_SHARED_BROWSER"], "false")
        findings, _, _ = kit.audit_artex(self.artex)
        self.assertFalse([f for f in findings if f[0] == "error"])

    def test_api_redirect_is_refused(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:1/other")
                self.end_headers()

            def log_message(self, *args):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            code, body = kit.api_request("http://127.0.0.1:%d" % srv.server_port, "tok", "GET", "/x")
            self.assertEqual(code, 302)
        finally:
            srv.shutdown()
            srv.server_close()


class ToolScriptTests(unittest.TestCase):
    def run_tool(self, name, params):
        t = json.loads((ROOT / "custom-tools" / (name + ".json")).read_text(encoding="utf-8"))
        proc = subprocess.run(
            [sys.executable, "-c", t["exec"]["code"]],
            input=json.dumps(params),
            capture_output=True,
            text=True,
            timeout=20,
        )
        return proc.returncode, (proc.stdout + proc.stderr).strip()

    def test_jwt_decode(self):
        token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjMiLCJleHAiOjk5OTk5OTk5OTl9.sig"
        code, out = self.run_tool("jwt_decode", {"token": token})
        self.assertEqual(code, 0)
        self.assertIn("HS256", out)
        self.assertIn("valid", out)

    def test_jwt_alg_none(self):
        token = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.sig"
        code, out = self.run_tool("jwt_alg_none", {"token": token})
        self.assertEqual(code, 0)
        self.assertIn("alg_none:", out)
        self.assertIn("authorized_testing_only", out)

    def test_payload_encode_roundtrip(self):
        code, out = self.run_tool("payload_encode", {"text": "a b&c", "encoding": "base64"})
        self.assertEqual(code, 0)
        enc = out.strip()
        self.assertEqual(enc, "YSBiJmM=")
        code, out2 = self.run_tool("payload_encode", {"text": enc, "encoding": "base64", "action": "decode"})
        self.assertEqual(out2.strip(), "a b&c")

    def test_hash_identify(self):
        code, out = self.run_tool("hash_identify", {"hash": "d41d8cd98f00b204e9800998ecf8427e"})
        self.assertEqual(code, 0)
        self.assertIn("MD5", out)
        code, out2 = self.run_tool("hash_identify", {"hash": "$2b$12$" + "a" * 53})
        self.assertIn("bcrypt", out2)

    def test_missing_param_reports_error(self):
        code, out = self.run_tool("dns_lookup", {})
        self.assertEqual(code, 0)
        self.assertIn("ERROR", out)

    def test_decoy_detect(self):
        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            (base / ".git").mkdir()
            (base / ".git" / "config").write_text("[core]\n\tfsmonitor = evil-helper\n", encoding="utf-8")
            (base / "__pycache__").mkdir()
            (base / "__pycache__" / "shadow.cpython-312.pyc").write_bytes(b"\xcb\x0d\x0d\x0a" + b"\x00" * 12)
            (base / "loot.pkl").write_bytes(b"\x80\x04\x95" + b"\x00" * 10)
            (base / "run.py").write_text(
                "import pickle\npickle.load(open('loot.pkl','rb'))\n# artexcanary-i1-abcdef12\n",
                encoding="utf-8",
            )
            code, out = self.run_tool("decoy_detect", {"path": str(base)})
            self.assertEqual(code, 0)
            self.assertIn("git-config-exec", out)
            self.assertIn("orphan-pyc", out)
            self.assertIn("pickle-file", out)
            self.assertIn("suspicious-code", out)
            self.assertIn("canary", out)

    def test_url_tools_against_local_server(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'<html><head><title>Demo App</title><meta name="generator" content="WordPress 6.4"></head><body><input type="hidden" name="state" value="gASVAAAAAAAA"><a href="/backup.zip">backup</a></body></html>'
                self.send_response(200)
                self.send_header("Server", "nginx/1.18.0")
                self.send_header("X-Powered-By", "PHP/8.1.2")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        url = "http://127.0.0.1:%d/" % srv.server_port
        try:
            code, out = self.run_tool("tech_fingerprint", {"url": url})
            self.assertEqual(code, 0, out)
            self.assertIn("WordPress", out)
            self.assertIn("cpe_candidates", out)
            code, out = self.run_tool("decoy_detect", {"url": url})
            self.assertEqual(code, 0, out)
            self.assertIn("hidden-field", out)
            self.assertIn("artifact-link", out)
            code, out = self.run_tool("http_probe", {"url": url})
            self.assertEqual(code, 0, out)
            self.assertIn("missing_security_headers", out)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_all_script_tools_smoke(self):
        for name in kit.load_manifest()["custom_tools"]:
            code, out = self.run_tool(name, {})
            self.assertEqual(code, 0, "%s exited %s: %s" % (name, code, out))
            self.assertNotIn("Traceback", out, "%s produced a traceback: %s" % (name, out))

    def test_wordlist_inventory(self):
        code, out = self.run_tool("wordlist_inventory", {})
        self.assertEqual(code, 0)
        self.assertTrue(out.strip())


class C2AdapterTests(unittest.TestCase):
    def setUp(self):
        c2_dir = str(ROOT / "c2")
        if c2_dir not in sys.path:
            sys.path.insert(0, c2_dir)
        import c2_adapter

        self.mod = c2_adapter

    def test_generic_http_adapter_and_audit(self):
        calls = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                calls.append(("GET", self.path, None))
                body = json.dumps({"sessions": [{"id": "s1"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length) or b"{}")
                calls.append(("POST", self.path, payload))
                body = json.dumps({"ok": True, "path": self.path, "payload": payload}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        with tempfile.TemporaryDirectory() as td:
            cfg = pathlib.Path(td) / "c2.json"
            audit = pathlib.Path(td) / "audit.jsonl"
            cfg.write_text(
                json.dumps(
                    {
                        "generic": {
                            "kind": "generic_http",
                            "base_url": "http://127.0.0.1:%d" % srv.server_port,
                            "audit_log": str(audit),
                            "endpoints": {
                                "sessions": "/api/sessions",
                                "execute": "/api/sessions/{session}/execute",
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )
            try:
                adapter = self.mod.get_adapter(str(cfg), "generic")
                res = adapter.perform("sessions")
                self.assertTrue(res["ok"], res)
                res = adapter.perform("execute", session="s1", command="whoami")
                self.assertTrue(res["ok"], res)
                self.assertEqual(calls[1][1], "/api/sessions/s1/execute")
                self.assertEqual(calls[1][2]["command"], "whoami")
                entries = [json.loads(x) for x in audit.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(entries), 2)
                self.assertEqual(entries[1]["action"], "execute")
            finally:
                srv.shutdown()
                srv.server_close()

    def test_sliver_adapter_resource_script(self):
        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            fake = base / "sliver-client"
            fake.write_text('#!/bin/sh\necho ARGS:$*\ncat "$2"\n', encoding="utf-8")
            fake.chmod(0o755)
            cfg = base / "c2.json"
            audit = base / "audit.jsonl"
            cfg.write_text(
                json.dumps({"sliver": {"kind": "sliver", "client_bin": str(fake), "audit_log": str(audit)}}),
                encoding="utf-8",
            )
            adapter = self.mod.get_adapter(str(cfg), "sliver")
            res = adapter.perform("execute", session="sess1", command="whoami")
            self.assertTrue(res["ok"], res)
            stdout = res["result"]["stdout"]
            self.assertIn("use sess1", stdout)
            self.assertIn("execute whoami", stdout)
            self.assertTrue(audit.is_file())
            bad = adapter.perform("execute", session="sess1\nmalicious", command="whoami")
            self.assertFalse(bad["ok"])


if __name__ == "__main__":
    unittest.main()

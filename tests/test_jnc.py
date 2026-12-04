"""Offline unit tests for jnc: no Ollama, OpenCode or network needed."""
import importlib.machinery
import importlib.util
import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def load_jnc(config_home):
    os.environ["XDG_CONFIG_HOME"] = config_home
    loader = importlib.machinery.SourceFileLoader("jnc", str(ROOT / "jnc"))
    spec = importlib.util.spec_from_loader("jnc", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class JncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self._env = dict(os.environ)
        for k in list(os.environ):
            if k.startswith(("JARVIS_", "JNC_", "OLLAMA_", "MAC_", "HOME_ASSISTANT_")) or k.endswith("_PC_IP"):
                del os.environ[k]
        self.jnc = load_jnc(str(self.home))

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        self.tmp.cleanup()

    def write_config(self, text):
        self.jnc.CFG_DIR.mkdir(parents=True, exist_ok=True)
        self.jnc.CFG_FILE.write_text(text, encoding="utf-8")

    def test_env_parsing(self):
        f = self.home / "x.env"
        f.write_text('# c\nexport A=1\nB="two words"  # note\nC=3 # trailing\nD=\'q\'\nnoequals\n')
        self.assertEqual(self.jnc.load_env_file(f), {"A": "1", "B": "two words", "C": "3", "D": "q"})

    def test_precedence_env_file_config_environment(self):
        jarvis_env = self.home / "jarvis.env"
        jarvis_env.write_text("OLLAMA_HEAVY_URL=http://a:11434\nOLLAMA_HEAVY_FAST_MODEL=from-env-file\n")
        self.write_config(f"JARVIS_ENV={jarvis_env}\nOLLAMA_HEAVY_FAST_MODEL=from-config\n")
        cfg = self.jnc.load_config()
        self.assertEqual(cfg["OLLAMA_HEAVY_FAST_MODEL"], "from-config")
        os.environ["OLLAMA_HEAVY_FAST_MODEL"] = "from-environment"
        cfg = self.jnc.load_config()
        self.assertEqual(cfg["OLLAMA_HEAVY_FAST_MODEL"], "from-environment")
        self.assertEqual(cfg["OLLAMA_HEAVY_URL"], "http://a:11434")
        self.assertEqual(cfg["JNC_MAC_RESTORE"], "1")   # on by default with a Jarvis .env

    def test_defaults_without_env_file(self):
        self.write_config("OLLAMA_MAC_URL=http://m:11434/\nMAC_FAST_MODEL=qwen3:14b\n")
        cfg = self.jnc.load_config()
        self.assertEqual(cfg["JARVIS_DIR"], os.getcwd())
        self.assertEqual(cfg["JNC_MAC_RESTORE"], "0")
        opts = self.jnc.build_options(cfg)
        self.assertEqual(len(opts), 6)
        mac_fast = self.jnc.pick(opts, "1")
        self.assertEqual(mac_fast.url, "http://m:11434")
        self.assertEqual(mac_fast.variant, "jc-mac-fast:32k")
        self.assertEqual(self.jnc.pick(opts, "heavy-better").missing(),
                         ["OLLAMA_HEAVY_URL", "OLLAMA_HEAVY_CODE_MODEL"])

    def test_override_ctx_and_fast_code(self):
        self.write_config("OLLAMA_HEAVY_URL=http://h:11434\nOLLAMA_HEAVY_FAST_MODEL=gemma4:12b\n"
                          "OLLAMA_HEAVY_FAST_CODE_MODEL=coder:7b\nJARVIS_OPENCODE_CTX_HEAVY_FAST=49152\n")
        opt = self.jnc.pick(self.jnc.build_options(self.jnc.load_config()), "5")
        self.assertEqual((opt.model, opt.ctx, opt.variant), ("gemma4:12b", 49152, "jc-heavy-fast:48k"))
        os.environ["JARVIS_OPENCODE_FAST"] = "code"
        opt = self.jnc.pick(self.jnc.build_options(self.jnc.load_config()), "5")
        self.assertEqual(opt.model, "coder:7b")
        os.environ["JARVIS_OPENCODE_MODEL_HEAVY_FAST"] = "qwen3:14b"
        opt = self.jnc.pick(self.jnc.build_options(self.jnc.load_config()), "5")
        self.assertEqual(opt.model, "qwen3:14b")
        self.assertTrue(opt.overridden)

    def test_model_names(self):
        self.assertTrue(self.jnc.same_model("qwen3", "qwen3:latest"))
        self.assertFalse(self.jnc.same_model("qwen3:8b", "qwen3:14b"))
        self.assertFalse(self.jnc.same_model("", ""))

    def test_rules_restart_line_only_when_set(self):
        cfg = self.jnc.load_config()
        opt = self.jnc.build_options(cfg)[0]
        self.assertNotIn("restart", self.jnc.rules_text(cfg, opt).lower().split("never run")[0])
        cfg["JARVIS_RESTART_CMD"] = "bash ~/go.sh"
        cfg["JARVIS_RESTART_LOG"] = "~/go.log"
        text = self.jnc.rules_text(cfg, opt)
        self.assertIn("bash ~/go.sh", text)
        self.assertIn("tail -n 40 ~/go.log", text)
        self.assertIn("32768 tokens", text)

    def test_opencode_config(self):
        self.write_config("OLLAMA_LIGHT_URL=http://l:11434\nOLLAMA_LIGHT_FAST_MODEL=qwen3:8b\n")
        cfg = self.jnc.load_config()
        opt = self.jnc.pick(self.jnc.build_options(cfg), "light-fast")
        path = self.jnc.write_opencode_files(cfg, opt, str(self.home))
        import json
        data = json.loads(path.read_text())
        model = data["providers"]["jarvis"]["models"]["light-fast"]
        self.assertEqual(model["modelID"], "jc-light-fast:32k")
        self.assertEqual(data["providers"]["jarvis"]["settings"]["baseURL"], "http://l:11434/v1")
        self.assertEqual(data["permission"]["webfetch"], "deny")
        self.assertEqual(data["share"], "disabled")

    def test_wake_method(self):
        cfg = {"JNC_WOL_HEAVY": "aa:bb:cc:dd:ee:ff", "JNC_WAKE_LIGHT_ENTITY": "button.pc"}
        self.assertEqual(self.jnc.wake_method(cfg, "heavy"), ("wol", "aa:bb:cc:dd:ee:ff"))
        self.assertEqual(self.jnc.wake_method(cfg, "light"), ("ha", "button.pc"))
        self.assertIsNone(self.jnc.wake_method(cfg, "mac"))
        self.assertIsNone(self.jnc.wake_method({}, "heavy"))

    def test_wol_packet(self):
        sent = []

        class FakeSock:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def setsockopt(self, *a): pass
            def sendto(self, data, addr): sent.append((data, addr))

        with mock.patch.object(socket, "socket", lambda *a: FakeSock()):
            self.jnc.wol_send("AA-BB-CC-DD-EE-FF", "192.168.1.255")
        data, addr = sent[0]
        self.assertEqual(len(data), 102)
        self.assertEqual(data[:6], b"\xff" * 6)
        self.assertEqual(data[6:12], bytes.fromhex("aabbccddeeff"))
        self.assertEqual(addr, ("192.168.1.255", 9))
        with self.assertRaises(RuntimeError):
            self.jnc.wol_send("nope")

    def test_template_has_no_personal_details(self):
        t = self.jnc.CONFIG_TEMPLATE
        self.assertNotIn("/home/", t)
        self.assertEqual(t, (ROOT / "config.env.example").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

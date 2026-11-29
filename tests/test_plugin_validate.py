import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class PluginValidate(unittest.TestCase):
    def test_version_is_the_in_flight_dev_build(self):
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], "0.3.0-dev.2")

    @unittest.skipUnless(shutil.which("claude"), "claude CLI not installed")
    def test_plugin_validates_strictly(self):
        proc = subprocess.run(["claude", "plugin", "validate", "--strict", str(ROOT)],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()

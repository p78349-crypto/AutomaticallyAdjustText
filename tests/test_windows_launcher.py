import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform == "win32", "Windows Script Host is required")
class TestWindowsLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="app launcher ")
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        root = Path(__file__).resolve().parents[1]
        for name in ("run_app.bat", "run_app_hidden.vbs"):
            shutil.copy2(root / name, self.folder / name)

        (self.folder / "python.cmd").write_text(
            '@echo off\n'
            'if /I "%~2"=="pip" if defined TEST_PIP_FAILURE exit /b 19\n'
            'if /I "%~2"=="pip" exit /b 0\n'
            'if defined TEST_APP_FAILURE exit /b 23\n'
            '"%TEST_REAL_PYTHON%" "%TEST_PROBE%"\n'
            'exit /b %errorlevel%\n',
            encoding="ascii",
        )
        self.probe = self.folder / "probe.py"
        self.probe.write_text(
            "import ctypes, json, os\n"
            "from src.ui_app import App\n"
            "ctypes.windll.kernel32.GetConsoleWindow.restype = ctypes.c_void_p\n"
            "window = ctypes.windll.kernel32.GetConsoleWindow()\n"
            "visible = bool(window and ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(window)))\n"
            "app = App()\n"
            "app.withdraw()\n"
            "app.update()\n"
            "with open(os.environ['TEST_MARKER'], 'w', encoding='utf-8') as f:\n"
            "    json.dump({'title': app.title(), 'console_visible': visible}, f)\n"
            "app.destroy()\n",
            encoding="ascii",
        )
        self.marker = self.folder / "result.json"
        self.env = os.environ.copy()
        self.env.update({
            "PATH": str(self.folder) + os.pathsep + self.env.get("PATH", ""),
            "PYTHONPATH": str(root),
            "TEST_REAL_PYTHON": sys.executable,
            "TEST_PROBE": str(self.probe),
            "TEST_MARKER": str(self.marker),
        })

    def run_launcher(self, host="cscript.exe"):
        return subprocess.run(
            [host, "//nologo", str(self.folder / "run_app_hidden.vbs")],
            env=self.env,
            capture_output=True,
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    def test_launches_app_without_visible_console(self):
        result = self.run_launcher("wscript.exe")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.marker.read_text(encoding="utf-8"))
        self.assertEqual(data["title"], "AutomaticallyAdjustText")
        self.assertFalse(data["console_visible"])

    def test_dependency_failure_is_reported(self):
        self.env["TEST_PIP_FAILURE"] = "1"
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"run_app.bat", result.stderr)
        self.assertFalse(self.marker.exists())

    def test_application_failure_is_reported(self):
        self.env["TEST_APP_FAILURE"] = "1"
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"run_app.bat", result.stderr)
        self.assertFalse(self.marker.exists())


if __name__ == "__main__":
    unittest.main()

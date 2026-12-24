"""L'application complète doit s'ouvrir : toutes les extensions de main.py sont installées.

Dans un processus à part, car les extensions modifient des modules partagés avec les autres tests.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = """
import inspect, os, re
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import main
window = main.MainWindow()
for nom in re.findall(r"(install_v\\d+)\\(window\\)", inspect.getsource(main.main)):
    getattr(main, nom)(window)
assert window.tabs.indexOf(window.liberte_tab) >= 0
assert any(e[1] == "Liberté" for e in window.studio_shell.entries.values())
print("OUVERTURE OK", flush=True)
os._exit(0)
"""


class DemarrageTests(unittest.TestCase):
    def test_toutes_les_extensions(self):
        with tempfile.TemporaryDirectory() as profil:
            env = {**os.environ, "HOME": profil, "USERPROFILE": profil, "QT_QPA_PLATFORM": "offscreen",
                   "PYTHONPATH": str(RACINE), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
            r = subprocess.run([sys.executable, "-c", SCRIPT], cwd=RACINE, env=env, capture_output=True,
                               text=True, encoding="utf-8", timeout=120)
        self.assertIn("OUVERTURE OK", r.stdout, r.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()

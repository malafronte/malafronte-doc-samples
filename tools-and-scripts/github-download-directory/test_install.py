import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from install import HERE, START, configure, launcher


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile = Path(tmp.name) / "profilo di prova"
        self.original = "# già presente\n".encode()
        self.profile.write_bytes(self.original)

    def test_menu(self):
        args = [
            sys.executable,
            str(HERE / "install.py"),
            "--shell",
            "bash",
            "--profile",
            str(self.profile),
        ]
        subprocess.run(args, input=b"2\n", check=True, capture_output=True)
        self.assertIn("download-github-folder.py", self.profile.read_text())
        subprocess.run([*args, "--uninstall"], check=True, capture_output=True)
        self.assertEqual(self.profile.read_bytes(), self.original)

    def test_preserve_profile(self):
        for original in [b"", b"# test", b"# test\r\n", b"\xef\xbb\xbf# test\n"]:
            self.profile.write_bytes(original)
            configure(self.profile, launcher("powershell", "python-zip"))
            configure(self.profile, None)
            self.assertEqual(self.profile.read_bytes(), original)

    def test_broken_block(self):
        self.profile.write_text(START)
        with self.assertRaises(ValueError):
            configure(self.profile, None)
        self.assertEqual(self.profile.read_text(), START)

    def test_shells(self):
        for shell, command in [
            (
                "powershell",
                [
                    "pwsh",
                    "-NoProfile",
                    "-Command",
                    ". ./test.ps1; download-github-folder; exit $LASTEXITCODE",
                ],
            ),
            (
                "bash",
                [
                    shutil.which("bash")
                    if sys.platform != "win32"
                    else shutil.which("bash.exe", path=r"C:\Program Files\Git\bin"),
                    "-c",
                    ". ./test.ps1; download-github-folder",
                ],
            ),
            ("zsh", ["zsh", "-f", "-c", ". ./test.ps1; download-github-folder"]),
        ]:
            with self.subTest(shell=shell):
                if not command[0] or not shutil.which(command[0]):
                    self.skipTest(f"{shell} assente")
                profile = self.profile.parent / "test.ps1"
                profile.write_bytes(self.original)
                for variant in ["python-git", "python-zip", "bash-git", "bash-zip"]:
                    configure(profile, launcher(shell, variant))
                    self.assertEqual(profile.read_text().count(START), 1)
                    result = subprocess.run(
                        command,
                        check=False,
                        cwd=profile.parent,
                        capture_output=True,
                        timeout=20,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(b"Uso: download-github-folder ", result.stdout)
                configure(profile, None)
                self.assertEqual(profile.read_bytes(), self.original)

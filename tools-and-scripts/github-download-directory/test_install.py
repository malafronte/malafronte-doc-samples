import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build_zip import build
from install import COMMAND, FILES, HERE, START, VERSIONS, configure, launcher


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile = Path(tmp.name) / "profilo di prova"
        self.env = {**os.environ, "HOME": tmp.name, "USERPROFILE": tmp.name}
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
        subprocess.run(
            args, input=b"2\n", check=True, capture_output=True, env=self.env
        )
        self.assertIn("github-download-directory.py", self.profile.read_text())
        subprocess.run(
            [*args, "--uninstall"], check=True, capture_output=True, env=self.env
        )
        self.assertEqual(self.profile.read_bytes(), self.original)

    def test_package_powershell(self):
        if not shutil.which("pwsh"):
            self.skipTest("PowerShell assente")
        self.check_package("powershell")

    def test_package_bash(self):
        self.check_package("bash")

    @unittest.skipUnless(os.name == "nt", "Avvio con doppio clic solo su Windows")
    def test_windows_automatic(self):
        home = self.profile.parent
        profile = home / "profilo di prova.ps1"
        with TemporaryDirectory(prefix="cartella estratta ", dir=home) as extracted:
            with ZipFile(build(Path(extracted))) as archive:
                archive.extractall(extracted)
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "install.cmd", "--profile", str(profile)],
                cwd=Path(extracted) / COMMAND,
                env=self.env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=False,
                timeout=120,
            )
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        expected = (
            "python-git" if shutil.which("git", path=self.env["PATH"]) else "python-zip"
        )
        self.assertIn(VERSIONS[expected], profile.read_text(encoding="utf-8"))
        output = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                ". './profilo di prova.ps1'; github-download-directory",
            ],
            cwd=home,
            env=self.env,
            timeout=20,
        )
        self.assertIn(b"Uso: github-download-directory ", output)

    def check_package(self, shell):
        home = self.profile.parent
        installed = home / ".local/share" / COMMAND
        with TemporaryDirectory(dir=home) as extracted:
            with ZipFile(build(Path(extracted))) as archive:
                self.assertEqual(
                    set(archive.namelist()),
                    {f"{COMMAND}/{name}" for name in (*FILES, "README.md", "LICENSE")},
                )
                archive.extractall(extracted)
            if shell == "powershell":
                command = ["pwsh", "-NoProfile", "-File", "./install.ps1"]
                run = [
                    "pwsh",
                    "-NoProfile",
                    "-Command",
                    ". ./profile.ps1; github-download-directory",
                ]
            else:
                bash = (
                    shutil.which("bash")
                    if os.name != "nt"
                    else shutil.which("bash.exe", path=r"C:\Program Files\Git\bin")
                )
                if not bash:
                    self.skipTest("Bash assente")
                command = [bash, "install.sh", "--shell", shell]
                run = [bash, "-c", ". ./profile.ps1; github-download-directory"]
            result = subprocess.run(
                [
                    *command,
                    "--variant",
                    "python-zip",
                    "--profile",
                    str(home / "profile.ps1"),
                ],
                cwd=Path(extracted) / COMMAND,
                env=self.env,
                capture_output=True,
                check=False,
                timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(all((installed / name).is_file() for name in FILES))
        output = subprocess.check_output(run, cwd=home, env=self.env, timeout=20)
        self.assertIn(b"Uso: github-download-directory ", output)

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

    def test_upgrade(self):
        for shell in ("powershell", "bash", "zsh"):
            with self.subTest(shell=shell):
                function = launcher(shell, "python-zip")
                configure(self.profile, function)
                previous = self.profile.read_bytes().replace(
                    COMMAND.encode(), b"download-github-folder"
                )
                self.profile.write_bytes(previous)
                configure(self.profile, function)
                self.assertNotIn(b"download-github-folder", self.profile.read_bytes())
                self.assertEqual(self.profile.read_text().count(START), 1)
                configure(self.profile, None)
                self.assertEqual(self.profile.read_bytes(), self.original)

    def test_shells(self):
        for shell, command in [
            (
                "powershell",
                [
                    "pwsh",
                    "-NoProfile",
                    "-Command",
                    ". ./test.ps1; github-download-directory; exit $LASTEXITCODE",
                ],
            ),
            (
                "bash",
                [
                    shutil.which("bash")
                    if sys.platform != "win32"
                    else shutil.which("bash.exe", path=r"C:\Program Files\Git\bin"),
                    "-c",
                    ". ./test.ps1; github-download-directory",
                ],
            ),
            ("zsh", ["zsh", "-f", "-c", ". ./test.ps1; github-download-directory"]),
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
                    self.assertIn(b"Uso: github-download-directory ", result.stdout)
                configure(profile, None)
                self.assertEqual(profile.read_bytes(), self.original)

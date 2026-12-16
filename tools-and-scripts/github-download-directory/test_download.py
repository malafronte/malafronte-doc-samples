"""Prove locali con un repository Git e uno ZIP generati per ogni test."""

import io
import os
import runpy
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from github_folder import parse_url
from install import VERSIONS

HERE = Path(__file__).parent.resolve()
URL = "https://github.com/example/demo/tree/lab/api/src/unit%C3%A0%201/?x=1#test"
ARGS = ["--branch", "lab/api", URL]


class DownloadTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "output dir"
        self.target = self.out / "unità 1"
        self.archive = self.root / "demo.zip"
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("demo-lab-api/", "")
            item = ZipInfo("demo-lab-api/src/unità 1/.env.example")
            item.create_system = 3  # GitHub genera archivi con percorsi Unix.
            archive.writestr(item, "lab")
            archive.writestr("demo-lab-api/src/unità 10/altro", "altro")

    def check_output(self):
        self.assertEqual(list(self.out.iterdir()), [self.target])
        self.assertEqual(list(self.target.iterdir()), [self.target / ".env.example"])
        self.assertEqual((self.target / ".env.example").read_bytes(), b"lab")

    def run_zip(self):
        script = str(HERE / "github-download-directory.py")
        with (
            patch.object(sys, "argv", [script, *ARGS, str(self.out)]),
            patch(
                "urllib.request.urlopen",
                return_value=io.BytesIO(self.archive.read_bytes()),
            ) as request,
            redirect_stdout(io.StringIO()),
        ):
            runpy.run_path(script, run_name="__main__")
            self.assertTrue(
                request.call_args.args[0].endswith("/refs/heads/lab/api.zip")
            )

    def test_help(self):
        for filename in VERSIONS.values():
            script = HERE / filename
            with self.subTest(script=script.name):
                interpreter = BASH if script.suffix == ".sh" else sys.executable
                if not interpreter:
                    self.skipTest("Bash assente")
                outputs = []
                for args in ([], ["-h"], ["--help"]):
                    result = subprocess.run(
                        [interpreter, str(script), *args],
                        cwd=self.root,
                        capture_output=True,
                        check=True,
                        timeout=10,
                    )
                    self.assertEqual(result.stderr, b"")
                    self.assertIn(b"Uso: github-download-directory ", result.stdout)
                    self.assertIn(b"Mostra questa guida", result.stdout)
                    self.assertNotIn(script.name.encode(), result.stdout)
                    outputs.append(result.stdout)
                self.assertEqual(len(set(outputs)), 1)

    def test_zip(self):
        self.run_zip()
        self.check_output()
        with self.assertRaisesRegex(SystemExit, "esiste già"):
            self.run_zip()
        self.check_output()

    def test_invalid_archive_path(self):
        with ZipFile(self.archive, "a") as archive:
            archive.writestr("demo-lab-api/src/unità 1/../../outside", "bad")
        with self.assertRaisesRegex(SystemExit, "Percorso non valido"):
            self.run_zip()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_url(self):
        base = "https://github.com/example/demo/tree/"
        self.assertEqual(parse_url(base + "lab%2Fapi/docs")[1:], ("lab/api", "docs"))
        for tail in ["main", "main/.git", "main/%2E%2E/foo", "main//etc", "main/C:/x"]:
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                parse_url(base + tail)

    def invoke(self, script, *args, **env):
        return subprocess.run(
            [*script, *args, str(self.out)],
            check=False,
            cwd=self.root,
            capture_output=True,
            env={**os.environ, "GITHUB_TOKEN": "", **env},
            timeout=30,
        )

    def test_git(self):
        repo = self.root / "demo.git"

        def git(*args):
            subprocess.run(
                ["git", "-C", str(repo), *args], check=True, capture_output=True
            )

        repo.mkdir()
        git("init", "-b", "main")
        git("config", "uploadpack.allowFilter", "true")
        path = repo / "src/unità 1/.env.example"
        path.parent.mkdir(parents=True)
        for branch in ["main", "lab/api"]:
            if branch != "main":
                git("checkout", "-b", branch)
            path.write_bytes(branch.split("/")[0].encode())
            git("add", "-f", ".")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "commit",
                "--no-gpg-sign",
                "-m",
                "test",
            )
        git("checkout", "main")
        env = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_CONFIG_KEY_0": f"url.{repo.as_uri()}.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/example/demo.git",
        }
        for cmd in [[sys.executable], *([[BASH]] if BASH else [])]:
            suffix = "py" if cmd[0] == sys.executable else "sh"
            script = [*cmd, str(HERE / f"github-download-directory-optimized.{suffix}")]
            with self.subTest(suffix=suffix):
                self.out = self.root / f"output {suffix}"
                self.target = self.out / "unità 1"
                result = self.invoke(script, *ARGS, **env)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.check_output()
                result = self.invoke(
                    script,
                    "--branch",
                    "lab/api",
                    URL.replace("unit%C3%A0%201", "missing"),
                    **env,
                )
                self.assertNotEqual(result.returncode, 0)
                self.check_output()

    def test_bash_zip(self):
        if not BASH:
            self.skipTest("Bash assente")
        stub = 'curl() { cp demo.zip "$4"; }; source "$0" "$@"'
        if (
            os.name == "nt"
            and (Path(os.environ["SystemRoot"]) / "System32/tar.exe").is_file()
        ):
            stub = "unzip() { return 127; }; " + stub
        script = [BASH, "-c", stub, str(HERE / "github-download-directory.sh")]
        result = self.invoke(script, *ARGS)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.check_output()


BASH = (
    shutil.which("bash")
    if os.name != "nt"
    else shutil.which("bash.exe", path=r"C:\Program Files\Git\bin")
)

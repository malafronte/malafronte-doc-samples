"""Argomenti e destinazione comuni ai due comandi Python."""

import argparse
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from zipfile import BadZipFile


def validate_path(path):
    for part in path.split("/"):
        if (
            part in {"", ".", ".."}
            or part.rstrip(" .").lower() == ".git"
            or any(c in ":\\" or ord(c) < 32 for c in part)
        ):
            raise ValueError(f"Percorso non valido: {path!r}")


def parse_url(url, branch=None):
    parsed = urlsplit(url)
    match = re.fullmatch(
        r"/([\w.-]+)/([\w.-]+)/tree/(.+)", parsed.path.rstrip("/"), re.ASCII
    )
    if parsed.scheme != "https" or parsed.netloc != "github.com" or not match:
        raise ValueError("Usa https://github.com/autore/repo/tree/branch/cartella")
    owner, repo, tail = match.groups()
    validate_path(f"{owner}/{repo}")
    if branch is None:
        branch, _, folder = tail.partition("/")
        branch = unquote(branch, errors="strict")
        folder = unquote(folder, errors="strict")
    else:
        tail = unquote(tail, errors="strict")
        if not tail.startswith(branch + "/"):
            raise ValueError("Il branch indicato non corrisponde all'URL")
        folder = tail[len(branch) + 1 :]
    validate_path(branch)
    validate_path(folder)
    return f"https://github.com/{owner}/{repo}", branch, folder


class DownloadParser(argparse.ArgumentParser):
    def format_help(self):
        guide = Path(__file__).with_name("guida.txt").read_text(encoding="utf-8")
        return f"{self.description}\n\n{guide}"


def main(download, *, git=False):
    parser = DownloadParser(
        prog="github-download-directory", description=download.__doc__
    )
    parser.add_argument("url", metavar="URL")
    parser.add_argument("output", nargs="?", default=".", metavar="DIRECTORY")
    parser.add_argument("--branch", metavar="NOME")
    if git:
        parser.add_argument("token", nargs="?", help=argparse.SUPPRESS)
    if len(sys.argv) == 1:
        parser.print_help()
        return
    args = parser.parse_args()
    options = {}
    if git:
        if not args.token and args.output.startswith(
            ("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")
        ):
            args.token, args.output = args.output, "."
        options["token"] = args.token or os.getenv("GITHUB_TOKEN")

    try:
        repo, branch, folder = parse_url(args.url, args.branch)
        parent = Path(args.output).resolve()
        target = parent / Path(folder).name
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"{target} esiste già. Scegli un'altra destinazione.")
        parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=parent, prefix=".github-") as tmp:
            source = download(repo, branch, folder, Path(tmp), **options)
            if not source.is_dir():
                raise ValueError(f"Cartella assente nel branch {branch}: {folder}")
            source.rename(target)
    except (OSError, ValueError, BadZipFile, RuntimeError) as error:
        sys.exit(f"Errore: {error}")
    print(target)

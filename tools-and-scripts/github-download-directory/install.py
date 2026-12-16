"""Configura github-download-directory nel profilo della shell corrente."""

import argparse
import os
import shlex
import shutil
import sys
import venv
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
COMMAND = "github-download-directory"
LEGACY_COMMAND = "download-github-folder"
START = f"# >>> {COMMAND} >>>"
END = f"# <<< {COMMAND} <<<"
VERSIONS = {
    "python-git": "github-download-directory-optimized.py",
    "python-zip": "github-download-directory.py",
    "bash-git": "github-download-directory-optimized.sh",
    "bash-zip": "github-download-directory.sh",
}
FILES = (
    *VERSIONS.values(),
    "github_folder.py",
    "github-folder.sh",
    "guida.txt",
    "install.py",
    "install.cmd",
    "install.ps1",
    "install.sh",
)


def choose():
    for index, name in enumerate(VERSIONS, 1):
        print(f"{index}. {name}")
    answer = input("Versione [1]: ").strip() or "1"
    if answer not in ("1", "2", "3", "4"):
        raise ValueError("Scegli un numero da 1 a 4")
    return list(VERSIONS)[int(answer) - 1]


def launcher(shell, version, directory=HERE, interpreter=sys.executable):
    script = directory / VERSIONS[version]
    if version.startswith("bash"):
        interpreter = shutil.which("bash")
        if os.name == "nt":
            git = shutil.which("git")
            if git:
                candidate = Path(git).parent.parent / "bin/bash.exe"
                if candidate.is_file():
                    interpreter = str(candidate)
            if interpreter and "system32" in interpreter.lower():
                interpreter = None
        if not interpreter:
            raise ValueError("Bash non trovato. Su Windows installa Git Bash.")
    if version.endswith("git") and not shutil.which("git"):
        raise ValueError("Git non trovato. Installa Git o scegli una versione ZIP.")
    if shell == "powershell":
        args = " ".join(
            "'" + s.replace("'", "''") + "'" for s in (interpreter, script.as_posix())
        )
        return f"function {COMMAND} {{ & {args} @args }}"
    args = shlex.join([Path(interpreter).as_posix(), script.as_posix()])
    return f'{COMMAND}() {{ {args} "$@"; }}'


def install(shell, version):
    directory = Path.home() / ".local/share" / COMMAND
    env = directory / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    function = launcher(shell, version, directory, str(python))
    if not python.is_file():
        venv.create(env, with_pip=False)
    if HERE != directory.resolve():
        for name in FILES:
            with NamedTemporaryFile(dir=directory, delete=False) as stream:
                temp = Path(stream.name)
            try:
                shutil.copyfile(HERE / name, temp)
                temp.replace(directory / name)
            finally:
                temp.unlink(missing_ok=True)
    return function


def configure(profile, function):
    original = profile.read_bytes() if profile.exists() else b""
    text = original.decode("utf-8")
    if "\x00" in text:
        raise ValueError("Il profilo deve essere in UTF-8")
    if function and len(function.splitlines()) != 1:
        raise ValueError("Il percorso contiene un ritorno a capo")
    newline = "\r\n" if "\r\n" in text else "\n"
    # La prima riga vuota appartiene al blocco, anche nei profili senza a capo finale.
    block = newline.join(["", START, function, END, ""]) if function else ""
    for name in (LEGACY_COMMAND, COMMAND):
        start, end = f"# >>> {name} >>>", f"# <<< {name} <<<"
        if start not in text and end not in text:
            continue
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError("Blocco di installazione incompleto o duplicato")
        before, _, rest = text.partition(start)
        body, marker, after = rest.partition(end)
        if (
            not marker
            or len(body.splitlines()) != 2
            or not body.startswith(
                (newline + "function " + name + " {", newline + name + "() {")
            )
            or not before.endswith(newline)
            or not after.startswith(newline)
        ):
            raise ValueError("Il blocco di installazione è stato modificato")
        replacement = block if name == COMMAND else ""
        text = before.removesuffix(newline) + replacement + after.removeprefix(newline)
    if function and START not in text:
        text += block
    if text.encode() != original:
        profile.parent.mkdir(parents=True, exist_ok=True)
        profile = profile.resolve()
        with NamedTemporaryFile(dir=profile.parent, delete=False) as stream:
            temp = Path(stream.name)
        try:
            temp.write_bytes(text.encode())
            if profile.exists():
                shutil.copymode(profile, temp)
            temp.replace(profile)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shell", choices=["powershell", "bash", "zsh"], required=True)
    parser.add_argument("--profile", type=Path, help="percorso del profilo della shell")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--variant", choices=VERSIONS)
    action.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    if args.shell == "powershell" and not args.profile:
        parser.error('In PowerShell specifica --profile "$PROFILE"')
    profile = args.profile or Path.home() / f".{args.shell}rc"
    try:
        function = (
            None if args.uninstall else install(args.shell, args.variant or choose())
        )
        configure(profile, function)
    except (OSError, ValueError, EOFError) as error:
        parser.error(str(error))
    print(
        f"{profile} - {'comando rimosso' if args.uninstall else 'comando configurato'}. Riapri la shell."
    )


if __name__ == "__main__":
    main()

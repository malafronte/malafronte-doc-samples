#!/usr/bin/env python3
import os
import subprocess

from github_folder import main


def download(repo, branch, folder, tmp, token):
    """Scarica la cartella con Git. Per i repository privati puoi usare GITHUB_TOKEN."""
    env = os.environ.copy()
    git = ["git", "-c", "core.symlinks=false"]
    if token:
        env["GITHUB_TOKEN"] = token
        helper = '!f() { if test "$1" = get; then printf "username=x-access-token\\npassword=%s\\n" "$GITHUB_TOKEN"; fi; }; f'
        git.extend(["-c", "credential.helper=", "-c", f"credential.helper={helper}"])

    def run(*args):
        try:
            subprocess.run([*git, *args], cwd=tmp, env=env, check=True)
        except FileNotFoundError:
            raise RuntimeError(
                "Git non trovato. Installa Git o usa github-download-directory.py"
            ) from None
        except subprocess.CalledProcessError:
            raise RuntimeError(
                f"Git non ha potuto scaricare {branch}/{folder}"
            ) from None

    run(
        "clone",
        "--quiet",
        "--depth=1",
        "--filter=blob:none",
        "--no-checkout",
        "--branch",
        branch,
        "--",
        repo + ".git",
        "repo",
    )
    run("-C", "repo", "sparse-checkout", "set", "--cone", "--skip-checks", "--", folder)
    run("-C", "repo", "checkout", "--quiet")
    return tmp / "repo" / folder


if __name__ == "__main__":
    main(download, git=True)

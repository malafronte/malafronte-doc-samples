#!/usr/bin/env python3
import shutil
from urllib.parse import quote
from urllib.request import urlopen
from zipfile import ZipFile

from github_folder import main, validate_path


def download(repo, branch, folder, tmp):
    """Scarica lo ZIP del branch pubblico ed estrae la cartella richiesta."""
    archive = tmp / "repo.zip"
    url = f"{repo}/archive/refs/heads/{quote(branch)}.zip"
    with urlopen(url, timeout=60) as response, archive.open("wb") as stream:
        shutil.copyfileobj(response, stream)

    source = tmp / "files"
    with ZipFile(archive) as entries:
        for entry in entries.infolist():
            _, _, path = entry.filename.partition("/")
            if entry.is_dir() or not path.startswith(folder + "/"):
                continue
            relative = path[len(folder) + 1 :]
            validate_path(relative)
            dest = source / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            with entries.open(entry) as data, dest.open("xb") as out:
                shutil.copyfileobj(data, out)
            if (entry.external_attr >> 16) & 0o111:
                dest.chmod(0o755)
    return source


if __name__ == "__main__":
    main(download)

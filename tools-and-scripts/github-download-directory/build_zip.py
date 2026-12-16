"""Crea il pacchetto di installazione senza includere file locali o cache."""

from zipfile import ZIP_DEFLATED, ZipFile

from install import COMMAND, FILES, HERE


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{COMMAND}.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for name in (*FILES, "README.md", "LICENSE"):
            path = HERE.parents[1] / name if name == "LICENSE" else HERE / name
            content = path.read_text(encoding="utf-8")
            if name == "README.md":
                content = content.replace("](../../LICENSE)", "](LICENSE)")
            if name == "install.cmd":
                content = content.replace("\n", "\r\n")
            archive.writestr(f"{COMMAND}/{name}", content.encode("utf-8"))
    return target


if __name__ == "__main__":
    print(build(HERE / "dist"))

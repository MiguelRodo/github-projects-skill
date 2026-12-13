"""Install a fresh user-local projects from a checksummed GitHub Release archive."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
import zipfile

REPO = "MiguelRodo/github-projects-skill"
VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"


def install(version):
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(machine)
    if system not in ("linux", "darwin", "windows") or not arch:
        raise SystemExit(f"Unsupported platform {system} {machine}")
    if version != "latest" and not re.fullmatch(VERSION, version):
        raise SystemExit("Specify latest or X.Y.Z")
    windows = system == "windows"
    name = "projects.exe" if windows else "projects"
    dest = Path.home() / ".local" / "bin" / name
    if shutil.which("projects") or os.path.lexists(dest):
        raise SystemExit("Found an installation. Use its upgrade command instead.")
    if os.path.lexists(dest.parent / ".projects-self-update"):
        raise SystemExit("Keep the old rollback directory elsewhere before reinstalling")
    if os.name == "posix" and os.geteuid() == 0:
        raise SystemExit("Run as your ordinary user")
    if dest.parent.resolve() != dest.parent:
        raise SystemExit("Refusing a redirected installation directory")

    selector = "latest" if version == "latest" else "tags/v" + version
    with urlopen(f"https://api.github.com/repos/{REPO}/releases/{selector}", timeout=60) as response:
        release = json.load(response)
    tag = release["tag_name"]
    if (release["draft"] or release["prerelease"] or not re.fullmatch("v" + VERSION, tag)
            or (version != "latest" and tag != "v" + version)):
        raise SystemExit("Expected the requested stable release")
    suffix = "zip" if windows else "tar.gz"
    filename = f"projects_{tag[1:]}_{system}_{arch}.{suffix}"
    assets = [a for a in release["assets"] if a["name"] == filename]
    if len(assets) != 1 or assets[0]["state"] != "uploaded":
        raise SystemExit(f"Missing or ambiguous release asset {filename}")
    with urlopen(f"https://github.com/{REPO}/releases/download/{tag}/{filename}", timeout=120) as response:
        data = response.read()
    if assets[0].get("digest") != "sha256:" + hashlib.sha256(data).hexdigest():
        raise SystemExit(f"Missing or mismatched SHA-256 for {filename}")

    if release.get("immutable") and shutil.which("gh"):
        with tempfile.TemporaryDirectory() as tmp:
            asset = Path(tmp) / filename
            asset.write_bytes(data)
            subprocess.run(["gh", "release", "verify-asset", tag, str(asset),
                            "--repo", "github.com/" + REPO], check=True)

    # Read only the expected executable. Never unpack archive paths to disk.
    archive = io.BytesIO(data)
    if windows:
        with zipfile.ZipFile(archive) as files:
            if files.namelist().count(name) != 1:
                raise SystemExit(f"Expected one {name}")
            binary = files.read(name)
    else:
        with tarfile.open(fileobj=archive, mode="r:gz") as files:
            matches = [m for m in files if m.name == name]
            if len(matches) != 1 or not matches[0].isfile():
                raise SystemExit(f"Expected one regular {name}")
            binary = files.extractfile(matches[0]).read()
    if not binary:
        raise SystemExit("Empty executable")
    for folder in (dest.parent.parent, dest.parent):
        folder.mkdir(mode=0o700, exist_ok=True)
        if folder.resolve() != folder:
            raise SystemExit("Refusing a redirected installation directory")
        if os.name == "posix":
            info = folder.stat()
            if info.st_uid != os.geteuid() or info.st_mode & 0o222 != 0o200:
                raise SystemExit("Installation directory must be yours and private to write")
    with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
        staged = Path(stage) / name
        staged.write_bytes(binary)
        staged.chmod(0o755)
        os.link(staged, dest)  # Atomic and fails if a file appeared while downloading.
    print(f"Installed {tag} at {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", default="latest", help="latest or X.Y.Z")
    install(parser.parse_args().version)

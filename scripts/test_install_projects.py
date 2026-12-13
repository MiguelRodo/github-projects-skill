"""Offline release fixtures for the clean-install path."""

import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import install_projects as installer


def archive(windows):
    buf = io.BytesIO()
    if windows:
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("projects.exe", b"sample")
    else:
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            entry = tarfile.TarInfo("projects")
            entry.size = 6
            tar.addfile(entry, io.BytesIO(b"sample"))
    return buf.getvalue()


class Install(unittest.TestCase):
    def test_install(self):
        for system in ("Linux", "Darwin", "Windows"):
            for arch in ("amd64", "arm64"):
                with self.subTest(system=system, arch=arch), tempfile.TemporaryDirectory() as home:
                    windows = system == "Windows"
                    payload = archive(windows)
                    ext = "zip" if windows else "tar.gz"
                    name = f"projects_1.2.3_{system.lower()}_{arch}.{ext}"
                    asset = {"name": name, "state": "uploaded"}
                    release = {"tag_name": "v1.2.3", "draft": False, "prerelease": False, "assets": [asset]}
                    exe = Path(home) / ".local/bin" / ("projects.exe" if windows else "projects")

                    def get(url, timeout):
                        if url.endswith(("/latest", "/tags/v1.2.3")):
                            return io.BytesIO(json.dumps(release).encode())
                        self.assertTrue(url.endswith("/v1.2.3/" + name))
                        return io.BytesIO(payload)

                    with patch.object(Path, "home", return_value=Path(home)), \
                            patch.object(installer.shutil, "which", return_value=None), \
                            patch.object(installer.platform, "system", return_value=system), \
                            patch.object(installer.platform, "machine", return_value=arch), \
                            patch.object(installer, "urlopen", get):
                        with self.assertRaisesRegex(SystemExit, "SHA-256"):
                            installer.install("latest")
                        self.assertFalse(exe.exists())
                        asset["digest"] = "sha256:" + hashlib.sha256(payload).hexdigest()
                        release["immutable"] = True
                        with patch.object(installer.shutil, "which", side_effect=lambda n: "gh" if n=="gh" else None), \
                                patch.object(installer.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "gh")) as verify:
                            with self.assertRaises(subprocess.CalledProcessError):
                                installer.install("1.2.3")
                        self.assertFalse(exe.exists())
                        self.assertIs(verify.call_args.kwargs["check"], True)
                        release["immutable"] = False
                        if os.name == "posix":
                            local = exe.parent.parent
                            local.mkdir()
                            local.chmod(0o775)
                            with self.assertRaisesRegex(SystemExit, "private"):
                                installer.install("1.2.3")
                            self.assertFalse(exe.exists())
                            local.chmod(0o555)
                            with self.assertRaisesRegex(SystemExit,"private"):
                                installer.install("1.2.3")
                            local.chmod(0o700)
                            local.rmdir()
                        backup = exe.parent / ".projects-self-update"
                        backup.mkdir(parents=True)
                        with self.assertRaisesRegex(SystemExit, "rollback"):
                            installer.install("1.2.3")
                        backup.rmdir()
                        exe.parent.rmdir()
                        exe.parent.parent.rmdir()
                        mask = os.umask(0o002)
                        try:
                            installer.install("1.2.3")
                        finally:
                            os.umask(mask)
                        if os.name == "posix":
                            self.assertEqual(local.stat().st_mode & 0o022, 0)
                        self.assertEqual(exe.read_bytes(), b"sample")
                        with self.assertRaisesRegex(SystemExit, "Found an installation"):
                            installer.install("latest")


if __name__ == "__main__":
    unittest.main()

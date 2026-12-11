"""Offline release fixtures; no network or Git changes."""

import hashlib
import io
import re
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import update_releases as updater

ROOT = Path(__file__).resolve().parents[1]
OLD = "0.3.1"
NEW = "0.3.2"
BASE = f"https://github.com/{updater.OWNER}/matlab-shell/releases/download/v{NEW}/"
MANIFESTS = (ROOT / "bucket").is_dir()
PATH = ROOT / ("bucket/matlab-shell.json" if MANIFESTS else "Formula/matlab-shell.rb")
PLATFORMS = ["windows-x86_64.zip"] if MANIFESTS else ["macos-arm64.tar.gz", "linux-x86_64.tar.gz"]


def fixture():
    files = {f"matlab-shell-{NEW}-{platform}": platform.encode() for platform in PLATFORMS}
    files["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items()
    ).encode()
    release = {
        "draft": False,
        "prerelease": False,
        "tag_name": f"v{NEW}",
        "assets": [{"name": name, "state": "uploaded", "browser_download_url": BASE + name} for name in files],
    }
    return release, files


class UpdateTest(unittest.TestCase):
    def setUp(self):
        current = PATH.read_text(encoding="utf-8")
        version = re.search(r'version[" ]+[: ]* *"([0-9.]+)"', current)[1]
        self.original = current.replace(version, OLD)
        self.release, self.files = fixture()

    def update(self):
        def download(url):
            return io.BytesIO(self.files[url.removeprefix(BASE)])
        with patch.object(updater, "latest_release", return_value=self.release), patch.object(
            updater, "open_url", side_effect=download
        ):
            return updater.update_text(PATH, self.original)

    def test_verified_update(self):
        content, version = self.update()
        self.assertEqual(version, NEW)
        for platform in PLATFORMS:
            name = f"matlab-shell-{NEW}-{platform}"
            self.assertIn(BASE + name, content)
            self.assertIn(hashlib.sha256(self.files[name]).hexdigest(), content)
        if MANIFESTS:
            import json
            self.assertEqual(json.loads(content)["post_install"], json.loads(self.original)["post_install"])
            self.assertEqual(json.loads(content)["notes"], json.loads(self.original)["notes"])
        else:
            self.assertEqual(content.split("  def install", 1)[1], self.original.split("  def install", 1)[1])

    def test_missing_package(self):
        self.release["assets"].pop(0)
        with self.assertRaisesRegex(ValueError, "release asset missing"):
            self.update()

    def test_bad_hash(self):
        self.files[f"matlab-shell-{NEW}-{PLATFORMS[-1]}"] = b"wrong"
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.update()

    def test_unpublished_or_prerelease(self):
        for field in ("draft", "prerelease"):
            self.release[field] = True
            self.assertIsNone(self.update())
            self.release[field] = False

    def test_no_downgrade_or_same_version(self):
        for tag in ("v0.2.9", f"v{OLD}"):
            self.release["tag_name"] = tag
            self.assertIsNone(self.update())



    def test_cli_read_only_and_apply(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / PATH.parent.name / PATH.name
            path.parent.mkdir()
            path.write_text(self.original, encoding="utf-8")
            with (
                patch.object(updater, "ROOT", root),
                patch.object(updater, "latest_release", return_value=self.release),
                patch.object(updater, "open_url", side_effect=lambda url: io.BytesIO(self.files[url.removeprefix(BASE)])),
                patch("sys.stdout", new_callable=io.StringIO),
            ):
                with patch("sys.argv", ["update_releases.py"]):
                    updater.main()
                self.assertEqual(path.read_text(encoding="utf-8"), self.original)
                with patch("sys.argv", ["update_releases.py", "--apply"]):
                    updater.main()
                updated = path.read_text(encoding="utf-8")
                self.assertIn(BASE, updated)
                self.assertNotEqual(updated, self.original)

    @unittest.skipIf(MANIFESTS, "top-level formula is specific to Homebrew")
    def test_top_level_url_followed_by_version_then_sha256(self):
        file = ROOT / "Formula/wx-mini-video.rb"
        text = file.read_text(encoding="utf-8")
        old = updater.FORMULA_VERSION.search(text)[1]
        new = f"{int(old.split('.')[0]) + 1}.0.0"
        url = f"https://github.com/{updater.OWNER}/wx-mini-video/releases/download/v{new}/wx-mini-video-{new}-macos-universal-unsigned.zip"
        digest = hashlib.sha256(b"wx").hexdigest()
        release = {"draft": False, "prerelease": False, "tag_name": f"v{new}"}
        with patch.object(updater, "latest_release", return_value=release), patch.object(
            updater, "verified_hashes", return_value={url: digest}
        ):
            updated, version = updater.update_text(file, text)
        self.assertEqual(version, new)
        self.assertIn(f'  url "{url}"\n  version "{new}"\n  sha256 "{digest}"', updated)

if __name__ == "__main__":
    unittest.main()

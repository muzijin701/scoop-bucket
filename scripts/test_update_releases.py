"""Offline release fixtures; no network or Git changes."""

import hashlib
import io
import json
import tempfile
from http.client import IncompleteRead
from pathlib import Path
import unittest
from unittest.mock import patch

import update_releases as updater
import validate

ROOT = Path(__file__).resolve().parents[1]
OLD = "0.3.1"
NEW = "0.3.2"
BASE = f"https://github.com/{updater.OWNER}/matlab-shell/releases/download/v{NEW}/"
PATH = ROOT / "bucket/matlab-shell.json"
PLATFORMS = ["windows-x86_64.zip"]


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
        version = json.loads(current)["version"]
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
        before = json.loads(self.original)
        after = json.loads(content)
        self.assertEqual(after.get("post_install"), before.get("post_install"))
        self.assertEqual(after.get("notes"), before.get("notes"))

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

    def test_validate_rejects_install_hooks_for_clean_manifests(self):
        manifest = json.loads(self.original)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "matlab-shell.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            validate.validate_manifest(path)
            manifest["post_install"] = ["Write-Host 'Unexpected hook'"]
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must not run install or uninstall hooks"):
                validate.validate_manifest(path)



class ArgusUpdateTest(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "bucket/argus.json"
        self.original = self.path.read_text(encoding="utf-8")
        self.manifest = json.loads(self.original)
        self.new = f"{int(self.manifest['version'].split('.')[0]) + 1}.0.0"
        self.base = f"https://github.com/{updater.ARGUS_REPO}/releases/download/v{self.new}/"
        self.files = {
            f"Argus_{self.new}_x64.exe": b"portable x64",
            f"Argus_{self.new}_arm64.exe": b"portable arm64",
            f"Argus_{self.new}_x64-setup.exe": b"not portable",
        }
        self.files["SHA256SUMS.txt"] = "".join(
            f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in self.files.items()
        ).encode()
        self.release = {
            "tag_name": f"v{self.new}",
            "draft": False,
            "prerelease": False,
            "assets": [{"name": name, "state": "uploaded", "browser_download_url": self.base + name}
                       for name in self.files],
        }
        self.downloaded = []

    def update(self, path=None):
        def download(url):
            self.downloaded.append(url)
            return io.BytesIO(self.files[url.removeprefix(self.base)])

        with patch.object(updater, "latest_release", return_value=self.release) as latest, patch.object(
            updater, "open_url", side_effect=download
        ):
            updated = updater.update_text(path or self.path, self.original)
            latest.assert_called_once_with("Ray-lea/Argus")
            return updated

    def test_updates_both_portable_files_and_preserves_rename(self):
        content, version = self.update()
        after = json.loads(content)
        self.assertEqual(version, self.new)
        self.assertEqual(after["bin"], "argus.exe")
        self.assertEqual(after["shortcuts"], [["argus.exe", "Argus"]])
        for key, arch in (("64bit", "x64"), ("arm64", "arm64")):
            name = f"Argus_{self.new}_{arch}.exe"
            self.assertEqual(after["architecture"][key]["url"], self.base + name + "#/argus.exe")
            self.assertEqual(after["architecture"][key]["hash"], hashlib.sha256(self.files[name]).hexdigest())
            self.assertIn(self.base + name, self.downloaded)
        self.assertFalse(any("-setup" in url or "#" in url for url in self.downloaded))

    def test_missing_arm64_prevents_update(self):
        self.release["assets"] = [item for item in self.release["assets"] if "_arm64.exe" not in item["name"]]
        with self.assertRaisesRegex(ValueError, "release asset missing"):
            self.update()
        self.assertFalse(self.downloaded)

    def test_bad_arm64_hash_prevents_update(self):
        self.files[f"Argus_{self.new}_arm64.exe"] = b"mismatch"
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.update()

    def test_upstream_exception_cannot_be_used_by_another_manifest(self):
        with patch.object(updater, "latest_release") as latest:
            with self.assertRaisesRegex(ValueError, "unsupported upstream"):
                updater.update_text(self.path.with_name("different.json"), self.original)
            latest.assert_not_called()

    def test_manifest_validator_rejects_wrong_arm64_hash_and_privileged_hooks(self):
        validate.validate_manifest(self.path)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "argus.json"
            self.manifest["architecture"]["arm64"]["hash"] = "bad"
            path.write_text(json.dumps(self.manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"architecture\.arm64\.hash"):
                validate.validate_manifest(path)
            self.manifest["architecture"]["arm64"]["hash"] = "a" * 64
            self.manifest["post_install"] = ["Write-Host \'Unexpected hook\'"]
            path.write_text(json.dumps(self.manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must not run install or uninstall hooks"):
                validate.validate_manifest(path)


class DesktopZipTest(unittest.TestCase):
    MDM_APP = "misterdownloadmanager"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "bucket").mkdir()
        self.files = {}
        self.releases = {}
        self.paths = {}
        for app, repo, name in (
            (self.MDM_APP, "anefzaoui/misterdownloadmanager", f"MisterDownloadManager-{NEW}-x64.zip"),
            ("pecofence", "DayuanJiang/PecoFence", f"pecofence-v{NEW}-x64-portable.zip"),
        ):
            path = self.root / "bucket" / f"{app}.json"
            self.paths[app] = path
            source = (ROOT / "bucket" / path.name).read_text(encoding="utf-8")
            path.write_text(source.replace(json.loads(source)["version"], OLD), encoding="utf-8")
            base = f"https://github.com/{repo}/releases/download/v{NEW}/"
            checksum = "SHA256SUMS.txt" if app == self.MDM_APP else name + ".sha256"
            self.files[base + name] = name.encode()
            digest = hashlib.sha256(name.encode()).hexdigest()
            self.files[base + checksum] = f"{digest}  {name}\n".encode()
            self.releases[repo] = {
                "tag_name": f"v{NEW}", "draft": False, "prerelease": False,
                "assets": [{"name": n, "state": "uploaded", "browser_download_url": base + n}
                           for n in (name, checksum)],
            }
        self.mdm_zip = self.releases[updater.MDM_REPO]["assets"][0]["browser_download_url"]
        self.peco_zip = self.releases[updater.PECOFENCE_REPO]["assets"][0]["browser_download_url"]
        self.peco_sum = self.peco_zip + ".sha256"

    def apply(self):
        def download(url):
            data = self.files[url]
            if isinstance(data, Exception):
                raise data
            return io.BytesIO(data)

        with (
            patch.object(updater, "ROOT", self.root),
            patch.object(updater, "latest_release", side_effect=self.releases.__getitem__),
            patch.object(updater, "open_url", side_effect=download),
            patch("sys.argv", ["update_releases.py", "--apply"]),
            patch("sys.stdout", new_callable=io.StringIO) as output,
        ):
            updater.main()
            return output.getvalue()

    def test_both_zip_updates_preserve_integration(self):
        result = self.apply()
        self.assertNotIn("skipped", result)
        for app, url in ((self.MDM_APP, self.mdm_zip), ("pecofence", self.peco_zip)):
            path = self.paths[app]
            validate.validate_manifest(path)
            after = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(after["version"], NEW)
            self.assertEqual(after["architecture"]["64bit"], {
                "url": url, "hash": hashlib.sha256(self.files[url]).hexdigest(),
            })
            if app == self.MDM_APP:
                self.assertEqual(after["extract_dir"], f"MisterDownloadManager-{NEW}-x64")
                self.assertNotIn("persist", after)
                self.assertEqual(after["bin"], [
                    [f"misterdownloadmanager{suffix}.exe", f"mdm{suffix}"]
                    for suffix in ("", "-cli", "-mcp", "-nmhost")
                ])
                self.assertEqual(after["shortcuts"], [["misterdownloadmanager.exe", "Mister Download Manager"]])
            else:
                self.assertEqual(after["persist"], "config")
                self.assertIn("pecofence-cli.exe", after["bin"])

    def test_missing_sidecar_skips_only_pecofence(self):
        self.releases[updater.PECOFENCE_REPO]["assets"].pop()
        before = self.paths["pecofence"].read_bytes()
        self.assertIn("release asset missing", self.apply())
        self.assertEqual(self.paths["pecofence"].read_bytes(), before)
        self.assertIn(self.mdm_zip, self.paths[self.MDM_APP].read_text(encoding="utf-8"))

    def test_bad_sidecar_or_archive_keeps_old_manifest(self):
        before = self.paths["pecofence"].read_bytes()
        line = self.files[self.peco_sum]
        for data, message in (
            (line.replace(b".zip", b".exe"), "SHA-256 missing"),
            (line + line, "duplicate SHA-256"),
            (b"invalid", "unrecognized SHA-256"),
            (b"0" * 64 + line[64:], "SHA-256 mismatch"),
        ):
            with self.subTest(message=message):
                self.files[self.peco_sum] = data
                self.assertIn(message, self.apply())
                self.assertEqual(self.paths["pecofence"].read_bytes(), before)

    def test_interrupted_mdm_download_does_not_block_pecofence(self):
        self.files[self.mdm_zip] = IncompleteRead(b"partial")
        path = self.paths[self.MDM_APP]
        before = path.read_bytes()
        self.assertIn(f"{path.name}: skipped", self.apply())
        self.assertEqual(path.read_bytes(), before)
        self.assertIn(self.peco_zip, self.paths["pecofence"].read_text(encoding="utf-8"))

    def test_rejects_package_substitution_before_network_access(self):
        with patch.object(updater, "latest_release") as latest:
            for app, path in self.paths.items():
                original = path.read_text(encoding="utf-8")
                if app == self.MDM_APP:
                    wrong = original.replace("-x64.zip", "-portable.zip")
                else:
                    wrong = original.replace("-portable.zip", "-setup.exe")
                with self.assertRaisesRegex(ValueError, "official release artifacts"):
                    updater.update_text(path, wrong)
                with self.assertRaisesRegex(ValueError, "unsupported upstream"):
                    updater.update_text(path.with_name("other.json"), original)
            latest.assert_not_called()

    def test_rejects_hooks_and_incorrect_launch_modes(self):
        for app, path in self.paths.items():
            original = json.loads(path.read_text(encoding="utf-8"))
            original["architecture"]["64bit"]["post_install"] = "unexpected"
            path.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must not run install or uninstall hooks"):
                validate.validate_manifest(path)
            del original["architecture"]["64bit"]["post_install"]
            if app == self.MDM_APP:
                original["persist"] = "data"
            else:
                original["bin"][0].pop()
            path.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "portable"):
                validate.validate_manifest(path)


if __name__ == "__main__":
    unittest.main()

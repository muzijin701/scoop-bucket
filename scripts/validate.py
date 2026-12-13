import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from update_releases import ARGUS_REPO, argus_portable_urls


ROOT = Path(__file__).resolve().parents[1]
# Transition allowlist for currently published old releases that still bundle an empty data/ directory.
# Remove each app from this set as soon as its new release (without bundled data/) is published and synced;
# once all four apps have transitioned, remove this legacy post_install check altogether.
BUNDLED_DATA_APPS = {"matlab-shell", "seu-reserve", "wechat-channels-downloader", "wx-mini-video"}


def reject_json_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def require_fields(obj, fields, location):
    if not isinstance(obj, dict):
        raise ValueError(f"{location} must be an object")
    missing = [field for field in fields if not obj.get(field)]
    if missing:
        raise ValueError(f"{location} is missing required values: {', '.join(missing)}")


def validate_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_json_constant)
    require_fields(
        manifest,
        ("version", "description", "homepage", "license", "architecture", "bin", "checkver", "autoupdate"),
        "manifest",
    )
    architecture = manifest["architecture"]
    require_fields(architecture, ("64bit",), "architecture")

    license_id = manifest["license"]
    if isinstance(license_id, dict):
        license_id = license_id.get("identifier")
    if not isinstance(license_id, str) or license_id.strip().casefold() in ("", "unknown"):
        raise ValueError("license must specify a known identifier")

    version = manifest["version"]
    if not isinstance(version, str) or not version.strip():
        raise ValueError("version must be a non-empty string")
    for arch, package in architecture.items():
        location = f"architecture.{arch}"
        require_fields(package, ("url", "hash"), location)
        if not isinstance(package["hash"], str) or not re.fullmatch(r"[0-9a-f]{64}", package["hash"]):
            raise ValueError(f"{location}.hash must be a lowercase SHA-256 digest")
        if not isinstance(package["url"], str):
            raise ValueError(f"{location}.url must be a string")
        release_url = urlsplit(package["url"])
        release_path, _, asset = release_url.path.rpartition("/")
        if (
            release_url.scheme != "https"
            or not release_url.netloc
            or not release_path.endswith(f"/releases/download/v{version}")
            or not re.search(rf"(?<![0-9.]){re.escape(version)}(?![0-9]|\.[0-9])", asset)
        ):
            raise ValueError(f"{location}.url must use v{version} in the release tag and {version} in the asset name")

    if path.stem == "argus":
        expected = argus_portable_urls(version)
        if manifest["homepage"] != f"https://github.com/{ARGUS_REPO}" or {
            arch: item["url"] for arch, item in architecture.items()
        } != expected:
            raise ValueError("Argus must use the x64 and ARM64 official portable artifacts")
        if manifest["bin"] != "argus.exe" or manifest.get("shortcuts") != [["argus.exe", "Argus"]]:
            raise ValueError("Argus must use the stable argus.exe name")
        if any(manifest.get(hook) for hook in (
            "installer", "uninstaller", "pre_install", "post_install", "pre_uninstall", "post_uninstall"
        )):
            raise ValueError("Argus must not run install or uninstall hooks")

    if path.stem not in BUNDLED_DATA_APPS:
        return
    post_install = manifest.get("post_install")
    if isinstance(post_install, str):
        post_install = [post_install]
    if not isinstance(post_install, list) or not all(isinstance(line, str) for line in post_install):
        raise ValueError("post_install must contain PowerShell commands")
    # Find the non-recursive deletion of the data directory under the install path.
    script = "\n".join(post_install)
    data_path = re.search(r"(?im)^[ \t]*(\$\w+)\s*=\s*Join-Path\s+\$dir\s+(['\"])data\2\s*$", script)
    if not data_path or not re.search(
        rf"(?im)^[ \t]*\[IO\.Directory\]::Delete\(\s*{re.escape(data_path[1])}\s*,\s*\$false\s*\)\s*$",
        script[data_path.end():],
    ):
        raise ValueError("post_install must remove the bundled data directory")


def main():
    manifests = sorted((ROOT / "bucket").glob("*.json"))
    if not manifests:
        raise SystemExit("No manifests found in bucket/")
    for path in manifests:
        try:
            validate_manifest(path)
        except (OSError, ValueError) as error:
            raise SystemExit(f"bucket/{path.name}: {error}") from None

    for filename, link in (
        ("README.md", "[English](README.en.md)"),
        ("README.en.md", "[简体中文](README.md)"),
    ):
        try:
            lines = (ROOT / filename).read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError) as error:
            raise SystemExit(f"{filename}: {error}") from None
        if lines[:3] != ["# scoop-bucket", "", link]:
            raise SystemExit(f"{filename}: expected {link} directly below the title and a blank line")

    print(f"Validated {len(manifests)} manifests and both README language links.")


if __name__ == "__main__":
    main()

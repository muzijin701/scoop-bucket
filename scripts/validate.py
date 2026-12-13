import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from update_releases import EXTERNAL_REPOS, PECOFENCE_REPO, check_external_release, external_urls, mdm_dir


ROOT = Path(__file__).resolve().parents[1]
HOOKS = {"installer", "uninstaller", "pre_install", "post_install", "pre_uninstall", "post_uninstall"}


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

    if any(HOOKS.intersection(section) for section in (manifest, *architecture.values())):
        raise ValueError(f"{path.stem} must not run install or uninstall hooks")

    repo = EXTERNAL_REPOS.get(path.stem)
    if repo:
        check_external_release(repo, manifest)
        checksum = "$url.sha256" if repo == PECOFENCE_REPO else "$baseurl/SHA256SUMS.txt"
        expected = {
            arch: {"url": url, "hash": {"url": checksum}}
            for arch, url in external_urls(repo, "$version").items()
        }
        require_fields(manifest["autoupdate"], ("architecture",), "autoupdate")
        if manifest["autoupdate"]["architecture"] != expected:
            raise ValueError(f"{path.stem} autoupdate must use the official release and checksum URLs")

    if path.stem == "argus":
        if manifest["bin"] != "argus.exe" or manifest.get("shortcuts") != [["argus.exe", "Argus"]]:
            raise ValueError("Argus must use the stable argus.exe name")
    elif path.stem == "misterdownloadmanager":
        if manifest["autoupdate"].get("extract_dir") != mdm_dir("$version") or "persist" in manifest:
            raise ValueError("MDM must update extract_dir and use AppData without portable persistence")
    elif path.stem == "pecofence":
        if manifest.get("persist") != "config" or "extract_dir" in manifest:
            raise ValueError("PecoFence must use the ZIP root and persist config")
        if (
            ["pecofence.exe", "pecofence", "--portable"] not in manifest["bin"]
            or manifest.get("shortcuts") != [["pecofence.exe", "PecoFence", "--portable"]]
        ):
            raise ValueError("PecoFence must use --portable for both GUI launchers")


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

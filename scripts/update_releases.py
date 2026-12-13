"""Update verified release versions, URLs, SHA-256 hashes and versioned extraction paths."""

import argparse
import hashlib
import json
import os
import re
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OWNER = "muzijin701"
ARGUS_REPO = "Ray-lea/Argus"
MDM_REPO = "anefzaoui/misterdownloadmanager"
PECOFENCE_REPO = "DayuanJiang/PecoFence"
EXTERNAL_REPOS = {
    "argus": ARGUS_REPO,
    "misterdownloadmanager": MDM_REPO,
    "pecofence": PECOFENCE_REPO,
}
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


def open_url(url, api=False):
    request = Request(url, headers={"User-Agent": "muzijin701-source-updater"})
    if api:
        request.add_header("Accept", "application/vnd.github+json")
        token = os.environ.get("GH_TOKEN")
        if token:
            request.add_unredirected_header("Authorization", f"Bearer {token}")
    return urlopen(request, timeout=30)


def mdm_dir(version):
    return f"MisterDownloadManager-{version}-x64"


def external_urls(repo, version):
    base = f"https://github.com/{repo}/releases/download/v{version}/"
    if repo == ARGUS_REPO:
        return {
            arch: f"{base}Argus_{version}_{cpu}.exe#/argus.exe"
            for arch, cpu in (("64bit", "x64"), ("arm64", "arm64"))
        }
    if repo == MDM_REPO:
        return {"64bit": f"{base}{mdm_dir(version)}.zip"}
    if repo == PECOFENCE_REPO:
        return {"64bit": f"{base}pecofence-v{version}-x64-portable.zip"}
    raise ValueError("unsupported upstream")


def check_external_release(repo, manifest):
    version = manifest["version"]
    current = {arch: item["url"] for arch, item in manifest["architecture"].items()}
    if manifest["homepage"] != f"https://github.com/{repo}" or current != external_urls(repo, version):
        raise ValueError(f"expected official release artifacts for {repo}")
    if repo == MDM_REPO and manifest.get("extract_dir") != mdm_dir(version):
        raise ValueError("MDM extract_dir must match the plain x64 ZIP")


def latest_release(repo):
    try:
        with open_url(f"https://api.github.com/repos/{repo}/releases/latest", api=True) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def checksum_table(text):
    checksums = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            raise ValueError("unrecognized SHA-256 checksum line")
        digest, name = match.groups()
        name = name.removeprefix("./")
        if name in checksums:
            raise ValueError(f"duplicate SHA-256 for {name}")
        checksums[name] = digest.lower()
    return checksums


def verified_hashes(repo, version, release, urls):
    base = f"https://github.com/{repo}/releases/download/v{version}/"
    assets = {a["name"]: a for a in release["assets"] if a["state"] == "uploaded"}
    download_urls = [url.removesuffix("#/argus.exe") if repo == ARGUS_REPO else url for url in urls]
    names = [url.removeprefix(base) for url in download_urls]
    # PecoFence publishes a named checksum alongside its single x64 ZIP.
    checksum_file = names[0] + ".sha256" if repo == PECOFENCE_REPO else "SHA256SUMS.txt"
    for name in [checksum_file, *names]:
        if not name or "/" in name or name not in assets:
            raise ValueError(f"release asset missing: {name}")
        if assets[name]["browser_download_url"] != base + name:
            raise ValueError(f"unexpected release asset URL: {name}")
    with open_url(base + checksum_file) as response:
        text = response.read(1024 * 1024 + 1)
    if len(text) > 1024 * 1024:
        raise ValueError(f"{checksum_file} exceeds size limit")
    checksums = checksum_table(text.decode("utf-8-sig"))
    result = {}
    for url, name in zip(urls, names):
        expected = checksums.get(name)
        if expected is None:
            raise ValueError(f"SHA-256 missing: {name}")
        digest = hashlib.sha256()
        with open_url(base + name) as response:
            for block in iter(lambda: response.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch: {name}")
        result[url] = expected
    return result


def newer_url(url, repo, old, new):
    prefix = f"https://github.com/{repo}/releases/download/"
    match = re.fullmatch(re.escape(prefix + f"v{old}/") + r"([A-Za-z0-9._-]+)", url)
    if not match or match[1].count(f"-{old}-") != 1:
        raise ValueError(f"unsupported versioned asset URL: {url}")
    return prefix + f"v{new}/" + match[1].replace(f"-{old}-", f"-{new}-")


def update_text(path, original):
    manifest = json.loads(original)
    old = manifest["version"]
    homepage = manifest["homepage"]
    packages = list(manifest["architecture"].values())
    current_urls = [item["url"] for item in packages]
    if not re.fullmatch(VERSION, old) or not current_urls:
        raise ValueError("unsupported version or empty package list")
    external = EXTERNAL_REPOS.get(path.stem)
    if external:
        repo = external
        check_external_release(repo, manifest)
    else:
        project = re.fullmatch(rf"https://github\.com/{OWNER}/([A-Za-z0-9_.-]+)", homepage)
        if not project:
            raise ValueError("unsupported upstream")
        repo = f"{OWNER}/{project[1]}"
    release = latest_release(repo)
    if release is None or release["draft"] or release["prerelease"]:
        return None
    version = re.fullmatch("v(" + VERSION + ")", release["tag_name"])
    if not version:
        raise ValueError(f"unsupported release tag: {release['tag_name']}")
    new = version[1]
    if tuple(map(int, new.split("."))) <= tuple(map(int, old.split("."))):
        return None
    if external:
        expected = external_urls(repo, new)
        urls = [expected[arch] for arch in manifest["architecture"]]
    else:
        urls = [newer_url(url, repo, old, new) for url in current_urls]
    hashes = verified_hashes(repo, new, release, urls)
    manifest["version"] = new
    if repo == MDM_REPO:
        manifest["extract_dir"] = mdm_dir(new)
    for item, url in zip(packages, urls):
        item.update(url=url, hash=hashes[url])
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write verified changes; default is read-only.")
    args = parser.parse_args()
    files = sorted(ROOT.glob("bucket/*.json"))
    if not files:
        parser.error("no manifests found")
    for path in files:
        try:
            result = update_text(path, path.read_text(encoding="utf-8"))
        except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
            print(f"::warning::{path.name}: skipped ({exc})")
            continue
        if result is None:
            print(f"{path.name}: no newer stable release")
            continue
        updated, version = result
        if args.apply:
            path.write_text(updated, encoding="utf-8", newline="\n")
        print(f"{path.name}: {'updated to' if args.apply else 'can update to'} {version}")


if __name__ == "__main__":
    main()

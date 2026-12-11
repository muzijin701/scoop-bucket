"""Update only release version, download URL and SHA-256 in this software source."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OWNER = "muzijin701"
ARGUS_REPO = "Ray-lea/Argus"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
FORMULA_VERSION = re.compile(r'(?m)^  version "(' + VERSION + r')"$')
FORMULA_ASSET = re.compile(
    r'(?m)^([ ]+)url "([^"\r\n]+)"\n((?:\1version "[^"\r\n]+"\n)?)'
    r'\1sha256 "([0-9a-fA-F]{64})"$'
)


def open_url(url, api=False):
    request = Request(url, headers={"User-Agent": "muzijin701-source-updater"})
    if api:
        request.add_header("Accept", "application/vnd.github+json")
        token = os.environ.get("GH_TOKEN")
        if token:
            request.add_unredirected_header("Authorization", f"Bearer {token}")
    return urlopen(request, timeout=30)


def argus_portable_urls(version):
    base = f"https://github.com/{ARGUS_REPO}/releases/download/v{version}/Argus_{version}"
    return {"64bit": f"{base}_x64.exe#/argus.exe", "arm64": f"{base}_arm64.exe#/argus.exe"}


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
            raise ValueError("unrecognized SHA256SUMS.txt line")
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
    files = ["SHA256SUMS.txt", *(url.removeprefix(base) for url in download_urls)]
    for name in files:
        if not name or "/" in name or name not in assets:
            raise ValueError(f"release asset missing: {name}")
        if assets[name]["browser_download_url"] != base + name:
            raise ValueError(f"unexpected release asset URL: {name}")
    with open_url(base + "SHA256SUMS.txt") as response:
        text = response.read(1024 * 1024 + 1)
    if len(text) > 1024 * 1024:
        raise ValueError("SHA256SUMS.txt exceeds size limit")
    checksums = checksum_table(text.decode("utf-8-sig"))
    result = {}
    for url, name in zip(urls, files[1:]):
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
    is_scoop = path.suffix == ".json"
    if is_scoop:
        manifest = json.loads(original)
        old = manifest["version"]
        homepage = manifest["homepage"]
        packages = list(manifest["architecture"].values())
        current_urls = [item["url"] for item in packages]
    else:
        versions = FORMULA_VERSION.findall(original)
        homepage_lines = re.findall(r'(?m)^  homepage "([^"]+)"$', original)
        matches = list(FORMULA_ASSET.finditer(original))
        if (
            len(versions) != 1 or len(homepage_lines) != 1
            or len(matches) != len(re.findall(r"(?m)^ +url ", original))
            or len(matches) != len(re.findall(r"(?m)^ +sha256 ", original))
        ):
            raise ValueError("unsupported formula layout")
        old = versions[0]
        homepage = homepage_lines[0]
        current_urls = [match[2] for match in matches]
    if not re.fullmatch(VERSION, old) or not current_urls:
        raise ValueError("unsupported version or empty package list")
    is_argus = is_scoop and path.name == "argus.json"
    if is_argus:
        expected = argus_portable_urls(old)
        current = {arch: item["url"] for arch, item in manifest["architecture"].items()}
        if homepage != f"https://github.com/{ARGUS_REPO}" or current != expected:
            raise ValueError("Argus must use both official portable artifacts")
        repo = ARGUS_REPO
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
    if is_argus:
        urls = [argus_portable_urls(new)[arch] for arch in manifest["architecture"]]
    else:
        urls = [newer_url(url, repo, old, new) for url in current_urls]
    hashes = verified_hashes(repo, new, release, urls)
    if is_scoop:
        manifest["version"] = new
        for item, url in zip(packages, urls):
            item.update(url=url, hash=hashes[url])
        return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", new
    updated_urls = dict(zip(current_urls, urls))

    def replace_asset(match):
        indent, old_url, middle, _ = match.groups()
        url = updated_urls[old_url]
        return f'{indent}url "{url}"\n{middle}{indent}sha256 "{hashes[url]}"'

    updated = FORMULA_ASSET.sub(replace_asset, original)
    return FORMULA_VERSION.sub(f'  version "{new}"', updated), new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write verified changes; default is read-only.")
    args = parser.parse_args()
    files = sorted([*ROOT.glob("bucket/*.json"), *ROOT.glob("Formula/*.rb")])
    if not files:
        parser.error("no manifests or formulae found")
    for path in files:
        try:
            result = update_text(path, path.read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError, TypeError) as exc:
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

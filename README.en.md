# scoop-bucket

[简体中文](README.md)

Personal Windows [Scoop](https://scoop.sh/) bucket by [muzijin701](https://github.com/muzijin701).

## Usage

```powershell
scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
scoop install muzijin701/<app>
```

Update or uninstall an installed app:

```powershell
scoop update muzijin701/<app>
scoop uninstall muzijin701/<app>
```

## Manifests

- [Argus](https://github.com/Ray-lea/Argus): Modern Windows task manager and system monitor (official portable x64 / ARM64 builds)
- [`matlab-shell`](https://github.com/muzijin701/matlab-shell): Interactive terminal MATLAB CLI (`msh` / `matlab-shell`)
- [`wx-mini-video`](https://github.com/muzijin701/wx-mini-video): WeChat Mini Program media sniffer and downloader TUI (`wxmv` / `wx-mini-video`)
- [`wechat-channels-downloader`](https://github.com/muzijin701/wechat-channels-downloader): WeChat Channels video and image post downloader TUI (`wcd` / `wechat-channels-downloader`)
- [`seu-reserve`](https://github.com/muzijin701/seu-lecture-reserve-http): SEU Humanities & Science Literacy Lecture reservation web console (`seu-reserve`)

## Package updates

Update the manifest only after the upstream GitHub Release is public. Use the matching release asset, verify its SHA-256, and keep any upgrade or data-migration notes. Package updates must not remove user data.

GitHub Actions checks upstream stable releases every four hours. Each package is updated independently: the required assets must be available, their SHA-256 hashes must match `SHA256SUMS.txt`, and the repository checks must pass before the bot pushes to `main`. If there is no newer release or a package fails verification, its manifest is left unchanged. Manual runs check and report changes without pushing by default.

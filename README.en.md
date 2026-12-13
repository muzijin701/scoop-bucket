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
- [Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager) (package `misterdownloadmanager`, launch command `mdm`) supports multi-connection downloads, a CLI and optional browser integration. Uses the plain x64 ZIP.
- [PecoFence](https://github.com/DayuanJiang/PecoFence) (`pecofence`) organizes desktop icons and folders. Uses the portable x64 ZIP.
- [`matlab-shell`](https://github.com/muzijin701/matlab-shell): Interactive terminal MATLAB CLI (`msh` / `matlab-shell`)
- [`wx-mini-video`](https://github.com/muzijin701/wx-mini-video): WeChat Mini Program media sniffer and downloader TUI (`wxmv` / `wx-mini-video`)
- [`wechat-channels-downloader`](https://github.com/muzijin701/wechat-channels-downloader): WeChat Channels video and image post downloader TUI (`wcd` / `wechat-channels-downloader`)
- [`seu-reserve`](https://github.com/muzijin701/seu-lecture-reserve-http): SEU Humanities & Science Literacy Lecture reservation web console (`seu-reserve`)

## MDM and PecoFence

Run the command for each app you want. Both apps add a shortcut under **Scoop Apps** in the Start menu.

```powershell
scoop install muzijin701/misterdownloadmanager
scoop install muzijin701/pecofence
```

If you installed the old `mdm` package, disable any integrations as described under removal below and exit the app. Run `scoop uninstall mdm`, then install the renamed package as shown above. Existing AppData settings, tasks and command aliases stay the same.

| App | Commands | Settings and data |
| --- | --- | --- |
| MDM | `mdm` opens the GUI, `mdm-cli` runs the CLI, and `mdm-mcp` starts the MCP server. | Settings and tasks live in `%APPDATA%\misterdownloadmanager`. Creating a writable `data` directory beside the executable activates portable mode and disables browser registration. |
| PecoFence | `pecofence` opens the GUI and `pecofence-cli status` checks its status. | The GUI command and shortcut pass `--portable`. Scoop persists `config`. Launching the executable directly defaults to AppData. Settings require WebView2. |

1. **Optional browser integration.** Run `mdm-nmhost --register` for your account, then install the extension following the [MDM guide](https://github.com/anefzaoui/misterdownloadmanager/blob/main/docs/browser-integration.md). Registration is manual.
2. **Updates.** Exit the app and update through Scoop. Avoid installing in-app updates. Register the browser host again if integration stops working after an upgrade.
3. **Removal.** Disable any startup entries and file associations you enabled. If you registered the browser host for this copy, run `mdm-nmhost --unregister` first. Exit [PecoFence](https://github.com/DayuanJiang/PecoFence/blob/main/docs/PORTABLE.md) from the tray. A normal uninstall keeps settings. Running `scoop uninstall -p pecofence` removes the persisted layout and settings. You manage MDM’s AppData and downloads separately.

## Package updates

Update the manifest only after the upstream GitHub Release is public. Use the matching release asset, verify its SHA-256, and keep any upgrade or data-migration notes. Package updates must not remove user data.

GitHub Actions checks upstream stable releases every four hours. The updater downloads each asset and compares its SHA-256 against the matching filename in the upstream `SHA256SUMS.txt`. PecoFence uses a separate `.zip.sha256` file alongside its ZIP. MDM’s extraction directory tracks its version. If an asset or checksum is missing or verification fails, the updater keeps that manifest unchanged and continues with the others.

Scheduled runs push changes to `main` after repository checks pass. Manual runs only report results by default. Locally, run `python -B scripts/update_releases.py` to check for updates and add `--apply` to write manifests. Updating manifests leaves installed apps untouched.

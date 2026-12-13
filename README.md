# scoop-bucket

[English](README.en.md)

[muzijin701](https://github.com/muzijin701) 的个人 Windows [Scoop](https://scoop.sh/) 软件源。

## 使用方法

```powershell
scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
scoop install muzijin701/<软件名>
```

更新或卸载已安装的软件：

```powershell
scoop update muzijin701/<软件名>
scoop uninstall muzijin701/<软件名>
```

## 收录软件

- [Argus](https://github.com/Ray-lea/Argus)：现代 Windows 任务管理器和系统监控（官方免安装版，x64 / ARM64）
- [Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager)（包名 `misterdownloadmanager`，启动命令 `mdm`）提供多线程下载、命令行和可选的浏览器集成，使用普通 x64 ZIP。
- [PecoFence](https://github.com/DayuanJiang/PecoFence)（`pecofence`）用于桌面分组和文件夹管理，使用 x64 便携 ZIP。
- [`matlab-shell`](https://github.com/muzijin701/matlab-shell)：终端交互式 MATLAB CLI（`msh` / `matlab-shell`）
- [`wx-mini-video`](https://github.com/muzijin701/wx-mini-video)：微信小程序媒体嗅探与下载器（`wxmv` / `wx-mini-video`）
- [`wechat-channels-downloader`](https://github.com/muzijin701/wechat-channels-downloader)：微信视频号视频与图文下载工具（`wcd` / `wechat-channels-downloader`）
- [`seu-reserve`](https://github.com/muzijin701/seu-lecture-reserve-http)：东南大学人文与科学素养讲座自动预约本地管理台（`seu-reserve`）

## MDM 和 PecoFence

按需运行对应的安装命令。两个应用都会在开始菜单的 **Scoop Apps** 中创建快捷方式。

```powershell
scoop install muzijin701/misterdownloadmanager
scoop install muzijin701/pecofence
```

如果已安装旧包 `mdm`，先按下方卸载说明解除已启用的集成并退出程序，再运行 `scoop uninstall mdm`，然后按上面的新包名安装。已有 AppData 配置和任务会保留，命令别名不变。

| 应用 | 命令 | 配置与数据 |
| --- | --- | --- |
| MDM | `mdm` 启动界面，`mdm-cli` 用于命令行，`mdm-mcp` 提供 MCP 服务 | 配置和任务保存在 `%APPDATA%\misterdownloadmanager`。避免在程序旁创建 `data`，这会启用便携模式并禁用浏览器注册。 |
| PecoFence | `pecofence` 启动界面，`pecofence-cli status` 查询状态 | 命令和开始菜单都传入 `--portable`，由 Scoop 持久化 `config`。直接双击 EXE 默认使用 AppData。设置窗口需要 WebView2。 |

1. **可选的浏览器接管**。运行 `mdm-nmhost --register` 为当前用户注册宿主，再按 [MDM 说明](https://github.com/anefzaoui/misterdownloadmanager/blob/main/docs/browser-integration.md) 安装扩展。清单不自动注册。
2. **升级**。先正常退出应用，再用 Scoop 更新。避免在应用内安装更新。若升级后浏览器接管失效，重新注册宿主。
3. **卸载**。关闭已启用的开机自启和文件关联。若为此副本注册过浏览器宿主，先运行 `mdm-nmhost --unregister`。从托盘退出 [PecoFence](https://github.com/DayuanJiang/PecoFence/blob/main/docs/PORTABLE.md)。普通卸载保留配置，`scoop uninstall -p pecofence` 会删除持久化的布局和设置。MDM 的 AppData 和下载文件由用户管理。

## 更新软件源

上游 GitHub Release 公开后再更新软件源。使用对应版本和平台的发布包，核对 SHA-256；若有升级或数据迁移说明，一并保留。更新不得删除用户数据。

GitHub Actions 每 4 小时检查一次上游正式版。更新器逐包下载并复算 SHA-256，按文件名与上游 `SHA256SUMS.txt` 核对。PecoFence 使用同名的 `.zip.sha256` 文件。MDM 的解压目录随版本号同步更新。缺包、缺少校验值或校验失败时保留该软件的原清单，继续检查其余软件。

定时任务通过仓库校验后将变更推送到 `main`。手动运行默认只报告结果。本地运行 `python -B scripts/update_releases.py` 可只读检查，加 `--apply` 才写入清单。更新清单不会升级本机应用。

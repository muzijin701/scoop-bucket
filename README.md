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
- [`matlab-shell`](https://github.com/muzijin701/matlab-shell)：终端交互式 MATLAB CLI（`msh` / `matlab-shell`）
- [`wx-mini-video`](https://github.com/muzijin701/wx-mini-video)：微信小程序媒体嗅探与下载器（`wxmv` / `wx-mini-video`）
- [`wechat-channels-downloader`](https://github.com/muzijin701/wechat-channels-downloader)：微信视频号视频与图文下载工具（`wcd` / `wechat-channels-downloader`）
- [`seu-reserve`](https://github.com/muzijin701/seu-lecture-reserve-http)：东南大学人文与科学素养讲座自动预约本地管理台（`seu-reserve`）

## 更新软件源

上游 GitHub Release 公开后再更新软件源。使用对应版本和平台的发布包，核对 SHA-256；若有升级或数据迁移说明，一并保留。更新不得删除用户数据。

GitHub Actions 每 4 小时检查一次上游正式版。每个软件独立更新：所需发布包齐全、实际文件的 SHA-256 与 `SHA256SUMS.txt` 一致，并通过仓库校验后，机器人直接推送到 `main`。没有新版或该软件校验失败时，保留原清单。也可在 GitHub Actions 手动运行，默认只验证并显示结果，不推送。

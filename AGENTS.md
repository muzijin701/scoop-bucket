# scoop-bucket

本仓是 Windows Scoop 软件源，manifest 位于 `bucket/`。

1. 定时自动更新（`.github/workflows/excavator.yml`）持续运行。`scripts/update_releases.py` 仅更新清单的版本号、下载地址与校验值，MDM 还需同步更新含版本号的 `extract_dir`。
2. 更新清单前，确认上游正式版和对应的 Windows 发布包已公开。下载并复算 SHA-256，与上游 `SHA256SUMS.txt` 中的同名条目核对。PecoFence 使用对应的 `.zip.sha256` 文件。缺失或不匹配时保留原清单。
3. 四个自研 CLI 工具均已切换为不含 `data/` 的统一发布包（默认数据目录 `~/.<主命令名>/`，支持 `--data-dir` 与 `--paths`），不再使用 `post_install` 钩子；`scripts/validate.py` 校验所有收录清单不运行安装/卸载钩子。
4. GitHub Actions 工作流引用外部 Action 时统一固定为 40 位完整提交 SHA，并在行尾注明 `# vX` 版本注释。
5. 在仓库根目录运行 `python scripts/validate.py`、`python -B scripts/test_update_releases.py`、`git diff --check` 和 `git status --short`。

未经明确授权，禁止执行 `git push`。

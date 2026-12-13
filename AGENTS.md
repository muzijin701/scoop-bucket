# scoop-bucket

本仓是 Windows Scoop 软件源，manifest 位于 `bucket/`。

1. 定时自动更新（`.github/workflows/excavator.yml`）在过渡期内照常运行；`scripts/update_releases.py` 仅负责更新 Scoop manifest（`bucket/*.json`）的版本号、下载地址与校验值。
2. 更新 manifest 前，确认上游 Release 及对应的 Windows 安装包已公开，并按上游 `SHA256SUMS.txt` 核对对应安装包的 SHA-256。
3. 过渡期逐应用切换：仍指向旧版发布包（含空 `data/` 目录）的应用保留在 `scripts/validate.py` 的 `BUNDLED_DATA_APPS` 中，其 manifest 保留在 `post_install` 中移除空 `data/` 及重解析点防护的逻辑；待某个上游工具发布不含 `data/` 的新版并同步后，移除对应 manifest 的 `post_install` 清理逻辑、从 `BUNDLED_DATA_APPS` 中移出该应用，并同步更新 `notes` 中的数据目录与迁移说明（全部切换完成后移除该旧校验）。
4. GitHub Actions 工作流引用外部 Action 时统一固定为 40 位完整提交 SHA，并在行尾注明 `# vX` 版本注释。
5. 在仓库根目录运行 `python scripts/validate.py`、`python -B scripts/test_update_releases.py`、`git diff --check` 和 `git status --short`。

未经明确授权，禁止执行 `git push`。

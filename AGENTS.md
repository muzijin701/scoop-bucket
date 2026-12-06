# scoop-bucket

本仓是 Windows Scoop 软件源，manifest 位于 `bucket/`。

1. 确认上游 Release 及对应的 Windows 安装包已公开，再更新 manifest。
2. 核对上游 `SHA256SUMS.txt`，确认对应安装包的 SHA-256 与 manifest 一致。
3. 在 `post_install` 中移除安装包附带的空便携目录 `data/`，保留对重解析点的防护。
4. 在 `notes` 中保留安装版数据位置和上游提供的升级或迁移说明。
5. 在仓库根目录运行 `python scripts/validate.py`、`git diff --check` 和 `git status --short`。

未经明确授权，禁止执行 `git push`。

# Luna 的算力中心

在线地址：https://1booniebear.github.io/luna-computing-power/

- `index.html`：单文件仪表盘；页面每 30 分钟自动刷新并重新载入。
- `refresh.py`：实测本机数据（/proc、磁盘、跑分、网络延迟、运行时版本），写回 `index.html` 的 `#snap` JSON。
- 页面倒计时按 :00 / :30 对齐；重新载入后 JS 用快照 JSON 回填数字。
- `deploy.sh`：刷新快照并推送到 GitHub Pages。

## 手动刷新并部署
```bash
python3 /sdcard/Download/DSH-Go/luna-computing-power/refresh.py
cd /sdcard/Download/DSH-Go/luna-computing-power && ./deploy.sh
```

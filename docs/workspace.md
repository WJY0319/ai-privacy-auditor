# Review workspace

Choose **Audit a website** to focus the URL field. The interactive demo uses fictional data. Website scans work without an account or model. Interactive visits show the page number, elapsed time and last reported stage. The bar indicates stages reached, not estimated time remaining. A PDF review shows elapsed time only.

## Multiple websites

1. Open **Website projects & Cookie history** and add a name and authorized public URL for each site. Projects and reports are stored in local SQLite, unencrypted by default.
2. Search or filter, then select individual projects or **Select visible**. Selection is cumulative across filters. Use **Clear** to start over.
3. Choose **Check & save**. Review the full URL list, including hidden selections, before confirming. The app visits one saved URL per project in sequence. Each visit uses the standard project check without AI, screenshots, extra paths or consent interaction.
4. **Stop after current site** leaves the active visit running. Individual site failures do not discard successes. If another scan occupies the local worker, the remaining queue pauses. **Retry unfinished** repeats only failed or skipped entries. A lost connection can hide a successful save, so inspect history before retrying.
5. Keep this tab open. Refreshing or closing it clears the queue. Completed saves remain in project history. Scheduled checks are independent.

## Local AI

Choose a model in **Local AI** and use the built-in sample test. **Remember this model on this browser** stores only its name in local storage. Uncheck the box or choose Off to remove the preference. The app checks installed models before restoring a selection. A configured server default takes precedence on initial load. Restoring a model does not download anything or start inference.

## 中文操作

首次使用可直接选择「审计网站」，也可以先体验虚构网站。普通网站审计显示当前页、实际阶段和已用时间，进度条不预测剩余时间。

在「网站项目与 Cookie 历史」中添加获授权的公开网址。搜索后可选择可见项目，切换筛选条件会保留已有选择。点击「检查并保存」，确认全部网址后逐站运行。每个项目仅访问一个已保存的入口网址，不启用 AI、额外路径、截图或同意操作。报告在本机默认明文保存。

可以在当前站点完成后停止，再重试未完成项。连接中断时请先核对历史，以免重复保存。刷新或关闭标签页会清除队列，已保存报告保留。定期检查独立运行。

本机 AI 可选。勾选「在此浏览器记住所选模型」只保存模型名。取消勾选或关闭模型即可删除偏好。恢复选择不会下载模型或自动推理。

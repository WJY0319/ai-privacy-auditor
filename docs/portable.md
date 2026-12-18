# AI Privacy Auditor · Portable / 便携版

- Website evidence now labels direct denials, possible conditions and exceptions. A later matching clause can displace the third denial so reviewers see both readings.
- 网站对照报告新增中英文句式标签和核对建议。前三处均为直接否定时，保留后续不同表述，减少误报。旧报告沿用原规则回放。

Download the archive for your computer from [Releases](https://github.com/WJY0319/ai-privacy-auditor/releases/latest). Choose a named package below, not the automatic Source code archive. Extract everything to a new folder. Keep the runtime folder beside the launcher.

| System | Package | Open |
|---|---|---|
| Apple silicon Mac | Darwin-arm64.tar.gz | Open.command |
| Windows x64 | Windows-x86_64.zip | Open.bat |
| Ubuntu x64 | Linux-x86_64.tar.gz | bash Open.sh |

Keep the console open. Use the printed local link if your browser does not open. Stop with Ctrl+C. Python is included. Website scans and the demo need Google Chrome with sandbox support. PDF review needs neither Chrome nor AI. Ollama and models are optional and separate.

These builds have no publisher certificate or Apple notarization. A security policy may block them. Verify the SHA-256 checksum against the release, follow your device policy and use the source or Docker option if blocked. Linux dialogs require Zenity. Startup errors before the launcher runs can only be reported by the OS.

Saved reviews use ~/.ai-privacy-auditor/history.sqlite3 in your home directory. This is separate from source and Docker history. Keep the database private. Removing the program does not erase it.

## 中文

在发布页按上表下载对应系统的便携包，完整解压到新目录，保留启动文件旁的 runtime 文件夹。双击 Mac 或 Windows 启动文件，Linux 运行 bash Open.sh。保持终端开启，网页未自动打开时使用终端显示的地址，按 Ctrl+C 停止。

已包含 Python。网站和示例需要启用沙箱的 Google Chrome，PDF 不需要 Chrome。Ollama 和模型可选，需单独安装。

便携包没有发行者证书或 Apple 公证。请核对发布页的 SHA-256 校验值，遵守设备安全策略。如系统拦截，请使用源码或 Docker 版。Linux 弹窗需要 Zenity，脚本运行前的拦截由系统提示。

手动保存的历史记录位于个人主目录的 .ai-privacy-auditor/history.sqlite3，与源码和 Docker 版分开存储。删除程序不会清除这些记录。

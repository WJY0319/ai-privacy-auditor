# AI Privacy Auditor v5.0.1 · Portable / 便携版

## What changed since 4.0 / 本次更新

Start with **Run demo** to inspect simulated evidence without visiting a website. For live reviews, use only authorized pages. Back up existing records before upgrading and extract the new package into a separate folder.

- Follow one finding from a policy quote or browser attempt to a human decision, owner, deadline and retest.
- Compare cookie choices and check for delayed requests after rejection. The user makes the choices. A request attempt alone cannot establish delivery or a violation.
- Preview an English or Chinese client report, tailor suggested checks to a workflow and confirm the final copy locally. Private review notes are excluded.
- Use the optional [Agent Skill](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/docs/agent-skill.md) from a source checkout for local drafts.

首次体验可运行内置示例，无需访问真实网站。仅检查已获授权的页面。升级前请备份历史记录，并将新版解压到独立文件夹。

- 对照政策原文和浏览器证据，一次保存人工结论与整改安排，跟进复测。
- 手动选择同意或拒绝，检查拒绝后的延迟连接。连接尝试本身不能证明数据送达或违法。
- 按业务场景调整核查建议，在本机预览并确认中英文客户报告。内部复核备注不进入客户 PDF。

[Sample PDF](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/docs/examples/review-en.pdf) · [中文样例](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/docs/examples/review-zh.pdf) · [Guide / 指南](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/docs/guide.md) · [Backup / 备份](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/docs/protection.md)

## Get started / 安装与启动

Download the archive for your computer from [Releases](https://github.com/WJY0319/ai-privacy-auditor/releases/tag/v5.0.1). Use the package for your system below. The automatic source archives omit the runtime. Extract everything to a new folder. Keep the runtime folder beside the launcher.

| System / 系统 | Archive / 压缩包 | Open / 启动 |
|---|---|---|
| Apple silicon Mac | `AI-Privacy-Auditor-5.0.1-Darwin-arm64.tar.gz` | Open.command |
| Windows x64 | `AI-Privacy-Auditor-5.0.1-Windows-x86_64.zip` | Open.bat |
| Ubuntu x64 | `AI-Privacy-Auditor-5.0.1-Linux-x86_64.tar.gz` | bash Open.sh |

Keep the console open. Use the printed local link if your browser does not open. Stop with Ctrl+C. Python and Chromium are included. Keep runtime/browser intact. Browser sandbox support is required. Update the full package for browser security fixes. Chromium notices are available at chrome://credits. PDF review needs neither Chrome nor AI. Ollama and models are optional and separate.

These builds have no publisher certificate or Apple notarization. A security policy may block them. Verify the SHA-256 checksum against the release, follow your device policy and use the source or Docker option if blocked. Linux dialogs require Zenity. Install fonts-noto-cjk for Chinese PDF output on Ubuntu if no Chinese fonts are available. Startup errors before the launcher runs can only be reported by the OS.

Saved reviews use `~/.ai-privacy-auditor/history.sqlite3` in your home directory. This is separate from source and Docker history. Keep the database private. Removing the program does not erase it.

**Ubuntu 24.04** may restrict user namespaces for unpacked browsers. Website reviews then require an administrator-approved AppArmor profile for the exact bundled Chromium executable, or use the Docker workflow for non-interactive reviews. Never disable the sandbox. PDF review remains available.

## 中文

在发布页按上表下载对应系统的便携包，完整解压到新目录，保留启动文件旁的 runtime 文件夹。双击 Mac 或 Windows 启动文件，Linux 运行 bash Open.sh。保持终端开启，网页未自动打开时使用终端显示的地址，按 Ctrl+C 停止。

已包含 Python 和 Chromium，无需单独安装 Chrome。保留 runtime/browser 目录并确保系统允许浏览器沙箱。请更新整个便携包以获取浏览器安全修复，PDF 不需要 Chrome。Ollama 和模型均可选，便携包不包含这两项。

便携包没有发行者证书或 Apple 公证。请核对发布页的 SHA-256 校验值，遵守设备安全策略。如系统拦截，请使用源码或 Docker 版。Ubuntu 缺少中文字体时，请安装 fonts-noto-cjk 再导出中文 PDF。Linux 弹窗需要 Zenity，脚本运行前的拦截由系统提示。

历史记录保存在个人主目录的 `.ai-privacy-auditor/history.sqlite3`，与源码和 Docker 版分开存储。删除程序不会清除这些记录。

Ubuntu 24.04 可能限制便携浏览器的用户命名空间。此时网站观测需要管理员为内置 Chromium 的具体路径配置 AppArmor，或使用 Docker 进行非交互观测。请勿关闭沙箱。PDF 功能仍可用。

## Optional Local AI / 本机 AI（可选）

Rules are free and work without a model or API key. For an optional second reading, [install and start Ollama](https://ollama.com/download) on a trusted computer.

1. The app checks memory and disk space only when you expand **Local AI**. Use **Check connection** to refresh the installed models and their sizes.
2. Use an installed model or choose one of the two downloads below. Ollama contacts the registry only after you confirm the download. Progress is per layer and can restart at zero for the next layer. Stopping the request can leave cached files. The app skips existing tags and leaves new models off.
3. Select a model and click **Run self-test**. The model analyses “We retain logs for 30 days.” The app checks the interpretation and exact quote. This test sends no report data. Passing one example does not establish accuracy on other policies.

默认使用免费规则，无需模型或 API 密钥。想用模型辅助复核时，可在可信电脑上[安装并启动 Ollama](https://ollama.com/download)。

1. 展开 **本机 AI** 时才会检查内存和磁盘空间。点击 **检测连接** 可刷新已安装模型及其大小。
2. 可以直接使用已安装的模型。应用内仅支持下载下表中的两款模型，确认后 Ollama 才会联网下载。进度按层显示，进入下一层时可能从零开始。停止请求后可能留下缓存。应用会跳过已有标签，下载完成也不会自动启用新模型。
3. 选择模型后，点击 **一键自检**。模型会分析固定例句 “We retain logs for 30 days.”，应用核对判断结果和引文，不发送报告内容。通过这一项自检无法保证其他条款的分析准确率。

| Model / 模型 | Estimated download / 预计下载 | RAM / 总内存 | Free disk / 可用空间 |
|---|---:|---:|---:|
| [`qwen3:4b`](https://ollama.com/library/qwen3:4b) | ≈ 2.5 GB | ≥ 12 GiB | ≥ 4 GiB |
| [`qwen2.5:1.5b`](https://ollama.com/library/qwen2.5:1.5b) | ≈ 986 MB | ≥ 8 GiB | ≥ 2 GiB |

The app suggests the first model in the table that fits both estimates. It checks free space on the likely model disk or falls back to the home directory’s disk. Ollama may use a different disk. The app skips suggestions when resources are low or unknown, or when running in Docker. For Docker, check resources on the Ollama host.

按表格顺序推荐首个同时满足内存和空间条件的模型，仅供参考。可用空间取自推测的模型目录所在磁盘，必要时参考主目录所在磁盘。Ollama 实际存储位置可能不同。资源不足、无法估算或使用 Docker 时不推荐模型。使用 Docker 请在运行 Ollama 的宿主机上核对资源。

For a real report, request a topic review or choose **Interpret changes locally** in a supported history comparison. This sends one unredacted excerpt and topic at a time to Ollama. Verify that your service does not forward data. AI suggestions stay in the tab and are excluded from history, print and JSON. Verify the underlying evidence yourself.

复核真实报告时，可主动选择主题复核，或在支持的历史对比中点击 **本机 AI 解读变化**。每次向 Ollama 发送一条未经脱敏的摘录和主题，请确认服务不会转发内容。AI 建议仅保留在当前页面，不写入历史、打印件或 JSON。请自行核对原始证据。

## Projects and manual Cookie choices / 项目与手动 Cookie 选择

Add an authorized public URL without credentials, query strings or fragments. Use **Check now & save** twice to compare visits in the dashboard. The first successful visit sets the baseline. Failed visits leave it intact. Checks are manual by default. You can schedule a check every 1, 7 or 30 days while the app runs. An overdue site runs once on restart. Choose Manual to stop future checks. A running visit may finish. Scheduled checks never click consent buttons or call a model.

添加获授权的公开网址，去掉账号、查询参数及片段。点击两次 **立即检查并保存**，即可在仪表盘对比两次观测。第一次成功观测建立基线，失败不会覆盖。默认手动检查，也可每 1、7 或 30 天检查一次。仅在应用运行时执行，重启后逾期项目补查一次。切回手动可停止后续排期，已开始的观测可能继续。定期检查不会点击同意按钮或调用模型。

Full reports and URL paths are stored unencrypted by default. Avoid sensitive paths. Removing a project stops its schedule and keeps its reports. Delete saved reviews and Cookie comparisons separately. Changes may reflect timing, language or extraction differences.

完整报告和网址路径默认以明文保存，请避开敏感路径。移除项目会停止排期并保留历史报告，已存报告和 Cookie 对比需分别删除。时间、语言和提取范围都可能引起差异。

Try **Compare Cookie choices → Preview sample report** offline. To compare a live site, use a graphical desktop. Open a fresh window for each choice at the same authorized URL. Wait for the workspace prompt, choose on the site, then confirm in the workspace within three minutes. Cancel if no banner appears. Do not sign in. After one rejection and one acceptance, choose **Save Cookie history** or export the combined report. Cookie names and banner signals cannot establish actual data processing or legal compliance.

展开 **Cookie 同意前后对比 → 预览示例报告** 可离线体验。实际观测时，在有图形界面的桌面上对同一获授权网址分别打开独立窗口。等待工作台提示，在网站手动选择，再于三分钟内返回工作台确认。没有弹窗请取消，不要登录。完成拒绝和同意两轮后，可选 **保存 Cookie 历史** 或导出综合报告。Cookie 名称和弹窗信号无法证明实际数据处理行为或合规性。

[All release notes / 历史版本](https://github.com/WJY0319/ai-privacy-auditor/blob/v5.0.1/CHANGELOG.md)

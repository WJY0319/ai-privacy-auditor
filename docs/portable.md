# AI Privacy Auditor · Portable / 便携版

Select an installed model in **Local AI**, then explicitly request a topic review or open **Local history & changes** and choose **Interpret changes locally** on a compatible comparison. The model selects wording and a review focus. Local checks retain the full excerpt and link it to source lines and relevant observations. Follow-up actions use bilingual templates. Inference is optional. No API key, remote fallback or model download.

在 **本机 AI** 选择已安装的 Ollama 模型，打开报告后主动点击复核，或在 **本地历史与变化对比** 中选择 **本机 AI 解读变化**。模型判断措辞和核查重点，本地规则保留原文并关联观测证据，整改建议采用双语模板。默认无需模型或 API 密钥，不会自动下载模型或转用云端服务。

Open **Project dashboard** to search by name or URL. Select a summary tile to filter the list. The chart shows distinct cross-site hosts and cookie counts for up to eight successful visits, oldest first. Select a column to reopen that visit without rescanning. In a website report, select a nonzero metric to jump to the corresponding evidence.

打开 **项目仪表盘**，可按名称、网址或概览卡片筛选。趋势图按时间展示最近八次成功观测的跨站主机数和 Cookie 数。选择柱形可直接打开当次记录，不会重新访问网站。网站报告中点击非零指标即可定位证据。

**Website projects & Cookie history** stores authorized public URLs without credentials, query strings or fragments. Add a project and choose **Check now & save** twice to see new and missing hosts, Cookie metadata and policy line changes. The first successful visit sets the baseline. Failed visits leave it intact. Use **Save Cookie history** after completing both manual choices. Reopening a pair rebuilds the report from stored evidence without visiting the site.

在 **网站项目与 Cookie 历史** 添加获授权的公开网址，不含账号、查询参数或片段。点击两次 **立即检查并保存** 可查看跨站主机、Cookie 元数据和政策行变化。首次成功观测建立基线，失败不会替换基线。手动完成两轮选择后点击 **保存 Cookie 历史**，以后可以从本地证据重新生成报告，无需访问网站。

Projects start in manual mode. Select 1, 7 or 30 days to schedule the first check one full interval later. The server checks for work every 30 seconds, one site at a time. Keep the app or container running. After downtime each overdue site runs once, then its next interval starts. A manual check does not reset the schedule. Choose Manual to stop future runs. No OS startup job, consent clicks, model calls or outbound alerts. A running visit may finish after pausing. Review changes in the project panel.

默认手动。选择每天、每周或每 30 天后，首次自动检查在一个完整周期后执行。本地服务每 30 秒查看一次到期任务，逐站运行。关闭应用或容器会暂停执行，重启后每个逾期项目补查一次并重新计时。手动检查不重置计划。切回手动可停止未来执行，已开始的访问可能继续。不会添加开机任务、点击同意、调用模型或发送外部提醒。

URLs including paths and full reports are stored unencrypted. Avoid sensitive paths. Removing a project stops future checks and preserves its reports in Local history. Delete snapshots and Cookie comparisons separately. Scheduled checks use automatic policy discovery and AU/EU/CN review checklists. Changes can reflect time, language or extraction differences.

网址路径和完整报告以明文保存，请勿添加敏感路径。移除项目会停止排期，原报告保留在本地历史中。历史报告和 Cookie 对比需分别删除。项目使用自动政策发现及澳大利亚、欧盟、中国复核清单。时间、语言及提取范围均可能引起差异。

Cookie labels are hints based on names. Review analytics and marketing matches after rejection. Where the top page exposes a complete [Cookiebot response](https://www.cookiebot.com/en/developer/), the report compares preferences, statistics and marketing switches with your manual label. Partial choices require review. Missing signals remain unknown. A match cannot verify the site's actual processing.

Cookie 用途按名称推测。拒绝后若仍有疑似统计或营销 Cookie，报告会列出对应证据。支持核对 Cookiebot 页面返回的偏好、统计和营销开关。缺少完整响应时显示未知，部分选择需人工复核。页面信号不能证明网站实际执行了选择。

Open **Compare Cookie choices → Preview sample report** for an offline example. For a live report, complete one rejection and one acceptance at the same URL in separate fresh windows, in either order. The report retains both first visits, links local rule suggestions to numbered evidence and exports combined JSON or a print-ready PDF through the browser. No model or account needed.

展开 **Cookie 同意前后对比 → 预览示例报告** 可离线体验。实际观测时，同一网址分别完成拒绝和同意两轮，顺序不限。综合报告保留两次首次访问，核查建议可通过编号追溯到证据。支持下载综合 JSON 或通过浏览器打印保存 PDF。无需账户或模型。

Compare Cookie choices on a graphical desktop. Enter an authorized URL, expand **Compare Cookie choices**, and open a fresh window. Wait for the workspace prompt before clicking the site's banner, then confirm your choice back in the workspace within three minutes. Repeat for the other choice. Cancel if no banner appears. Do not sign in.

在本机桌面版输入获授权网址，展开 **Cookie 同意前后对比**，打开独立窗口。等工作台提示后，在网站手动选择，再于三分钟内返回工作台确认。没有弹窗请取消，不要登录。重新运行可测试另一种选择，每轮可单独下载 JSON。

Download the archive for your computer from [Releases](https://github.com/WJY0319/ai-privacy-auditor/releases/latest). Choose a named package below, not the automatic Source code archive. Extract everything to a new folder. Keep the runtime folder beside the launcher.

| System | Package | Open |
|---|---|---|
| Apple silicon Mac | Darwin-arm64.tar.gz | Open.command |
| Windows x64 | Windows-x86_64.zip | Open.bat |
| Ubuntu x64 | Linux-x86_64.tar.gz | bash Open.sh |

Keep the console open. Use the printed local link if your browser does not open. Stop with Ctrl+C. Python and Chromium are included. Keep runtime/browser intact. Browser sandbox support is required. Update the full package for browser security fixes. Chromium notices are available at chrome://credits. PDF review needs neither Chrome nor AI. Ollama and models are optional and separate.

These builds have no publisher certificate or Apple notarization. A security policy may block them. Verify the SHA-256 checksum against the release, follow your device policy and use the source or Docker option if blocked. Linux dialogs require Zenity. Startup errors before the launcher runs can only be reported by the OS.

Saved reviews use ~/.ai-privacy-auditor/history.sqlite3 in your home directory. This is separate from source and Docker history. Keep the database private. Removing the program does not erase it.

**Ubuntu 24.04** may restrict user namespaces for unpacked browsers. Website reviews then require an administrator-approved AppArmor profile for the exact bundled Chromium executable, or use the Docker workflow for non-interactive reviews. Never disable the sandbox. PDF review remains available.

Ubuntu 24.04 可能限制便携浏览器的用户命名空间。此时网站观测需要管理员为内置 Chromium 的具体路径配置 AppArmor，或使用 Docker 进行非交互观测。请勿关闭沙箱。PDF 功能仍可用。

## 中文

在发布页按上表下载对应系统的便携包，完整解压到新目录，保留启动文件旁的 runtime 文件夹。双击 Mac 或 Windows 启动文件，Linux 运行 bash Open.sh。保持终端开启，网页未自动打开时使用终端显示的地址，按 Ctrl+C 停止。

已包含 Python 和 Chromium，无需单独安装 Chrome。保留 runtime/browser 目录并确保系统允许浏览器沙箱。请更新整个便携包以获取浏览器安全修复，PDF 不需要 Chrome。Ollama 和模型可选，需单独安装。

便携包没有发行者证书或 Apple 公证。请核对发布页的 SHA-256 校验值，遵守设备安全策略。如系统拦截，请使用源码或 Docker 版。Linux 弹窗需要 Zenity，脚本运行前的拦截由系统提示。

手动保存的历史记录位于个人主目录的 .ai-privacy-auditor/history.sqlite3，与源码和 Docker 版分开存储。删除程序不会清除这些记录。

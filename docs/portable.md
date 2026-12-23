# AI Privacy Auditor v4.0.0 · Portable / 便携版

## Review workflow / 客户审计流程

Choose **Client workspace** to register a site, confirm its approval and open the latest evidence. Client reports put overdue work first and separate quoted text from suggested actions.

首次使用可选择「客户工作台」，依次完成建档、网站登记和授权。确认后手动启动检查。客户综合报告优先列出逾期事项，并区分政策引文和整改建议。

## Client PDF and optional encryption / 综合报告与可选加密

Select a client to print a consolidated report. Back up before enabling encryption. Recovery requires an empty workspace and pauses authorizations and schedules. Keep the passphrase safe. [Instructions / 操作说明](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/docs/protection.md)

选中客户后可生成综合报告。加密前请先备份，口令无法找回。恢复需要空工作区，恢复后授权和定时检查均暂停。

## Client workspace / 客户治理工作台

Select a client before adding sites. Record approval dates, review evidence gaps, assign owners and link retests. Single-user local storage is unencrypted by default. [Guide / 指南](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/docs/clients.md)

先选择客户再添加网站。登记授权期限后运行检查，按客户查阅证据、分派整改并关联复测。单人本地使用，数据默认未加密。

## Access and evidence / 访问与证据范围

Select an assisted desktop visit only where permitted. After a rate limit, stop and request a PDF. Notice-only reports exclude behavioral observations. [Guide / 指南](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/docs/access.md)

网站允许时可使用桌面人工辅助。限流后请停止访问，可先使用客户提供的 PDF。仅政策报告不包含网站行为观测。

## Batch checks / 批量审计

Choose **Audit a website** for a one-time visit, or select saved projects and confirm **Check & save** to run them in sequence. Stop after the current site or retry unfinished visits. The queue stays in the current tab. Reports are saved locally without encryption by default. [Workspace guide](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/docs/workspace.md)

在客户与项目勾选网站并确认网址后，系统逐站检查并默认明文保存报告。可以在当前站点完成后停止，再重试未完成项。关闭标签页会丢失队列。模型偏好仅在勾选后由浏览器记住。

## Review workspace / 复核工作台

Filter excerpts by result, resume interrupted page checks and narrow saved tasks by status, page and priority. Ambiguous passages can go directly to manual review. [Local model results and limits](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/benchmarks/validation35.md)

按结果筛选摘录，中断后继续未完成的核查。保存到本机后可按状态、页面及优先级筛选整改任务。含糊表述可直接转人工核对。

## Local review and extraction / 本机复核与正文提取

Choose a local model, then select **Review all pages locally**. Identical excerpts for the same topic share one inference. Check qualified text manually. This release also handles more shadow components, linked tabs and delayed notices. [Results and limits](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/benchmarks/validation34.md)

选择本机模型后点击「本机复核全部页面」。相同主题和摘录只分析一次。新增混合组件、关联标签页和延迟正文处理，带限定语的条款仍需人工核实。

## Page evidence / 逐页证据

Open **Multiple pages & screenshots** and enable page comparison before running the built-in demo. Review four pages, save locally and open trends. Optional JPEGs may include personal data. Download separately before switching reports. Choose **Suggest pages from this URL** to review links before scanning. The client PDF now covers selected pages. Screenshots require a separate one-time opt-in.

展开「多页面与截图」，勾选对比后运行示例。保存到本机即可查看趋势。截图可能含个人信息，切换报告前请单独下载。可从网址发现页面，勾选后再访问。客户 PDF 包含所选页面，加入截图需另行勾选，仅本次有效。

[Guide / 使用说明](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/docs/page-evidence.md)

## Evidence and report quality / 证据与报告质量

- Distinguish general notices from generators, checklists and specialist policies. Recognize additional multilingual link labels.
- Retain adjacent exceptions alongside direct denials. Review the two clauses together before assigning priority. Earlier reports keep their original comparison rules.
- Follow numbered actions from the executive summary into the full evidence appendix. Check text coverage, source host, comparison and catalog versions, and the extracted text digest when available.

支持更多语言的政策链接，减少将模板、检查清单和专用声明选为通用政策的情况。识别否定句后的相邻限定语，保留原文和行号供复核。专业报告用任务编号关联管理层摘要和证据附录，增加正文覆盖情况、来源主机、规则版本和文本摘要值。

[Website observations and evaluation limits / 真实网站观测与评测边界](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/benchmarks/validation31.md)

History controls now wait for an active refresh to finish. This prevents a click on a stale row from being silently ignored. 历史记录刷新时暂时禁用操作，避免点击未生效。

## Evidence review / 证据复核

- Local AI checks more English and Chinese negations, consent conditions, headings and mixed clauses. Ambiguous readings stay with the reviewer. AI remains optional and off by default.
- The offline catalog adds nine exact Amplitude, PostHog and Segment hosts. SDK assets, SDK APIs and event endpoints have different review steps. An attempt alone cannot confirm delivery.
- Analytics citations distinguish named services from category mentions. Short or incomplete sources limit the conclusions. Retests across different comparison or service rules keep both snapshots for manual review.
- Remediation steps identify who should check what, from consent triggers to deletion logs. The reviewer decides when a task is resolved.

本地 AI 增加对否定范围、同意前提、标题及混合语句的核查。服务目录新增九个精确主机名，区分脚本资源、多用途接口和事件接口。分析服务的引用区分具体名称和通用类别。正文不足或复测规则版本变化时提示人工核对。报告提供责任角色、复测动作及需核实的记录。

[Evaluation and limitations / 评测与局限](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/benchmarks/insights.md)

## Interactive demo / 交互示例

[Open the demo / 打开交互示例](https://wjy0319.github.io/ai-privacy-auditor/)

Choose an online store, SaaS workspace or company website. Compare fictional cookie choices and decide whether a changed policy is enough to close a task. The demo runs in the page without a scan, AI or saved history. In the app, open Quick start to use the bundled copy offline.

选择电商、SaaS 工作区或企业官网，对比模拟 Cookie 状态并判断是否可以关闭整改任务。示例仅在页面中运行，不扫描网站、不调用模型、不保存历史。桌面端可从快速入门打开离线副本。

## Optional report feedback / 自愿反馈

At the end of a report, select a rating and topic to preview a draft locally. Opening GitHub sends only the preset choices in the issue URL. Review and submit there if you wish. Copying the project link shares only the repository address.

在报告末尾选择评价和主题，即可在本机预览草稿。打开 GitHub 时，反馈链接仅携带预设选项和模板信息。请在 GitHub 核对后自行决定是否提交。复制项目链接只会复制仓库地址。

## Remediation & retests / 整改任务与复测

1. Save a review locally. Open **Remediation & retests** under the executive summary. Select Pending, In progress or Resolved, add a note of up to 1,000 characters and choose **Save task**. Filter by saved status. History shows the number of explicitly tracked and resolved tasks.
2. After making changes, repeat the review and save it. For a website project, use **Check now & save** or a scheduled visit. Reopen the original report, refresh its records and choose the later review on the task. Confirm the same page or PDF version family. Only later reports of the same type and host are offered. Project baselines are restricted to the same project while it exists.
3. Compare the two observations, then save the linked retest and your decision. Reopen a saved link with **Compare evidence**. The app compares the matching host, cookie metadata, policy wording or source coverage. Changes or missing evidence alone cannot prove a fix. Missing text, different policy sources or incomplete extraction can prevent comparison. Only a person marks a task resolved or reopens it.

Each task retains its current state, note and one retest link. Edits require an explicit save. Local SQLite storage is unencrypted by default. Avoid secrets. Deleting the original report removes its task records. Deleting a retest detaches the link. Notes stay out of the evidence JSON, client PDF and model prompts. No cloud service or AI model is required.

1. 保存审计报告后，在管理层摘要下展开 **整改任务与复测**。选择待处理、处理中或已解决，填写最多 1,000 字符的备注，点击 **保存整改**。可按已保存的状态筛选，历史列表显示已跟踪和已解决的任务数。
2. 整改后重新审计并保存。网站项目可使用 **立即检查并保存** 或定期检查。重新打开原始报告，刷新记录，选择对应任务的后续报告。仅提供同类型、同主机且时间更晚的记录。项目仍存在时，项目基线只匹配该项目的后续观测。请确认是同一页面或同一份 PDF 的不同版本。
3. 对照两次证据，保存复测关联与人工判断。之后可点 **比对证据** 重新查看。按任务对照主机请求、Cookie 元数据、政策措辞或正文覆盖范围。证据变化或本次未观测到均不能证明已修复。来源变化、文本缺失或提取不完整时可能无法判断。任务由人工关闭，也可重新打开。

每项任务保留当前状态、备注和一条复测关联，修改后需单独保存。数据库在本机默认明文存储，请勿填写敏感信息。删除原报告会清除其整改记录，删除复测报告只解除对应关联。备注不进入证据 JSON、客户 PDF 或模型请求。此功能免费，无需云服务或模型。

## Client PDF reports / 客户 PDF 报告

Open a website or PDF review, expand **Client details & PDF options**, and optionally enter a client, project, preparer and report reference. Choose **Client PDF** and select **Save as PDF** in the browser. Use A4 and disable browser headers and footers. The original print view remains available.

The executive summary counts tasks and shows up to three first actions. P1 flags a possible conflict with a direct denial. P2 covers gaps, conditions and uncertain scope. P3 covers routine verification. The order guides investigation and does not determine legality or severity. Document reviews have no browser observations. Verify each source before recommending changes.

**Executive summary only** omits the evidence appendix. A full report can include hostnames, cookie names, original excerpts, line numbers and PDF page references. Review the file before sharing. Optional fields stay in this tab for this report and are excluded from saved history, JSON and model requests. Neither export includes AI suggestions. No model, subscription or API key is required.

在网站或 PDF 复核结果中展开 **客户信息与 PDF 设置**，可选填客户、项目、编制人或机构及报告编号。点击 **客户 PDF**，在浏览器选择「另存为 PDF」，建议用 A4 并关闭浏览器页眉页脚。原有打印视图仍可使用。

管理层摘要按任务计数，列出最多三项优先行动。P1 表示直接否定条款与观测可能冲突，P2 表示证据缺口、条件或范围待核实，P3 表示常规复核。优先级只表示核查顺序，不能据此判断违法或严重程度。文档复核没有浏览器观测证据。

勾选 **仅管理层摘要** 可省略证据附录。完整版可能包含主机名、Cookie 名称、原文摘录、行号和原始 PDF 页码，分享前请检查。客户字段只用于当前标签页的本份报告，不写入历史、JSON 或模型请求。客户报告不包含 AI 建议，免费使用，无需模型或 API 密钥。

## Get started / 安装与启动

Download the archive for your computer from [Releases](https://github.com/WJY0319/ai-privacy-auditor/releases/tag/v4.0.0). Use the package for your system below. The automatic source archives omit the runtime. Extract everything to a new folder. Keep the runtime folder beside the launcher.

| System / 系统 | Archive / 压缩包 | Open / 启动 |
|---|---|---|
| Apple silicon Mac | `AI-Privacy-Auditor-4.0.0-Darwin-arm64.tar.gz` | Open.command |
| Windows x64 | `AI-Privacy-Auditor-4.0.0-Windows-x86_64.zip` | Open.bat |
| Ubuntu x64 | `AI-Privacy-Auditor-4.0.0-Linux-x86_64.tar.gz` | bash Open.sh |

Keep the console open. Use the printed local link if your browser does not open. Stop with Ctrl+C. Python and Chromium are included. Keep runtime/browser intact. Browser sandbox support is required. Update the full package for browser security fixes. Chromium notices are available at chrome://credits. PDF review needs neither Chrome nor AI. Ollama and models are optional and separate.

These builds have no publisher certificate or Apple notarization. A security policy may block them. Verify the SHA-256 checksum against the release, follow your device policy and use the source or Docker option if blocked. Linux dialogs require Zenity. Startup errors before the launcher runs can only be reported by the OS.

Saved reviews use `~/.ai-privacy-auditor/history.sqlite3` in your home directory. This is separate from source and Docker history. Keep the database private. Removing the program does not erase it.

**Ubuntu 24.04** may restrict user namespaces for unpacked browsers. Website reviews then require an administrator-approved AppArmor profile for the exact bundled Chromium executable, or use the Docker workflow for non-interactive reviews. Never disable the sandbox. PDF review remains available.

## 中文

在发布页按上表下载对应系统的便携包，完整解压到新目录，保留启动文件旁的 runtime 文件夹。双击 Mac 或 Windows 启动文件，Linux 运行 bash Open.sh。保持终端开启，网页未自动打开时使用终端显示的地址，按 Ctrl+C 停止。

已包含 Python 和 Chromium，无需单独安装 Chrome。保留 runtime/browser 目录并确保系统允许浏览器沙箱。请更新整个便携包以获取浏览器安全修复，PDF 不需要 Chrome。Ollama 和模型均可选，便携包不包含这两项。

便携包没有发行者证书或 Apple 公证。请核对发布页的 SHA-256 校验值，遵守设备安全策略。如系统拦截，请使用源码或 Docker 版。Linux 弹窗需要 Zenity，脚本运行前的拦截由系统提示。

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

[All release notes / 历史版本](https://github.com/WJY0319/ai-privacy-auditor/blob/v4.0.0/CHANGELOG.md)

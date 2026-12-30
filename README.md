![AI Privacy Auditor · AI 隐私审计](https://raw.githubusercontent.com/WJY0319/WJY0319/main/assets/privacy.svg)

# AI Privacy Auditor · AI 隐私审计

[![Tests](https://github.com/WJY0319/ai-privacy-auditor/actions/workflows/tests.yml/badge.svg)](https://github.com/WJY0319/ai-privacy-auditor/actions/workflows/tests.yml)
[Community Edition 5.0.1](https://github.com/WJY0319/ai-privacy-auditor/releases/latest) · [Apache-2.0](LICENSE) · [中文说明](#中文说明) · [Contribute](CONTRIBUTING.md)

**Local-first privacy reviews for developers and privacy teams**

**面向开发者与隐私团队的本地网站隐私审计工具**

When a site adds a new analytics service, does its privacy notice still describe what visitors encounter? AI Privacy Auditor lets teams compare policy clauses with cross-site requests and cookie metadata observed in an isolated browser, assign follow-up work and retest after a change.

网站接入新的分析工具后，原来的隐私政策还能准确描述用户的实际体验吗？AI Privacy Auditor 帮助团队在本机对照政策条款与浏览器记录，找出需要核实的差异，分配整改任务，再用复测结果验证改动。

> **Evidence for review · 证据边界**
>
> A request attempt alone cannot establish data transfer or a legal violation. 观察到请求尝试，不能单独证明数据已传输或网站存在违规行为。

**[Try the interactive demo · 交互示例](https://wjy0319.github.io/ai-privacy-auditor/)** · **[Download for desktop · 桌面版](https://github.com/WJY0319/ai-privacy-auditor/releases/latest)** · [Docker or source](docs/deployment.md) · [User guide](docs/guide.md) · [Give feedback](https://github.com/WJY0319/ai-privacy-auditor/issues/new?template=feedback.yml)

No account, API key or model required. The built-in demo uses simulated pages. Optional local AI runs through Ollama and is off by default.

## Inside a 5.0 review · 从证据到交付

A browser tried to contact an address the team could not identify. Who operates it? Which feature needs it? Follow **A02** from the decision brief to the evidence appendix and the follow-up checklist in the same simulated review.

**[Read the English sample PDF](docs/examples/review-en.pdf)** · **[查看中文报告样例](docs/examples/review-zh.pdf)** · [How to review a finding](docs/guide.md#human-review--人工复核)

![Simulated decision brief for shop.example.com with the suggested first action and the evidence behind A02](docs/examples/decision-brief.png)

1. **Check the source.** Match a policy passage to a request attempt or cookie. See where the evidence stops.
2. **Record a decision.** Confirm an issue, accept an explanation, flag a false positive or request more evidence. Save the decision and follow-up together.
3. **Prepare the handoff.** Choose a workflow such as checkout to tailor the suggested checks. Review the client copy before exporting. Internal review notes stay out of the PDF.

在模拟报告中，沿着 **A02** 查看一次外部连接的记录、建议核查的供应商材料和复测方法。复核人可一次保存结论与整改安排。导出时选择业务场景只会调整核查建议，不会替你执行下单或登录操作。

[Agent Skill and local PDF drafts](docs/agent-skill.md) · [Evidence checks and limitations](benchmarks/validation52.md) · [Release notes](CHANGELOG.md)

## From observation to retest · 从观测到复测

| Step · 步骤 | What to inspect · 核查内容 |
| --- | --- |
| Observe · 观测 | Compare separate visits before a choice, after rejection and after acceptance. 分别记录选择前、拒绝后和同意后的浏览器行为。 |
| Review · 核实 | Check whether the notice names a provider or only a category. 区分政策点名的服务商与仅提及的服务类别。 |
| Retest · 复测 | Link a new visit to the original task and compare evidence. 将新记录关联至原任务，标明已解决和仍待核实的事项。 |

**[中文操作指南](#中文说明)** · [Desktop walkthrough](#try-a-retest-in-the-desktop-app) · [Deployment](docs/deployment.md)


## Start a client review

Choose **Start a client review** on the home screen. For the first client, enter the approved page, permission reference and dates together. Check the scope, then choose **Check and save**. [First-use rehearsal](benchmarks/first-review.md) [Client workflow](docs/clients.md) · [Offline detection checks](benchmarks/validation40.md)

## Client reports and storage

Select a client to compare visits and print an evidence report with APP and GDPR review references. Use **Local storage & backup** for optional database encryption and encrypted recovery. [Reporting and recovery guide · 客户报告与数据恢复](docs/protection.md)

## Client workspace

Create a client, add approved entry URLs and record authorization dates before running project checks. Reopen evidence by client, assign owners and due dates, and link later retests. Local single-user storage is unencrypted by default. [Guide and limits · 客户治理工作台与授权范围](docs/clients.md) · [Australian checks](benchmarks/australia38.md)

## Restricted or incomplete visits

Use a permitted desktop-assisted visit or review an official notice separately. The report distinguishes missing evidence from observed behavior. [Client review guide](docs/access.md) · [Australian field checks](benchmarks/australia37.md)

## Review multiple sites

Open **Projects & Cookie history**, add authorized public URLs, select projects and choose **Check & save**. Verify every URL in the confirmation, including selections hidden by filters. [Batch checks, recovery and local settings](docs/workspace.md)

## First visit

Choose **Guide me** for a guided setup. Switch between **Key issues**, **What to request** and **Priorities** in the decision brief. Search **Saved reports** by client, website, date or report ID. Use **Work checklist** to check evidence, materials and outstanding tasks. [Four steps](docs/guide.md#four-steps)

Choose **Supplement policy** in a website report to add a policy URL or searchable PDF. Save a new analysis and keep the original visit. [How to check applicability](docs/guide.md#supplement-a-website-report) · [Website checks and limitations](benchmarks/validation46.md)

Open **Client PDF** in step 4. Enter a reviewer, check the preview, confirm and select **Download PDF**. The local app generates the file. If you recorded client replies, choose what to share first. [Client report guide](docs/guide.md#client-pdf-reports--客户-pdf-报告)

Open **Client questions → Replies & materials** to record sent dates, reply summaries and redacted files. [Follow up locally](docs/guide.md#replies-and-materials)

Choose **Save for later** to pause a review. Home highlights one priority across client work, standalone website checks and PDF reviews. **Continue task** reopens the saved task without visiting the website again. [Daily workflow](docs/guide.md#daily-work)

Open **Client questions** in a report to select questions and requested materials. Preview or copy the draft, or download a text file. Your team's suggested actions stay separate. [Guide](docs/guide.md#client-questions)

To start a review, select **Guide me**. Choose a website, client or policy, then confirm the source and optional checklists. Domain hints run locally. You can change or clear them before the visit. [Walkthrough](docs/guide.md#guided-review)

[Explore three fictional sites in your browser](https://wjy0319.github.io/ai-privacy-auditor/). Select a scenario, compare cookie choices and decide whether a change in wording closes a task. The static demo does not scan sites, save decisions or call a model. GitHub Pages serves the page. For an offline copy, open **Guide me → Take a tour** in the app, or open [demo.html](auditor/demo.html) from a local checkout.

## Try a retest in the desktop app

Extract the entire [portable archive](https://github.com/WJY0319/ai-privacy-auditor/releases/latest). Keep the runtime folder beside the launcher. Python and Chromium are included.

| Platform | Launch in the extracted folder |
| --- | --- |
| Apple silicon Mac | Open `Open.command` |
| Windows x64 | Open `Open.bat` |
| Ubuntu x64 | Run `bash Open.sh` |

Builds are unsigned. Check [security prompts and compatibility](docs/portable.md) and follow your device policy.

1. Select **Run demo** → **Save locally**. The simulated visit shows three cross-site hosts and one cookie.
2. Choose **New review** → **Advanced options** → **Run changed demo** → **Save locally**.
3. In **Local history & changes**, reopen the **earlier** report. Expand **Review findings, remediation & retests** and select the later record on the **Retention** task.

The notice now says **90 days** instead of **180 days**. Check deletion logs and backup schedules before closing the task. The browser cannot verify server-side deletion.

![Demo retest comparing both retention clauses with the task still in progress](docs/retest-en.png)

## Reading the evidence

[Page discovery, multi-page PDF, remediation and saved trends · 多页面审计、截图与趋势](docs/page-evidence.md)

[Qwen2.5 and Qwen3 comparison](benchmarks/validation35.md) · [Local AI across selected pages](docs/page-evidence.md#review-selected-pages-locally) · [v3.4 website checks and error analysis](benchmarks/validation34.md)

[Official Agent Skill](docs/agent-skill.md) · Ask your assistant for an offline demo, a passive website check or a local PDF draft. Available in this source checkout.

**Provider named** points to wording about that service. **Category only** means the notice mentions analytics in general. A script request alone cannot confirm event delivery. If rules changed between reports, rerun both checks with the same version. [Local model evaluation and limits](benchmarks/insights.md)

## Choose a workflow

| Goal | How |
| --- | --- |
| Compare consent choices | Use the desktop app and make your own choices in separate browser sessions. Compare before, reject and accept observations. [Guide](docs/guide.md) |
| Review a policy offline | Open a local PDF, inspect source quotes and export a client PDF or evidence JSON. [Guide](docs/guide.md) |
| Repeat checks | Save a project, schedule local checks or use the [CLI and GitHub Actions](docs/automation.md). |
| Run with Docker | From the cloned repo run `docker compose up -d --build --wait`, then open [localhost](http://127.0.0.1:8769/). Interactive consent windows require desktop mode. [Deployment](docs/deployment.md) |

Only review sites you trust and have permission to visit. Live pages run scripts and can see your IP address. A request attempt does not establish data transfer or a legal violation. Saved reports and notes are unencrypted on disk by default. Project checks save results automatically. Optional AI receives the selected topic and unredacted excerpt.

[Website tests and error analysis](benchmarks/validation31.md) · [Model evaluation](benchmarks/insights.md) · [Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Apache-2.0](LICENSE)

## 中文说明

**[查看 5.0 中文模拟报告](docs/examples/review-zh.pdf)** · [按场景准备客户 PDF](docs/guide.md#tailor-a-client-pdf--按场景准备客户-pdf)

[官方 Agent Skill](docs/agent-skill.md) · 用自然语言发起本地检查，生成中文或英文 PDF 草稿。当前提供源码版。

首次使用可从首页选择 **开始客户审计**，一次登记客户、网址与授权。核对范围后点击 **检查并归档**。在决策摘要切换 **重点问题**、**所需材料** 和 **整改顺序**。打开 **审计工作清单** 查看进度。可在 **历史报告** 按客户、网站、日期或编号搜索。[四步操作说明](docs/guide.md#四步操作)

可在网站报告中选择 **补充政策**，预览政策网址或本地 PDF，沿用原访问证据重新分析。[如何核实适用范围](docs/guide.md#补充网站报告) · [实测结果与局限](benchmarks/validation46.md)

点击第 4 步 **客户 PDF**，填写复核人，核对预览并勾选确认，点击 **下载 PDF** 在本机生成文件。如已登记客户回复，先选择可以交付的内容。[客户报告说明](docs/guide.md#client-pdf-reports--客户-pdf-报告)

打开 **客户核查清单 → 回复与材料**，可登记发送日期、追加回复、收集脱敏材料并在首页跟进。[操作说明](docs/guide.md#回复与材料)

首页的 **需要你跟进** 汇总逾期整改、客户授权和复测事项。点击即可回到对应位置，不会自动访问客户网站。[日常工作](docs/guide.md#日常工作)

在报告中打开 **客户核查清单**，选择要问的问题和所需材料，预览后复制或下载。内部整改建议单独显示。[操作说明](docs/guide.md#客户核查清单)

点击 **带我操作**，选择网站、客户或政策，核对来源与地区清单后开始。域名提示由本机生成，可修改或清空。[操作说明](docs/guide.md#分步审计)

AI Privacy Auditor 在本机对照隐私政策原文、跨站请求和 Cookie 元数据，方便你追踪整改、复测并导出报告。无需注册、购买 API 或安装模型。可选的本地 Ollama 分析默认关闭。

**[免安装交互示例](https://wjy0319.github.io/ai-privacy-auditor/)** · **[下载桌面包](https://github.com/WJY0319/ai-privacy-auditor/releases/latest)** · [安装说明](docs/portable.md#中文) · [完整指南](docs/guide.md#中文说明) · [Docker 部署](docs/deployment.md#中文操作)

在线示例由 GitHub Pages 托管，使用虚构数据，不扫描真实网站、不保存选择、不调用模型。也可在本机应用的 **带我操作 → 查看演示** 离线体验。下方步骤适用于桌面端。

完整解压后保留启动器旁的 runtime 目录。Apple 芯片 Mac 打开 `Open.command`，Windows x64 打开 `Open.bat`，Ubuntu x64 运行 `bash Open.sh`。安装包内含 Python 和 Chromium，未签名，请遵守设备安全策略。

### 客户项目与证据管理

- **授权与范围**　进入「客户工作台」新建客户，登记获授权的网址与有效期。保存授权后仍需手动启动检查。[客户工作流](docs/clients.md)
- **跟进与报告**　按客户查看历史记录，指定负责人和截止日期，关联复测，并导出含 APP 与 GDPR 复核参考的报告。可在本地存储设置中启用数据库加密和加密恢复。[报告与备份](docs/protection.md)
- **访问受限**　如果页面无法完整加载，可在许可范围内使用桌面辅助访问，或单独查阅官方政策。报告会区分证据缺失和已观察到的行为。[受限访问指南](docs/access.md)
- **多站点检查**　在项目列表中选择已授权的网址，确认时逐项检查，包括被筛选条件隐藏的项目。[批量检查](docs/workspace.md)

### 用内置示例试一次复测

1. 点击 **运行内置示例 → 保存到本机**。模拟页面会产生三个跨站主机和一个 Cookie，无需访问真实网站。
2. 点击 **新建审计 → 高级选项 → 运行变更版示例 → 保存到本机**。
3. 在 **本地历史与变化对比** 中重新打开**较早的报告**，展开 **整改任务与复测**，在 **数据保留** 任务中选择较新的记录。

政策里的保留期限从 **180 天改成了 90 天**。确认后台删除日志和备份清理周期后，再决定是否关闭任务。

![内置示例中两次保留期限的原文对照与待核实事项](docs/retest-zh.png)

“原文提及服务名”和“仅匹配通用类别”分别标明分析服务的证据范围。脚本加载不能证明事件送达。若两份报告使用不同的服务目录或对照规则，请用同一版本重新建立基线并复测。[网站验证及误报漏报分析](benchmarks/validation31.md) · [本地模型评测与局限](benchmarks/insights.md)

桌面端支持手动选择拒绝或同意，并与选择前的观测对比。也可离线查看政策 PDF，或通过[命令行与自动化](docs/automation.md#中文快速入门)重复检查。

仅访问可信且获授权的网站。真实访问会运行网页脚本并暴露访问 IP。请求尝试无法证明已传输数据或存在违法行为。本机保存的报告和备注默认未加密，项目检查会自动保存结果。启用模型后，所选主题与未脱敏原文片段会发送给本地模型。

**[反馈体验](https://github.com/WJY0319/ai-privacy-auditor/issues/new?template=feedback.yml)** 时请写明系统、版本和卡住的步骤。请用模拟数据复现，避免公开真实网址、报告或凭据。[参与贡献](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

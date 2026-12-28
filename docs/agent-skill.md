# AI Privacy Auditor Agent Skill

[Skill instructions](../.agents/skills/ai-privacy-auditor/SKILL.md) · [Local setup](deployment.md)

## Try it in a chat

Use the source checkout containing this skill. With Python 3.13 and sandboxed Chrome installed, run `bash Start.command --check` on macOS, `bash start.sh --check` on Linux or `.\Start.bat --check` on Windows. Initial dependency setup needs internet access. Open the trusted checkout in an assistant that supports repository skills under `.agents/skills`. If necessary select the linked SKILL.md explicitly. The assistant needs permission to run local commands and launch Chrome. No local server, Agensi account or paid model is required by the auditor.

> Use $ai-privacy-auditor to create an English executive PDF from the offline demo.

> 用 $ai-privacy-auditor 离线演示一次，生成中文完整 PDF，告诉我还要核实什么。

For a live visit replace the placeholder with an approved public page.

> I own https://example.org/ and authorize a passive review. Create a full English PDF draft.

> 我有权检查 https://example.org/ 。请检查这个页面的隐私政策、第三方请求与 Cookie，生成中文管理层摘要 PDF。

The assistant turns the request into arguments for the local scanner. It can also return counts without producing a file. The full draft contains priorities, evidence and follow-up actions. The short version focuses on decisions. Review the PDF locally before sharing. Agent drafts have no reviewer signature and do not enter project history. Use the app for saved engagements, consent comparisons and reviewed client delivery.

## Local command examples

From the source root, use a fresh filename per run. On Windows substitute `.venv\Scripts\python.exe` for `.venv/bin/python`.

```sh
.venv/bin/python -m auditor.agent --demo --lang zh --pdf reports/example-zh.pdf
.venv/bin/python -m auditor.agent --demo --lang en --summary --pdf reports/example-en.pdf
.venv/bin/python -m auditor.agent --demo
```

For an authorized page only, replace `--demo` with `--authorized --url 'https://example.org/'`. The flag records no legal proof. Supply a public address without credentials, query or fragment. A visit can load third-party resources and a linked notice. Failed visits do not fall back to demo data. A partial draft documents gaps. A failed export does not automatically repeat a visit.

## Privacy boundaries / 隐私边界

The agent host handles your chat and arguments under its own settings. The command reports aggregate counts, policy coverage, simulation, partial and draft status. The auditor processes evidence locally and renders the draft offline. It does not upload the PDF to a model. The document may include hostnames and policy excerpts. Keep it outside synced or shared folders. For confidential sites, use the local command directly if your assistant sends chat or tool input to a remote service.

首次使用可先在包含此技能的源码目录运行启动脚本并加上 `--check`，然后在支持项目技能的助手中打开该目录。用上面的中文指令试跑。无需打开网页工作台。只有离线示例不访问真实站点。正式审计前请确认授权范围，网址和聊天内容可能由助手服务商处理。敏感网址可直接在本机终端运行，不放入聊天。PDF 为待复核草稿，请在本地核对证据后再决定是否交付。观测到连接尝试不等于已跟踪用户或违反法规。

## Regression checks / 联动回归检查

Run `python -m unittest tests.test_agent tests.test_skill_contract tests.test_compat46 -v` in the source environment. These checks use simulated pages with Chrome. They exercise both commands shown in the skill instructions, compare them with the application’s /audit endpoint, read the exported PDFs and check the behavior when a policy link points back to the original page. The normal CI suite also tests the mobile recovery action. A separate CI step installs the Python package outside the checkout to catch missing report assets. These checks cover the local commands, not natural-language routing by third-party assistants.

If the link stays on the same page, the auditor keeps the visit observations without copying the storefront as policy evidence. If no link was identified, the policy may be published elsewhere. Ask for a direct link or PDF. Skill runs do not create project history entries. The web workspace can supplement an existing saved visit.

发现页内弹窗或未切换正文的链接时，程序保留网站观测，并标明政策正文待补充。没有发现链接也不能说明网站没有政策。可向网站负责人索取现行政策直达链接或 PDF。Skill 不会自动创建历史记录。需要将补充材料与原始访问关联时，请从网页工作台开始并保存审计。

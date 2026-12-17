# Automate a privacy review

[中文快速入门](#中文快速入门)

Use Python 3.13 in a virtual environment. Install Chrome for scans, including the simulated browser. Offline comparison needs no browser. Run from the extracted release folder.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
privacy-auditor scan --demo original --out reports/base
privacy-auditor scan --demo revised --baseline reports/base/report.json --config examples/privacy.yml --out reports/current
privacy-auditor compare reports/base/report.json reports/current/report.json --out reports/offline
```

The revised demo replaces a host and a Cookie and changes retention from 180 to 90 days. Compare reads the earlier file first and the later file second. It also accepts two exported PDF reports. Verify that the documents correspond. Web reports must share a final hostname and visit type.

For a public site you control, replace the example URL. Real scans expose the runner IP and execute page scripts. Use an isolated runner without secrets or access to private networks.

```bash
privacy-auditor scan https://example.com --out reports/base-site
privacy-auditor scan https://example.com --baseline reports/base-site/report.json --config examples/privacy.yml --out reports/new-site --fail-on-change
```

Use `--policy-url` for a trusted official notice. Preserve the same source, language and visit conditions. Save a reviewed baseline separately. There is no automatic promotion. The default output folder is `reports/latest`. Reusing an output folder replaces its two generated files. Read output only from the current successful run or a completed comparison.

## Outputs and rules

- `report.json` contains policy text, observations, review prompts and an `automation` section with enabled checks, signals and differences including up to 200 changed lines. It can contain old text and Cookie names. Keep it private. Replay validates the underlying audit fields. Recompute the delta with both originals.
- `summary.md` and stdout show counts and fixed labels. No policy excerpts, Cookie names or domains are included.
- [Example YAML](../examples/privacy.yml) supports exact, case-insensitive hostnames. Exceptions suppress only the new-host signal. Subdomains require separate entries. All three checks default to true. A new Cookie metadata combination includes name, domain, Secure, HttpOnly and SameSite. Text is compared line by line. Changes in extraction can trigger review.
- Default exit 0 reports findings without blocking. With `--fail-on-change`, 1 indicates a selected change and 2 indicates an error or unavailable required comparison, including missing baseline, missing text, truncation or changed policy source. Input and execution errors return 2 in either mode. No exit code establishes compliance.

## GitHub Actions

Copy this job into a workflow on a trusted branch. The first action runs the original simulation. The second checks its revision. Production users should pin the action to a reviewed commit, run after a successful deployment and supply a trusted baseline file on the runner. Use a fixed authorized URL, never a URL taken from untrusted pull request text. Runner costs depend on your GitHub plan.

```yaml
name: Privacy review
on: workflow_dispatch
permissions:
  contents: read
jobs:
  review:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: '3.13'
      - id: base
        uses: WJY0319/ai-privacy-auditor@v1.4.0
        with:
          demo: original
      - uses: WJY0319/ai-privacy-auditor@v1.4.0
        with:
          demo: revised
          baseline: ${{ steps.base.outputs.report }}
          fail-on-change: 'false'
```

For a deployment remove the first simulation and replace the second step's inputs with your own `url`, `baseline`, optional `policy-url`, `config` and `fail-on-change`. Check out the caller repository if it contains the rules. File inputs resolve from the workspace. The action writes a GitHub step summary and exposes temporary runner paths as `report` and `summary`. It does not upload artifacts or retain a baseline between jobs. Skip automatic uploads of private reports.

## 中文快速入门

在项目根目录按本文第一组命令安装并运行两个示例。扫描需要 Chrome，离线对比只读取导出的两份 JSON。无需运行网页服务、Ollama 或付费 API。示例将保存期限从 180 天改为 90 天，同时替换一个跨站主机和一个 Cookie。先传旧报告，再传新报告。网站须为同一最终主机和访问类型。PDF 请自行确认属于同一文档的两个版本。

- 每次输出完整的 `report.json` 和仅含统计、提醒类别的 `summary.md`。默认目录为 `reports/latest`，重复使用同一目录会替换输出。请将确认过的基线另存，避免上传含新旧正文和 Cookie 名称的 JSON。
- [规则示例](../examples/privacy.yml) 支持精确主机名，子域名单独填写。允许清单只影响新增主机提醒。三个检查默认开启。Cookie 属性变化也可能触发新增提醒。正文按行比较，最多展示 200 行变动。
- 默认发现变化仍返回 0。启用 `--fail-on-change` 后，命中所选检查返回 1。缺少基线、需要对比的正文缺失、被截断或来源不同返回 2。两种模式下输入或执行错误均返回 2。变化只提示复核。
- 上方工作流可手动运行。接入真实部署时，在可信部署成功后使用固定的获授权公开网址，并准备经过审核的基线文件。仅使用隔离、无敏感凭据的运行环境。不要从外部提交中读取待访问网址。Action 只将统计写入任务摘要，完整文件保留在运行器临时目录，不跨任务保存。GitHub 运行费用取决于套餐和用量。

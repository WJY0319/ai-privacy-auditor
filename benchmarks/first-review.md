# First client review / 首次客户审计验收

## 2026-12-27 · Development build 5.0.0

### From a typed URL to a saved PDF

Start with a loaded empty workspace. Enter `shop.example.com` using the ordinary website form. The test substitutes an offline browser fixture at the scanner boundary, checks the submitted URL and rejects the demo button route. It does not contact a public site. Confirm that the leading finding shows a contact attempt to metrics.example.org. The operator and purpose remain unknown. Ask for a mapping between external addresses, suppliers and business functions. Do not infer a violation.

Open the linked question, return to the report, choose the PDF format, add the fictional client and reviewer, preview and approve. For the full report, jump to the action list. The benchmark intercepts the operating system print dialog and renders the approved document with Chromium's PDF engine. The run ends when the file has been written. It checks extracted text for the recipient, reviewer, host, simulation label, task ID and the presence or absence of detailed request evidence.

| Locale and Chrome viewport | Full PDF | Summary PDF |
| --- | ---: | ---: |
| Chinese 1280 × 900 | 4.82 s | 4.70 s |
| Chinese 375 × 812 | 4.64 s | 4.60 s |
| English 1280 × 900 | 3.92 s | 3.93 s |
| English 375 × 812 | 3.93 s | 3.89 s |

Each cell is a single automated run. Both formats took 11 actions. Previously the Chinese desktop run took 13, including leaving the dialog to find the client field. Preview now takes 8 actions instead of 11 for the full report. The additional jump to the action list is included after preview. Each field entry, click or checkbox counts once. These numbers exclude keystrokes, scrolling, OS print controls, startup and language choice. The narrow viewport uses desktop Chrome.

Run `python -m benchmarks.first_export --chinese --output check.pdf` with the test dependencies and local Chrome. Use a new output filename for each run. Add `--mobile` for narrow layout or `--summary` for the short PDF. Omit `--chinese` for English.

### 五分钟目标的情景估算

自动化计时不包含阅读与人工判断。为估算首次使用的时间，另计 90 秒，其中填写网址和选择入口 15 秒，理解首项发现并查阅客户问题 40 秒，填写交付信息和选择版本 20 秒，确认与系统另存为操作 15 秒。再按每分钟 300 个中文阅读单位或 180 个英文阅读单位估算逐页阅读时间。每个汉字和每段连续的英文字母或数字各计一个单位。这些是本轮测试的假设，尚无真人数据支持。

| 桌面场景 | 阅读单位 | 自动化时间 + 90 秒 + 阅读时间 |
| --- | ---: | ---: |
| 中文摘要，1 页 | 321 | 2 分 39 秒 |
| 中文完整版，3 页 | 1,097 | 5 分 14 秒 |
| 英文摘要，1 页 | 184 | 2 分 35 秒 |
| 英文完整版，3 页 | 683 | 5 分 22 秒 |

摘要可用于初步沟通。完整证据核实、客户回复、实际网络延时和人工验证都可能增加用时。不要为了达到时间目标跳过复核。真人验收应以实际保存并重新打开正确的 PDF 为终点，另行记录复核准确性、求助次数和超时原因。

## 2026-12-26 · Development build 4.8.0

A first-time compliance officer has a client name, permission reference, approved page and valid dates. The task starts on a loaded home screen with empty history. The operator must check the scope, obtain a saved report, find the question linked to the leading finding and preview a report for the client. No external message is sent.

| Route | Actions to scope | To saved report | To preview | Browser time to preview |
| --- | ---: | ---: | ---: | ---: |
| Earlier guided path, Chinese desktop | 12 | 13 | 18 | 4.51 s |
| Simplified, Chinese desktop | 8 | 9 | 14 | 4.45 s |
| Simplified, English desktop | 8 | 9 | 14 | 3.86 s |
| Simplified, Chinese, 375 × 812 | 8 | 9 | 14 | 4.22 s |
| Simplified, English, 375 × 812 | 8 | 9 | 14 | 3.84 s |

Counts are cumulative. Filling one field, clicking a control or checking a box each count once. Six fields include the reviewer at preview. Each row is one local Playwright run. The site and address verification are simulated, using the offline example with the actual local client workflow and browser. Mobile results use a narrow Chrome viewport. Times exclude launch, language selection, reading, obtaining permission and live network delay. The time differences are not a speed comparison. We measured fewer operations, not human task time.

Run `python -m benchmarks.first_review` from the repository with the test dependencies and Chrome installed. Add `--chinese`, `--mobile` or `--legacy` to exercise the respective paths. The original workspace path remains available via **Full setup**. The automated acceptance test also checks invalid dates, retaining fields on Back, reconfirmation, explicit name inclusion and the print handoff with printing stubbed.

## 真人验收方法（尚未执行）

请从未用过本产品的合规人员在空白工作区独立操作。测试前准备一个确实获准检查的测试网站和有效授权记录，别把示例域名当作真实授权。不给操作提示，不提供带答案的操作手册。

**给体验者的任务**　为这位客户检查指定页面。找到你认为最值得核实的一项发现，用自己的话说出观察到了什么、还有什么不能确定、需要向客户索取什么。准备一份可供复核的报告，不发送。

**记录方式**　从首页可操作时开始，分别记录首份已归档报告出现、说清发现与下一步、打开交付预览的时间。记录求助、回退、误点和网站等待时间，不保存客户敏感内容。遇到访问受限时单独记录，不能当作成功完成。

**五分钟目标**　300 秒内在无需帮助的情况下取得正确客户的报告，并能解释一项发现及下一步。误把观测认作违法、检查未授权页面、误把预览当作发送均需记录为失败。另报交付预览耗时。自动化演练不能替代此次验收。

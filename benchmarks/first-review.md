# First client review / 首次客户审计验收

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

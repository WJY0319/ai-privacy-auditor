# Page evidence and saved trends

In the local web app, open **Multiple pages & screenshots**. Check **Compare additional pages** and run the built-in demo for a four-page walkthrough. About has the same wording at another address, Pricing changes the retention period, and Support has no policy link. The hosted interactive tour is separate.

Select **Suggest pages from this URL** to load the starting page and inspect up to 500 anchor links. The app proposes one same-origin path per recognized category. It skips parameters, fragments and common action paths. Check the selected paths before running. Login and signup links are landing pages only. The app never fills forms. Manual paths remain available.

For a live audit, use the final public URL without parameters. Enter up to three distinct public paths, one per line, such as `/about` and `/pricing`. Each page starts a fresh browser session. Only select pages you have permission to review. No recursive crawling or consent clicks. Paths are stored in the report, so avoid private identifiers. A manual notice applies to the main page only. A final navigation outside the requested origin is rejected for multi-page evidence. Redirects and subresources can still contact other origins.

Compare the policy addresses separately from the first differing passage. The comparison collapses whitespace and ignores URL queries and fragments in displayed sources. Translation, dates, dynamic content and navigation can cause differences. Missing, short or truncated text cannot establish agreement. Review the source before drawing conclusions. The site summary counts unique hosts, providers and cookie name/domain pairs across successful pages. P1–P3 represent review order. Tasks stay separate by page, including a wording review when notices differ. After saving, use the remediation panel to add notes and link a later successful check of the same page set. Reordering paths is supported. Missing pages cannot clear prior findings. The general two-record comparison focuses on the main page.

### Review selected pages locally

Choose a local model and select **Review all pages locally**. The app sends one selected excerpt per topic per page to the local model, reusing identical topic and text pairs within the run. It skips truncated text and detected adjacent exceptions. Open each page to compare line numbers, source text and suggested checks. A failed or skipped reading requires manual review. Stop interrupts the queue. Choosing another model or replacing the report clears results. Only the rule evidence is exported. AI remains off by default.

Filter the page review by **Manual review**, **Pending or interrupted** or **Evidence checked**. Stopping a run keeps completed readings in this tab. Resume to retry failed or outstanding items. Switching reports, changing models or starting another review clears that progress. Manual deferrals are complete decisions. Local rules can withhold a suggestion without inference. Check quoted periods and same-topic requests against the relevant source before acting.

For saved reports, open **Remediation & retests**. Combine status, priority and page filters. The resolved count is scoped to the selected page and priority. Each task keeps its own note and retest link.

If the finder suggests a redirected HTTPS homepage, verify the new address before accepting it. Confirm the page selection again. See [validation notes](../benchmarks/validation34.md). Additional evidence is in the page cards and downloaded JSON. Scheduled checks remain single-page.

**Capture viewports** applies once. Form fields and frames receive best-effort masks. Other visible information can remain, including names and account details. Use only public pages. The app returns JPEGs separately from the signed report. Save images individually before replacing the report or discard all images. Only their SHA-256 digests enter JSON and local history. The full client PDF includes a page register. For images, check each preview and opt in under **Client details & PDF options**. The checkbox resets after printing. The executive-only export omits the register and screenshots. A PDF with images retains them even after local history is deleted. Verify a downloaded image on macOS with `shasum -a 256 filename.jpg`. A match verifies file correspondence only.

Select **Save locally → Show saved trends**. From up to 80 same-host records through the selected time, the chart shows the last eight matching main URLs, page sets, manual policy settings and demo languages. Save again after changes. Each bar column has its own scale. Hosts, cookie name/domain pairs and recognized providers are counted once across pages. Incomplete visits get gaps. Policy Δ counts changed texts over comparable texts versus the previous matching visit. Rule updates, geography and timing can affect counts. History is unencrypted by default. Delete a saved record to remove it from trends. Separately downloaded images remain on disk.

## Recognition notes

Exact host references are embedded in service matches. Asset loads and SDK API attempts do not prove event delivery. New cookie name hints draw on [Segment](https://www.twilio.com/docs/segment/connections/sources/catalog/libraries/website/javascript), [Amplitude](https://www.amplitude.com/docs/sdks/analytics/browser/cookies-and-consent-management) and [Snowplow](https://docs.snowplow.io/docs/sources/web-trackers/cookies-and-local-storage/). Names can be customized and are insufficient to establish actual purpose.

## 中文操作

可按结果筛选摘录，中断后在当前标签页继续未完成的核查。切换模型、报告或开始另一轮复核会清除进度。已保存的任务支持按状态、页面和优先级组合筛选。

在本机选择模型后，点击「本机复核全部页面」。相同主题和摘录在本次复核中只分析一次。截断内容和检测到相邻例外的摘录留给人工核对。切换模型或报告会清除推理结果。若网站跳转，请先核对建议的新地址。

本地应用中展开「多页面与截图」，勾选「对比附加页面」后运行内置示例。真实网站请使用跳转后的公开地址，每行填写一个同源路径，最多三个。各页独立访问，手动指定的政策仅适用于主页面。政策地址和正文分别比较，语言或日期变化也可能造成差异。点击「从此网址发现页面」，检查候选路径并勾选后再运行。网站概览跨页去重，整改任务按页保留，复测时使用相同页面组合。客户 PDF 包含逐页证据索引；如需附图，请先核对预览，再在「客户信息与 PDF 设置」中单独勾选。已导出的图片和 PDF 需自行保管。

截图仅本次有效，表单遮挡可能不完整。切换报告前请单独保存所需图片。历史记录仅含图片摘要，删除记录不会删除已下载的文件。选择「保存到本机」后点击「查看已保存的趋势」，比较相同范围最近最多八次记录。跨页去重，缺测显示横线。政策变化的分母仅含前后都有足够正文的页面。

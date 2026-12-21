# Page evidence and saved trends

In the local web app, open **Multiple pages & screenshots**. Check **Compare additional pages** and run the built-in demo for a four-page walkthrough. About has the same wording at another address, Pricing changes the retention period, and Support has no policy link. The hosted interactive tour is separate.

For a live audit, use the final public URL without parameters. Enter up to three distinct public paths, one per line, such as `/about` and `/pricing`. Each page starts a fresh browser session. Only select pages you have permission to review. No recursive crawling or consent clicks. Paths are stored in the report, so avoid private identifiers. A manual notice applies to the main page only. A final navigation outside the requested origin is rejected for multi-page evidence. Redirects and subresources can still contact other origins.

Compare the policy addresses separately from the first differing passage. The comparison collapses whitespace and ignores URL queries and fragments in displayed sources. Translation, dates, dynamic content and navigation can cause differences. Missing, short or truncated text cannot establish agreement. Review the source before drawing conclusions. Summary, remediation tasks, local AI, two-record comparison and client PDF focus on the main page. Additional evidence is in the page cards and downloaded JSON. Scheduled checks remain single-page.

**Capture viewports** applies once. Form fields and frames receive best-effort masks. Other visible information can remain, including names and account details. Use only public pages. The app returns JPEGs separately from the signed report. Save images individually before replacing the report or discard all images. Only their SHA-256 digests are included in saved evidence. Verify a downloaded image on macOS with `shasum -a 256 filename.jpg`. A match verifies file correspondence only.

Select **Save locally → Show saved trends**. From up to 80 same-host records through the selected time, the chart shows the last eight matching main URLs, page sets, manual policy settings and demo languages. Save again after changes. Each bar column has its own scale. Hosts, cookie name/domain pairs and recognized providers are counted once across pages. Incomplete visits get gaps. Policy Δ counts changed texts over comparable texts versus the previous matching visit. Rule updates, geography and timing can affect counts. History is unencrypted. Delete a saved record to remove it from trends. Separately downloaded images remain on disk.

## Recognition notes

Exact host references are embedded in service matches. Asset loads and SDK API attempts do not prove event delivery. New cookie name hints draw on [Segment](https://www.twilio.com/docs/segment/connections/sources/catalog/libraries/website/javascript), [Amplitude](https://www.amplitude.com/docs/sdks/analytics/browser/cookies-and-consent-management) and [Snowplow](https://docs.snowplow.io/docs/sources/web-trackers/cookies-and-local-storage/). Names can be customized and are insufficient to establish actual purpose.

## 中文操作

本地应用中展开「多页面与截图」，勾选「对比附加页面」后运行内置示例。真实网站请使用跳转后的公开地址，每行填写一个同源路径，最多三个。各页独立访问，手动指定的政策仅适用于主页面。政策地址和正文分别比较，语言或日期变化也可能造成差异。摘要、整改、客户 PDF 仅针对主页面，完整逐页证据见 JSON。

截图仅本次有效，表单遮挡可能不完整。切换报告前请单独保存所需图片。历史记录仅含图片摘要，删除记录不会删除已下载的文件。选择「保存到本机」后点击「查看已保存的趋势」，比较相同范围最近最多八次记录。跨页去重，缺测显示横线。政策变化的分母仅含前后都有足够正文的页面。

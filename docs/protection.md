# Client reports and protected storage · 客户综合报告与数据保护

## Prepare a report

Open the project dashboard, select a client and choose **Client report / PDF**. The local tab uses the current UI language. Review the evidence, then select **Print / Save PDF** and choose your browser's PDF destination. Disable browser headers and footers. Allow the local pop-up if prompted. This reads archived evidence without visiting sites or running a model.

- Completion is manually resolved tasks divided by all saved tasks for the client, including retained records after project removal. No saved tasks displays a dash. Untracked evidence stays outside this denominator. Retest links do not automatically close tasks.
- Trend compares totals of potential discrepancy rows across each eligible current site's latest two visits. Each pair must share an app version and have adequate text coverage. A failed latest attempt excludes the site. Pair dates can differ. The site history shows up to eight observations, including older versions, with a dash for evidence gaps. Changes may reflect timing, region or collection differences.
- Evidence IDs refer to snapshot hash prefixes. R and C number the original request and cookie lists from one. L is a policy line. The report includes saved tasks, plus untracked comparison items and selected policy excerpts from current sites. Client contacts, approval references, owner names and internal notes are excluded. **Review URLs, client names and original excerpts for sensitive content before sharing.** PDFs and JSON are unencrypted exports.
- The selected [Australian Privacy Principles](https://www.oaic.gov.au/privacy/australian-privacy-principles/read-the-australian-privacy-principles) and [GDPR articles](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) are review prompts. Check applicability, personal data, legal basis and exceptions separately. The mapping covers notice, collection, disclosure, analytics, marketing, retention, transfers and selected rights. A host name alone establishes neither a recipient nor a transfer. Cookie-specific rules require separate review.

## Back up, encrypt and restore

1. Use a trusted single-user device and a loopback-only service. Close other app instances and save edits. In **Local storage & backup**, choose **Download encrypted backup**. Provide a unique passphrase of at least 12 characters. Keep the downloaded .apa file and its passphrase separately. Verify recovery in a new, isolated workspace before relying on the backup.
2. To protect the active database, choose **Encrypt local database**. Set and confirm the database passphrase. This replaces the local file, covering all clients, reports, tasks, projects and saved Cookie comparisons. Earlier copies, disk remnants and existing exports remain outside its protection. Use operating-system disk encryption. Older app versions cannot open the vault.
3. **Lock & reload** removes the service's session key. Stop the service when finished. Closing a tab alone does not lock it. Other open tabs or downloads can retain visible data. Any local client with access to the unlocked service can read records. While locked, scheduled checks pause. After unlocking, overdue schedules can resume.
4. Restore only a trusted backup in an empty, unencrypted workspace using **Restore to empty workspace**. For a separate source installation use a fresh checkout and reports directory. Desktop bundles share the same user history, so use a separate OS account for a recovery drill. The restored database uses the backup passphrase. Verify clients, archived evidence and tasks before re-enabling grants and schedules. No merge or overwrite is offered.
5. There is no password reset. An independently protected backup is the recovery path. The app uses scrypt and AES-256-GCM with fresh nonces, in-memory SQLite and atomic file replacement. Backups are limited to 128 MiB and exclude browser preferences, model weights, separate downloads and unsaved items. Encrypted reads load the whole database into memory. Keep sufficient RAM and disk space. Use one service process per database.

## 中文指南

在客户与项目选择客户，点击「客户综合报告 / PDF」。浏览器打开本地预览，检查内容后点击「打印 / 另存为 PDF」，选择保存为 PDF，关闭浏览器自带页眉页脚。报告不需要联网或调用模型。客户、网址与政策摘录可能含敏感内容，分享前请核对。报告不收录档案联系人、授权编号、任务责任人和内部备注。

完成率按人工标记解决的任务数除以全部已保存任务数计算，包括已移除项目留存的任务。没有已保存任务时显示横线。复测关联不自动结项。趋势以当前各站最近两份同版本、正文覆盖充分的归档作对比，最近访问失败的站点不参加汇总。每站最多展示八次记录，证据不足显示横线。R、C、L 分别对应请求序号、Cookie 序号和政策行号。APPs 与 GDPR 条款仅作人工复核提示，需另行确认适用范围、例外和专项规则。

- **先备份。** 保存修改，关闭其他实例，在「本地存储与备份」下载加密备份。口令至少 12 位，与 .apa 文件分开保管。上限 128 MiB，不含浏览器设置、模型、独立导出文件和未保存内容。请先用隔离工作区试恢复。
- **再加密。** 选择「加密本机数据库」，设置独立口令。整个数据库将被替换，原有副本、磁盘残留、已导出文件不受保护。旧版本无法读取加密库。数据库解锁时整库载入内存，建议同时启用系统磁盘加密。
- **使用后锁定。** 解锁对整个本地服务有效，关闭标签页不会自动锁定。使用「锁定并刷新」或停止服务，同时关闭其他已打开的报告。锁定期间定时检查暂停，解锁后可能补查。请在可信个人设备上使用。
- **恢复。** 在未加密的空工作区选择「恢复到空工作区」，只使用可信备份。桌面便携包共用当前系统用户的历史目录，可在独立系统账户下演练。恢复后沿用备份口令，先核对客户、归档和整改记录，再逐项启用授权及定时检查。口令无法找回，请保留可独立解锁的备份。

'use strict'
const el = id => document.getElementById(id)
function preferredLanguage() {
  try {
    const saved=localStorage.getItem('language')
    if (saved==='en'||saved==='zh') return saved
  } catch {}
  return navigator.language.toLowerCase().startsWith('zh')?'zh':'en'
}
let en = preferredLanguage()==='en'
let current, download, enabled = false, busy = false, error = 0
const t = (english, chinese) => en ? english : chinese
const words = {
  '收集':'Collection',
  '访问分析':'Analytics','共享':'Sharing','第三方':'Third parties','跨境传输':'International transfers',
  '删除请求':'Deletion requests','撤回同意':'Consent withdrawal','数据保留':'Retention',
  '支付组件':'Payment tools','支付页面':'Checkout','内容分发':'Content delivery',
  '广告与衡量':'Advertising and measurement','字体资源':'Fonts','访问验证':'Access verification',
  '同意管理':'Consent management','标签加载':'Tag loading','Google 标签服务':'Google tags','未识别':'Unknown','原文覆盖不足':'Limited source coverage','用途待核实':'Verify endpoint purpose',
  '有相关表述':'Related wording','服务未识别':'Check the provider','无可用正文':'No policy text',
  '所分析文本未匹配':'No text match','潜在差异，需核实':'Potential discrepancy',
  '无法验证':'Cannot verify','有相关摘录':'Related excerpt','候选正文待核对':'Check the source',
  '正文较短，可能仅为简介':'Short text, possibly an overview only','未提取到正文':'No text extracted','未发现候选链接':'No policy link found',
  '候选页读取失败或被拦截':'Policy page failed or was blocked',
  '肯定':'Affirmative','否定':'Negative','有条件':'Conditional','不明确':'Unclear'
}
const label = key => en ? (words[key] || key) : key
const questions = {
  AU: {
    '数据保留':'When information is no longer needed, what reasonable steps ensure destruction or de-identification? Do recordkeeping duties or exceptions apply?',
    '共享':'Does disclosure serve the original purpose? For other purposes, what consent or exception applies?',
    '跨境传输':'Is information disclosed overseas? What reasonable steps preceded disclosure, or which exception applies?'
  },
  EU: {
    '数据保留':'How long is storage necessary? Is the period or the method for setting it disclosed where required?',
    '共享':'Does the applicable notice identify recipients or categories of recipients?',
    '跨境传输':'For transfers to third countries or international organisations, which adequacy decision, safeguards or derogation applies?'
  },
  CN: {
    '数据保留':'Is the retention period disclosed where required? Is it the shortest necessary period, subject to statutory exceptions?',
    '共享':'Is this entrusted processing or provision to another handler? Check oversight, notice and separate consent requirements as applicable.',
    '跨境传输':'For overseas transfers, check the transfer mechanism, notice, separate consent and exemptions under current rules.'
  }
}
function add(parent, tag, text, cls) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  if (cls) node.className = cls
  parent.append(node)
  return node
}
const report = el('report')
function explain(section,text) {
  const note=add(section,'p',text,'sectionSummary transient')
  section.querySelector('h2').after(note)
}
// Reading aids are local UI state. Keep the report and its original quotations intact.
const openGuides=new Set()
function termGuide(parent,key,title,entries) {
  const guide=add(parent,'details',null,'termGuide transient')
  guide.dataset.guide=key
  add(guide,'summary',title)
  const list=add(guide,'dl')
  for(const [name,meaning] of entries){
    add(list,'dt',name)
    add(list,'dd',meaning)
  }
  guide.open=openGuides.has(key)
  guide.ontoggle=()=>{
    if(!guide.isConnected)return
    if(guide.open)openGuides.add(key)
    else openGuides.delete(key)
  }
  parent.querySelector('.sectionSummary')?.after(guide)
}
function reportGuide(web) {
  const entries=[
    [t('Evidence labels','证据分级'),t('Observed facts describe a browser record or policy passage. Investigate possible differences under the same conditions. Where evidence is insufficient, collect the missing records first.','已确认事实仅描述浏览器记录或政策原文。值得调查表示存在需要在相同条件下核实的疑点。证据不足时，先补齐相关材料。')],
    [t('Review order','核查顺序'),t('P1 means check a possible conflict first. P2 means gather more evidence. P3 means confirm the details. These are work priorities, not fines or risk scores.','P1 优先核对可能的冲突，P2 补充证据，P3 例行确认。数字表示处理顺序，不能用来推算处罚或风险程度。')],
    [t('Tasks and evidence','任务和证据'),t('A01 is a task number. Open Evidence to see its source, record an owner and note what would resolve the question.','A01 是任务编号。点击「查看依据」找到对应记录，注明由谁负责、还需要什么材料。')],
    [t('Source coverage','原文覆盖范围'),t('The tool can only check text it recovered. If text is missing or short, check the full official policy for this region and date.','工具只能核对成功读取的文字。正文缺失或过短时，先找到适用地区和日期对应的完整政策。')]
  ]
  if(web)entries.unshift(
    [t('Potential discrepancies','潜在差异'),t('The policy appears to rule out something the browser may have observed. Check the same feature, region and consent choice before drawing a conclusion.','政策似乎说不会做某件事，而页面上出现了相关迹象。先核对是否为同一功能、地区和同意状态。')],
    [t('Needs review vs. tasks','待核实与任务数'),t('The counter covers one group of comparisons. Tasks also cover other groups, unclear policy wording and missing material. Do not add the totals together.','「待核实」只统计一类对照结果。任务还包括其他对照结果、含糊的条款和缺失的材料，两者不能相加。')],
    [t('Cross-site host','跨站主机'),t('An address outside the site, such as an image server. Several addresses may belong to one supplier. This count does not tell you how many companies tracked visitors.','页面尝试连接的其他站点地址，例如存放图片的服务器。同一供应商可以使用多个地址，不能据此计算有多少家公司追踪了访客。')],
    ['Cookie',t('A small record the browser stores, for example to remember a language choice. Its name alone cannot tell you whether it tracks a person.','浏览器保存的小段记录，例如记住语言选择。只看名称无法判断它是否用于追踪个人。')])
  termGuide(report,'overview',t('How to read the numbers and priorities','如何理解上面的数字和核查优先级'),entries)
}
function reviewPrompt(item) {
  if(item.status==='无可用正文'||item.status==='原文覆盖不足'||(item.coverage&&item.coverage!=='extracted'))
    return [t('Policy owner','政策负责人'),t('Which complete policy applied here on the visit date?', '访问当天，这个页面适用哪一版完整政策？'),t('The official link, effective date and relevant clause.','官方链接、生效日期和对应条款。')]
  if(item.topic==='数据保留')
    return [t('Data owner','数据负责人'),t('When does the retention period start, and when are copies deleted?', '保存期限从哪一天算起？备份何时删除？'),t('A deletion schedule and a redacted record of a completed deletion.','删除计划和一份已完成删除的脱敏记录。')]
  if(item.citations?.some(c=>c.exception))
    return [t('Policy owner','政策负责人'),t('Which users and situations does this clause cover?','这项条款适用于哪些人群和使用情形？'),t('The full clause and results for cases inside and outside the exception.','完整条款，以及符合和不符合例外条件时的复测记录。')]
  if(item.cookies)
    return [t('Web team','网站团队'),t('Which cookies are needed for the site to work, and which depend on a choice?', '哪些 Cookie 是运行网站所必需的，哪些要等用户选择后才写入？'),t('Names, purposes and lifetimes before a choice, after rejection and after acceptance. Omit cookie values.','选择前、拒绝后、同意后的名称、用途和有效期。无需提供 Cookie 值。')]
  if(item.status==='服务未识别')
    return [t('Site owner','站点负责人'),t('Who operates this address and which feature uses it?', '这个地址由谁运营？网站的哪个功能会用到它？'),t('A vendor record linking the address to a feature and purpose.','能对应到该地址、功能和用途的供应商记录。')]
  if(item.status?.startsWith('潜在'))
    return [t('Policy and web teams','政策负责人和网站团队'),t('Does the policy rule out this activity under the same conditions?', '在相同条件下，政策是否明确说不会进行这项活动？'),t('The full clause and a repeat visit with the same consent choice.','完整条款和相同同意状态下的复测记录。')]
  if(item.topic==='访问分析'||item.topic==='广告与衡量')
    return [t('Web team','网站团队'),t('Did the page only load a tool, or did it also send a record of visitor activity?', '页面只是加载了工具，还是也发送了访客行为记录？'),t('A comparison of what the tool sends before a choice, after rejection and after acceptance, without personal data.','选择前、拒绝后、同意后三种状态下的发送内容对照，移除个人信息。')]
  return [t('Web team','网站团队'),t('What does this address provide, and which policy clause covers that use?', '这个地址提供什么功能？政策中的哪一条说明了这种用途？'),t('The supplier, actual purpose and corresponding policy wording.','供应商名称、实际用途和对应的政策原文。')]
}
// A grade describes what a statement supports, independently of task priority.
function evidenceLabel(level){
  return {fact:t('Observed fact','已确认事实'),investigate:t('Worth investigating','值得调查'),
    gap:t('Insufficient evidence','证据不足')}[level]
}
function evidenceMark(parent,level){
  add(parent,'span',evidenceLabel(level)+' · ','evidenceMark '+level)
}
function assessment(row,page){
  const gap=reason=>({level:'gap',reason})
  const citations=row.citations||[]
  const coverage=row.coverage||page.comparison?.coverage
  if(coverage!=='extracted'||page.policy?.truncated||page.policy?.empty_pages?.length)
    return gap(t('Obtain the complete notice for this page and region.','请补齐适用于该页面和地区的政策正文。'))
  if((page.policy?.selection==='manual'||page.supplement)&&!page.supplement?.verified)
    return gap(t('Confirm that the selected notice applies to this visit.','请先确认所选政策适用于本次访问。'))
  if(row.topic==='数据保留')return gap(t('Deletion requires server and backup records.','是否按期删除需核对服务器和备份记录。'))
  if(row.match_type==='domain'||row.status==='服务未识别')
    return gap(t('The address alone cannot identify the operator or purpose.','仅凭地址无法确认服务商或用途。'))
  if(!citations.length)return gap(t('The policy may describe this activity in different terms.','政策可能使用其他措辞描述这项活动。'))
  if(citations.some(c=>c.partial||c.exception||['mixed','scoped','possible','conditional'].includes(c.wording)))
    return gap(t('The excerpt alone does not show when the clause applies or which exceptions matter.','仅凭摘录无法确定条款在哪些情况下适用、有哪些例外。'))
  if(row.cookies?.length){
    if(citations.every(c=>c.denial===true)&&row.cookies.some(i=>page.cookies?.[i]))
      return {level:'investigate',reason:t('Check when these cookies were set and whether the denial covers them.','请核对 Cookie 的写入时间及否定条款是否涵盖这些记录。')}
    return gap(t('The cookie name alone does not establish its purpose.','仅凭 Cookie 名称无法确认实际用途。'))
  }
  const events=(row.event_requests||[]).map(i=>page.third_party_attempts?.[i])
    .filter(r=>r?.role==='events'&&r.host===row.observed&&r.count>0)
  if(!events.length){
    if(row.endpoint_role==='init')return gap(t('Requesting settings does not show whether the tool started or sent activity records.','请求读取设置不能证明工具已经启动或发送了行为记录。'))
    if(row.endpoint_role==='asset')return gap(t('A resource request cannot show whether the tool sent visitor activity.','请求加载资源无法证明工具发送了访客行为记录。'))
    return gap(t('Confirm which feature used the address and what it sent.','请核实哪个功能使用了该地址、发送了什么。'))
  }
  if(events.every(r=>r.blocked_by_guard))
    return gap(t('The audit blocked these attempts. Check the site’s own controls.','这些尝试已被审计工具拦截，请核对网站自身的控制。'))
  if(!row.provider||!citations.some(c=>c.scope==='named'))
    return gap(t('General wording cannot establish whether this service is covered.','仅凭同类表述无法确认条款涵盖该服务。'))
  if(citations.every(c=>c.denial===true))
    return {level:'investigate',reason:t('The policy says this service is not used. Check whether that statement covers the same feature and consent choice.','政策称不使用该服务。请核对这一说法是否适用于相同功能和同意选择。')}
  if(citations.some(c=>c.denial||c.wording!=='mention'))
    return gap(t('Read the related passages together before drawing a conclusion.','请结合相关段落核对含义后再判断。'))
  return {level:'fact',reason:t('The policy names this service. The browser tried to send an activity record. Receipt and purpose remain unverified.','政策提及该服务。浏览器尝试发送行为记录，是否送达及实际用途仍待核实。')}
}
function gradeTask(page,row,excerpt){
  if(row)return assessment(row,page)
  if(!excerpt||excerpt.truncated||excerpt.exception_line||page.comparison?.coverage!=='extracted')
    return {level:'gap',reason:t('Check the complete source and its scope.','请核对完整原文和适用范围。')}
  if(excerpt.flags?.length)return {level:'gap',reason:t('Ask the policy owner to clarify the wording.','请政策负责人澄清表述。')}
  return {level:'fact',reason:t('Only the wording was observed. Implementation is unverified.','仅确认原文表述，执行情况尚未核实。')}
}
// Separate a browser observation from its interpretation and the human decision.
function findingSummary(row){
  const [owner,question]=reviewPrompt(row)
  const count=row.cookies?.length
  const fact=row.endpoint_role==='init'?t(`The page requested configuration from ${row.observed}.`,`页面尝试从 ${row.observed} 获取配置。`):
    row.event_requests?.length?t(`The page attempted an event request to ${row.observed}. Receipt is unverified.`,`页面尝试向 ${row.observed} 发起事件请求，是否送达尚未核实。`):
    row.requests?t(`The page tried to contact ${row.observed}.`,`页面尝试连接 ${row.observed}。`):
    row.cookies?t(`The browser held ${count} cookie${count===1?'':'s'} at capture time.`,`采集时，浏览器中有 ${count} 项 Cookie。`):
    t('The policy mentions how long data is kept.','政策提到了数据保存期限。')
  return [fact,owner+' · '+question]
}
function showSummary(parent,parts,grade){
  const list=add(parent,'dl',null,'findingSummary')
  const labels=[t('What we found','发现了什么'),t('Why it matters','为什么重要'),t('Next step','下一步')]
  const values=[parts[0],grade.reason,parts[1]]
  values.forEach((text,i)=>{
    add(list,'dt',labels[i])
    const line=add(list,'dd',null,i===2?'why':'')
    if(i<2)evidenceMark(line,i?grade.level:'fact')
    line.append(text)
  })
}
function showPrompt(parent,item){
  const [owner,question,proof]=reviewPrompt(item)
  const prompt=add(parent,'div',null,'reviewPrompt transient')
  add(prompt,'strong',t('Ask the ','请询问')+(en?owner.toLowerCase():owner))
  add(prompt,'p',question)
  add(prompt,'small',t('Evidence to request · ','建议索取 · ')+proof)
}
function taskPage(d,key){
  const match=/^page:(\d+):/.exec(key)
  return match?d.pages?.[Number(match[1])]?.report:d
}
function taskRow(d,key){
  const match=/^(?:page:\d+:)?row:(\d+)$/.exec(key)
  return match?taskPage(d,key)?.comparison.rows[Number(match[1])]:null
}

function comparisonSummary(d) {
  const rows=d.comparison.rows
  const alerts=rows.filter(row=>priority(row)==='alert').length
  const pending=rows.filter(row=>priority(row)==='review').length
  const unknown=rows.filter(row=>priority(row)==='unknown').length
  if (!d.policy.text) return t('No policy text was available for comparison. Check the policy link or supply a readable copy.','未取得政策正文，暂时无法比对。请核对政策链接或提供可读取的文档。')
  if (d.partial || d.comparison.coverage!=='extracted') return t('Evidence is limited. Check the source and visit coverage before interpreting missing matches.','本次证据有限。请先核对原文和访问范围，再解读未匹配的项目。')
  if (d.mode==='notice') return t('Only the policy was reviewed. A website visit is needed to compare its wording with browser activity.','本次仅复核了政策。若要核对网站实际行为，请再运行网站观测。')
  if (!rows.length) return t('There was too little evidence to compare. Try another authorised page or consent state.','现有证据不足以对照。可在授权范围内换一个页面或同意状态复测。')
  if (alerts) return t(`Potential differences: ${alerts}. Check whether the policy denial and the observation concern the same service and conditions.`,`有 ${alerts} 项潜在差异。请优先核对政策中的否定表述与观测行为是否涉及同一服务和条件。`)
  if (pending || unknown) return t(`Of ${rows.length} comparisons, ${pending} need review and ${unknown} cannot be verified. Check the provider, purpose and relevant wording for each.`,`共对照 ${rows.length} 项，其中 ${pending} 项待核实，${unknown} 项暂时无法验证。请逐项确认服务商、用途和适用条款。`)
  return t('Related wording was found for each item. Confirm that it covers the observed use.','各项均找到相关表述。请核实条款是否涵盖实际观测到的用途。')
}
function block(title, body, cls) {
  const section = add(report,'section',null,cls)
  add(section,'h2',title)
  if (body !== null) add(section,'pre',body || t('None observed','本次未观测到'))
  return section
}
function source(parent, url, text) {
  const link = add(parent,'a',text + ' ↗')
  link.href = url
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
}
let activeFilter = 'all'
let expanded = new Set()
let editing = false
function priority(row) {
  if (row.status.startsWith('潜在')) return 'alert'
  if (row.status === '有相关表述') return 'related'
  if (row.status === '无法验证') return 'unknown'
  return 'review'
}
function attemptKind(req){
  return {asset:req.type==='script'?t('Script requested','请求加载脚本'):t('Resource requested','资源请求'),
    init:t('Setup or configuration request','初始化或配置请求'),sdk_api:t('Purpose unverified','用途未核实'),
    events:t('Event request attempted','尝试请求事件接口')}[req.role] || ''
}
function attemptLabel(req){
  const type=req.type+' × '+req.count
  const purpose=attemptKind(req)
  return [type,purpose,req.blocked_by_guard&&t('Blocked by this audit','本次审计已阻止发送')].filter(Boolean).join(' · ')
}
function matchStrength(item) {
  return ({
    strong:t('Strong match · named service and event attempt','匹配依据较强 · 政策点名服务，且观察到事件请求尝试'),
    moderate:t('Moderate match · event attempt and general wording','匹配依据一般 · 有事件请求尝试，政策仅提及类别'),
    limited:t('Limited match · verify purpose and scope','匹配依据有限 · 请核对用途和适用范围'),
    insufficient:t('Insufficient evidence to compare','证据不足 · 暂时无法可靠对照')
  })[item.match_confidence] || ''
}
function evidenceBasis(item) {
  const tags=[]
  if(matchStrength(item))tags.push(matchStrength(item))
  if(item.provider)tags.push(item.provider)
  if(item.match_type==='domain')tags.push(t('Domain clue only','仅域名线索')+' · '+item.matched_host)
  const role={
    asset:t('Resource requested','资源请求'),
    init:t('Configuration requested','请求初始化配置'),
    events:t('Event API attempt','事件接口请求尝试'),
    sdk_api:t('Purpose unverified','请求用途未核实')
  }[item.endpoint_role]
  if(role)tags.push(role+(item.event_requests?.length?' '+item.event_requests.map(i=>'R'+(i+1)).join(', '):''))
  if(item.init_requests?.length)tags.push(t('Setup','初始化线索')+' '+item.init_requests.map(i=>'R'+(i+1)).join(', '))
  if(item.coverage && item.coverage!=='extracted'){
    tags.push(({short:t('Short source','正文较短'),missing:t('No text','正文缺失'),partial:t('Incomplete source','正文不完整')})[item.coverage])
  }
  if(item.citations.some(c=>c.scope==='named'))tags.push(t('Provider named','原文提及服务名'))
  else if(item.citations.some(c=>c.scope==='category'))tags.push(t('Category only','仅匹配通用类别'))
  return tags.join(' · ')
}
function verification(item) {
  if(item.coverage && item.coverage!=='extracted')
    return t('Policy owner · Obtain the full notice for this region and date. Repeat the comparison before changing controls.',
      '政策负责人 · 获取相同地区、日期的完整政策，重新对照后再决定是否调整配置。')
  if(item.topic==='数据保留')
    return t('Data owner · Match the start date to deletion logs and backup expiry. Close only after checking a completed cycle.',
      '数据负责人 · 对照起算点、删除日志和备份到期记录，核实完整清理周期后再关闭。')
  if(item.endpoint_role==='init')
    return t('Web team · Check which settings were requested and whether event calls followed the choice.','网站团队 · 核对请求的配置，检查用户选择后是否出现独立事件请求。')
  if(item.endpoint_role==='asset')
    return t('Web team · Identify the script loader. Check separately for event calls before choice, after rejection and after acceptance.',
      '网站团队 · 追溯脚本加载方，分别核对选择前、拒绝后、同意后有无独立事件请求。')
  if(item.endpoint_role==='sdk_api')
    return t('Web team · Separate configuration and feature flags from event delivery. Compare the same action in fresh sessions.',
      '网站团队 · 区分配置、功能开关与事件上报，在独立会话里重复同一操作。')
  if(item.event_requests?.length)
    return t('Web team · Check the matching event IDs against consent settings and redacted server logs. An attempt alone cannot show receipt.',
      '网站团队 · 对照事件请求编号、同意设置和脱敏接收日志核实。仅凭请求尝试无法确认服务端收到数据。')
  if(item.topic==='访问分析'||item.topic==='广告与衡量')
    return t('Web team · Verify tag purpose and consent triggers. Retest the same page in three clean sessions and record which calls recur.',
      '网站团队 · 核对标签用途与同意触发条件，用三个独立会话复测同一页面，记录重复出现的请求。')
  if(item.cookies)
    return t('QA · Compare names, domains and lifetimes before choice, after rejection and after acceptance. Keep values private.',
      '测试人员 · 对比选择前、拒绝后和同意后的名称、域名与有效期，无需记录值。')
  if(item.status==='服务未识别')
    return t('Site owner · Trace the initiator and document the vendor and purpose before assigning a category.',
      '站点负责人 · 追溯发起方，记录供应商和用途后再分类。')
  return ''
}

function guidance(item) {
  if(item.citations.some(c=>c.exception))return t('Read the qualification together with the denial. Verify which users, pages and consent choices it covers.',
    '结合上下文核对否定条款，确认适用的人群、页面和同意状态。')

  return [reviewAction(item),verification(item)].filter(Boolean).join(' ')
}
function reviewAction(item) {
  if(item.endpoint_role==='asset')return t('Loading a resource does not establish event delivery.','加载资源不能证明事件已上报。')
  if(item.status==='用途待核实')return t('Confirm what this endpoint was used for before comparing it with the denial.','核实接口实际用途后再与否定条款比较。')
  if(item.status==='原文覆盖不足')return t('The available excerpt is too limited to assess a discrepancy.','现有摘录覆盖不足，暂不判断是否存在差异。')

  const kinds = new Set(item.citations.map(c=>c.wording))
  if (item.status==='有相关表述') {
    if (kinds.has('denial') && kinds.size>1) return t('Compare the clauses side by side. Check whether they cover different products, regions or consent choices.','请对照不同表述，确认是否分别适用于不同产品、地区或同意选项。')
    if (kinds.has('conditional')) return t('Check which choice activates the service. Compare a fresh visit with a separate visit after consent.','请核对服务的启用条件，分别记录首次访问和同意后的行为。')
    if (kinds.has('possible')) return t('Check which features use the service. A possible use does not confirm activity on this page.','请核对哪些功能会启用该服务。政策中的可能用途无法证明本页实际启用了服务。')
    if (kinds.has('scoped') || kinds.has('mixed')) return t('Identify exactly what is excluded and check the purpose of this request.','请确认否定或例外条款具体指向什么，再核对本次请求的用途。')
  }
  switch (priority(item)) {
    case 'alert': return t('Check the denial against the request, consent state and applicable exceptions.','请将否定声明与请求、同意状态及例外条件逐一核对。')
    case 'review':
      if(item.status==='服务未识别'&&item.coverage==='extracted')return ''
      if (item.status==='服务未识别') return t('Identify the operator and purpose before classifying this request.','请先核实域名运营方和请求用途。')
      if (item.status==='无可用正文') return t('Provide the official policy URL and repeat the review.','请指定官方政策网址后重新观测。')
      return t('Check for alternative wording in the policy. A missed match does not prove omission.','请检查政策是否使用了其他说法。没有匹配不代表未披露。')
    case 'unknown': return t('Browser evidence cannot verify server deletion.','浏览器证据无法验证服务端删除。')
    default: return t('Verify that the wording applies to this service and purpose.','请确认原文描述的服务和用途是否与观测一致。')
  }
}
function revealLine(number) {
  const target = el('line-'+number)
  if (!target) return
  showTechnical(true)
  document.querySelectorAll('.raw .focus').forEach(x=>x.classList.remove('focus'))
  const search = document.querySelector('.raw input')
  if (search) { search.value=''; search.oninput() }
  target.classList.add('focus')
  target.focus({preventScroll:true})
  target.scrollIntoView({block:'center'})
}
function goTop() {
  window.scrollTo(0,0)
  el('title').focus({preventScroll:true})
  const brief=el('decision')
  const action=brief?.querySelector('.decisionFoot .nextPrimary')
  if(!action||!action.getClientRects().length)return
  // Start at a complete section, never halfway through the navigation.
  // Keep long coverage warnings readable even if the action needs scrolling.
  const overflow=action.getBoundingClientRect().bottom+12-window.innerHeight
  if(overflow<=0)return
  const stops=[brief.closest('main').getBoundingClientRect().top,el('title').getBoundingClientRect().top-10,el('reviewSteps').getBoundingClientRect().top-8]
  const top=stops.find(y=>y>=overflow)??stops.at(-1)
  window.scrollTo(0,Math.max(0,top))
}
let noticeToken=''
let showingExample=false
let choicePhase='', choiceToken='', choiceState='', choiceUrl='', choiceReports={}, choiceTimer
function consentExample(){
  const host='shop.example.com'
  function sample(time,analytics){
    const attempts=[{host:'cdn.example.org',type:'script',role:'asset',count:1},
      {host:'settings.example.org',type:'fetch',role:'init',count:1}]
    const cookies=[{name:'theme',domain:host}]
    if(analytics){
      attempts.push({host:'metrics.example.net',type:'image',role:'events',count:2})
      cookies.push({name:'_ga',domain:host,purpose_hint:'analytics'})
    }
    return {host,utc:'2026-12-18T09:'+time+':00Z',attempts,cookies,total:analytics?4:2}
  }
  const run=(choice,x,y)=>({demo:true,catalog:'1.8.0',manual_choice:choice,window_ms_after_dom:2000,
    confirmed:{host,window_ms:1000,total:1,attempts:[{host:'metrics.example.net',type:'fetch',role:'events',count:1,blocked_by_guard:true}]},
    before:sample(x,false),after:{...sample(y,choice==='accept'),cookiebot:{
      preferences:choice==='accept',statistics:choice==='accept',marketing:choice==='accept'}},
    choice_signal:'consistent',blocked_methods:{POST:1}})
  const reject=run('reject','00','01')
  reject.after.signal='consistent'
  reject.notice_review={started_utc:reject.before.utc,manual_source:false,coverage:'extracted',
    links:[{provider:'Example Analytics',evidence:['D1'],lines:[{line:8,scope:'named',wording:'conditional'}]},
      {provider:'Cookie',evidence:['DK1'],lines:[{line:9,scope:'category',wording:'mention'}]}]}
  reject.delayed={signal:'consistent',window_ms:8000,cookies:[{name:'_ga',domain:host,purpose_hint:'analytics'}],attempts:[{host:'metrics.example.net',type:'image',role:'events',count:1}]}
  reject.other={path:'/about',signal:'review',cookiebot:{preferences:false,statistics:true,marketing:false},attempts:[]}
  reject.revisit={signal:'consistent',attempts:[]}
  reject.technical_checks=[{phase:'confirmed',code:'guard',evidence:['R1']},
    {phase:'delayed',code:'receipt',evidence:['D1']},{phase:'other',code:'changed',evidence:['D','P']}]
  return {reject,accept:run('accept','02','03')}
}

function purposeLabel(kind){
  return ({security:t('Security / potentially essential','安全 / 可能必要'),preferences:t('Consent preferences','同意偏好'),
    analytics:t('Analytics','统计分析'),marketing:t('Marketing','营销')})[kind] || t('Unclassified','未分类')
}
function cmpDetails(rows){
  const reason={pending:t('choice unconfirmed','选择未确认'),incomplete:t('incomplete response','响应不完整'),timeout:t('response timed out','响应超时')}
  const units={Cookiebot:t('switches','开关'),OneTrust:t('groups','类别'),Didomi:t('purposes','用途'),Usercentrics:t('services','服务')}
  return rows.map(r=>r.provider+' · '+(reason[r.reason]||t(
    r.enabled+'/'+r.total+' '+units[r.provider]+' on',units[r.provider]+'已开启 '+r.enabled+'/'+r.total))).join(' · ')
}
function choiceSignal(run){
  const rows=run.after.cmp_signals
  if(rows?.length){
    const label={consistent:t('Matches your choice','与手动选择一致'),review:t('Recheck site settings','请核对网站设置'),unknown:t('Choice unconfirmed','选择未确认')}
    return label[run.choice_signal]+' · '+cmpDetails(rows)
  }
  const flags=run.after.cookiebot
  if(!flags)return t('No readable preference response. Choice persistence unknown.','未读取到网站偏好设置，无法确认选择是否保留。')
  const names={preferences:t('Preferences','偏好'),statistics:t('Statistics','统计'),marketing:t('Marketing','营销')}
  const state=run.choice_signal==='consistent'?t('matches manual label','与手动标签一致'):t('check manual label','请核对手动标签')
  return 'Cookiebot · '+state+' · '+Object.entries(flags).map(([k,v])=>names[k]+' '+(v?t('on','开'):t('off','关'))).join(' / ')
}

function rejectionReview(run){
  if(!run.catalog)return null
  const summarize=sample=>{
    const totals={events:0,blocked:0,init:0,scripts:0}
    for(const r of sample.attempts){
      if(r.role==='events'){
        totals.events+=r.count
        if(r.blocked_by_guard)totals.blocked+=r.count
      }else if(r.role==='init')totals.init+=r.count
      else if(r.type==='script')totals.scripts+=r.count
    }
    return totals
  }
  return {choice:run.choice_signal,confirmed:run.confirmed?summarize(run.confirmed):null,reload:summarize(run.after)}
}
function rejectionBrief(run,stages){
  const key=c=>JSON.stringify([c.name,c.domain])
  const known=new Set((run.before.cookies||[]).map(key))
  const findings=[]
  for(const s of stages){
    const attempts=s.attempts.filter(r=>r.role==='events')
    const open=attempts.filter(r=>!r.blocked_by_guard).map(r=>r.id)
    const blocked=attempts.filter(r=>r.blocked_by_guard).map(r=>r.id)
    const fresh=[],existing=[]
    for(const c of s.cookies){
      if(!['analytics','marketing'].includes(c.purpose_hint))continue
      if(!known.has(key(c)))fresh.push(c.id)
      else if(s.id==='L')existing.push(c.id)
      known.add(key(c))
    }
    const issue=s.signal==='review', gap=['unknown','unavailable'].includes(s.signal)
    if(!open.length&&!blocked.length&&!fresh.length&&!existing.length&&!issue&&!gap)continue
    const code=issue?'settings':open.length?(s.signal==='consistent'?'unexpected':'receipt'):
      fresh.length?'storage':gap?'gap':blocked.length?'guard':'existing'
    const investigate=issue||Boolean(open.length&&s.signal==='consistent')
    const missing=gap||Boolean(open.length||fresh.length||existing.length)
    const levels=[]
    if(issue||open.length||blocked.length||fresh.length||existing.length)levels.push('fact')
    if(investigate)levels.push('investigate')
    if(missing)levels.push('gap')
    findings.push({levels,stage:s.id,signal:s.signal||'not_sampled',code,open,blocked,fresh,existing})
  }
  const priority=['settings','unexpected','receipt','storage','gap','guard','existing']
  findings.sort((a,b)=>priority.indexOf(a.code)-priority.indexOf(b.code))
  return {findings,notice:run.notice_review||null}
}
function showBrief(box,follow){
  const {findings,notice}=follow.brief
  const top=findings[0]
  const actions={
    settings:t('Ask the site owner to reopen preferences and provide the saved settings and consent change log.','请网站负责人重新打开偏好设置，提供保存结果和选择变更记录。'),
    unexpected:t('Settings matched rejection, yet an event was attempted in the same window. Ask engineering for tag rules and redacted receipt logs.','同一阶段内，设置与拒绝一致，但仍有事件请求尝试。请技术团队提供标签触发规则和脱敏接收日志。'),
    receipt:t('Check when the rejection took effect. Ask engineering to match event times against redacted receipt logs.','请技术团队核对拒绝生效时间，并用脱敏接收日志核实事件是否送达。'),
    storage:t('Ask the site owner who set the newly observed Cookie, why and for how long. A name alone cannot establish its purpose.','请网站负责人核对首次观察到的 Cookie 由谁设置、用途和有效期。名称仅是线索。'),
    gap:t('Confirm that the site saved the choice and repeat the incomplete observations.','请确认网站已保存选择，再补测证据不足的阶段。'),
    guard:t('The audit blocked the event attempts. Ask engineering to check the site’s own controls.','审计工具拦截了事件请求。请技术团队核对网站自身的阻止规则。'),
    existing:t('This Cookie was already present. Verify its expiry and whether it was used again.','首次访问时已存在此 Cookie。请核对有效期及拒绝后是否继续使用。'),
    quiet:t('No priority signal in the observed windows. Check untested pages and longer delays before closing the review.','已观测时段未出现优先核查信号。结束核查前，请确认未测页面和更长延迟的影响。')
  }
  add(box,'h3',t('What to check first','优先核查'))
  const stage=follow.stages.find(s=>s.id===top?.stage)
  add(box,'p',(stage?stage.title+' · ':'')+actions[top?.code||'quiet'])
  const refs=new Set()
  for(const f of findings){
    const parts=[]
    if(f.signal==='consistent'&&f.open.length)parts.push(t('Settings match rejection, event attempted','设置与拒绝一致，仍有事件尝试'))
    if(f.signal==='review')parts.push(t('Settings differ from rejection','设置与拒绝不一致'))
    for(const [k,label] of [['open',t('Event attempted','事件请求尝试')],['blocked',t('Audit blocked','审计拦截')],
        ['fresh',t('First observed','首次观察到')],['existing',t('Present before choice','选择前已有')]]){
      if(!f[k].length)continue
      f[k].forEach(id=>refs.add(id))
      parts.push(label+' '+f[k].join(', '))
    }
    if(parts.length){
      const line=add(box,'p')
      evidenceMark(line,'fact')
      line.append(f.stage+' · '+parts.join(' / '))
    }
    if(f.levels.includes('investigate')){
      const line=add(box,'p')
      evidenceMark(line,'investigate')
      line.append(f.stage+' · '+(f.signal==='review'?t('Did the site keep the rejection?','网站是否保留了拒绝选择？'):
        t('What triggered this event despite the recorded settings?','在该偏好设置下，什么触发了事件请求？')))
    }
    if(f.levels.includes('gap')){
      const missing=[]
      if(['unknown','unavailable'].includes(f.signal))missing.push(t('saved choice','选择是否保存'))
      if(f.open.length)missing.push(t('event receipt','事件是否送达'))
      if(f.fresh.length||f.existing.length)missing.push(t('Cookie purpose','Cookie 实际用途'))
      const line=add(box,'p')
      evidenceMark(line,'gap')
      line.append(f.stage+' · '+missing.join(' / '))
    }
  }
  add(box,'strong',t('Policy cross-check','政策核对'))
  if(!notice){
    add(box,'p',evidenceLabel('gap')+' · '+t('No matching notice linked. Run a website audit for this exact URL in this tab, then repeat rejection within 30 minutes.','未关联到政策。请在本标签页对相同网址完成网站审计，取得正文后在 30 分钟内重新核查拒绝选择。'))
    return refs
  }
  add(box,'p',t('Main page only · compare the original clauses and exceptions. Same-stage observations do not establish cause.','仅关联主页面。请对照原文及例外条件，同一阶段出现的现象不能证明因果关系。'))
  if(notice.sha256)add(box,'small',notice.started_utc+' · SHA-256 '+notice.sha256.slice(0,12)+'…')
  if(notice.coverage!=='extracted')add(box,'p',evidenceLabel('gap')+' · '+t('Limited policy text. Request the full version.','正文覆盖有限，请索取完整版本。'))
  if(notice.manual_source!==false)add(box,'p',evidenceLabel('gap')+' · '+t('Confirm the policy source applies to this visit.','请核实政策来源是否适用于本次访问。'))
  if(!notice.links.length)add(box,'p',t('No eligible main-page evidence to link.','没有可供关联的主页面证据。'))
  for(const link of notice.links){
    const lines=link.lines.map(c=>{
      const scope=c.scope==='named'?t('named','点名服务'):t('topic only','仅同类主题')
      const limit=c.partial||['conditional','mixed','scoped','possible'].includes(c.wording)
      return t('line ','第 ')+c.line+t(' ',' 行 ')+scope+
        (limit?t(' · check context',' · 核对上下文'):c.wording==='denial'?t(' · check negative wording',' · 核对否定表述'):'')+
        (c.exception_line?t(' · exception line ',' · 例外见第 ')+c.exception_line+t('',' 行'):'')
    })
    const clear=notice.manual_source===false&&notice.coverage==='extracted'&&link.lines.length&&
      link.lines.every(c=>c.scope==='named'&&!c.partial&&!c.exception_line)
    const attempted=findings.some(f=>f.open.some(id=>link.evidence.includes(id)))
    const level=clear&&attempted&&link.lines.every(c=>c.wording==='denial')?'investigate':
      clear&&link.lines.every(c=>c.wording==='mention')?'fact':'gap'
    const citation=add(box,'p')
    evidenceMark(citation,level)
    citation.append(link.provider+' · '+link.evidence.join(', ')+' · '+(lines.join(' / ')||
      t('No wording matched. Check alternative names before drawing conclusions.','未匹配到相关表述，请核对别名，不能据此认定未披露。')))
  }
  return refs
}
function followEvidence(run){
  if(!run.technical_checks)return null
  const stages=[]
  for(const [key,id,title] of [
    ['confirmed','R',t('1 s after confirmation','确认后首秒')],
    ['after','L',t('Reload · first 2 s','重载前 2 秒')],
    ['delayed','D',t('Reload · 2–10 s','重载第 2–10 秒')],
    ['other','P',t('Other page','跨页')],
    ['revisit','V',t('Return visit','回访原页')]
  ]){
    const s=run[key]
    if(!s)continue
    const attempts=(s.attempts||[]).map((r,i)=>({...r,id:id+(i+1)}))
    const events=attempts.filter(r=>r.role==='events')
    stages.push({id,utc:s.utc,flags:s.cookiebot,cmp_signals:s.cmp_signals,title:title+(s.path?' '+s.path:''),signal:s.error?'unavailable':s.signal,
      attempts,events:events.reduce((n,r)=>n+r.count,0),
      blocked:events.filter(r=>r.blocked_by_guard).reduce((n,r)=>n+r.count,0),
      cookies:(s.cookies||[]).map((c,i)=>({...c,id:id+'K'+(i+1)}))})
  }
  const actions={
    scope:t('Platform or coverage changed. Compare the available settings on both pages.','平台或可核查范围有变化，请对照两个阶段的设置。'),
    changed:t('More items appear enabled. Check saved choices and page defaults.','观察到开启项增加，请核对保存的选择和页面默认设置。'),
    conflict:t('Check the selected switches against the site response.','网站信号与拒绝选择不一致，请核对偏好开关。'),
    unknown:t('No complete preference signal. Verify in the site settings.','未读到完整偏好信号，请在网站设置中核实。'),
    receipt:t('Match event attempts to tag triggers and redacted receipt logs. Delivery is unknown.','核对事件触发条件和脱敏接收日志，是否送达未知。'),
    guard:t('The audit blocked the attempt. Check the website’s own controls.','本工具阻止了请求，请核对网站自身的控制设置。'),
    cookie:t('Check the issuer and purpose of the newly observed cookie. Its name is only a clue.','核对新观察到的 Cookie 设置方和用途，名称仅供参考。'),
    incomplete:t('Observation incomplete. Confirm the final authorized page and repeat.','观测未完成。请确认获授权的最终页面并复测。')
  }
  return {stages,brief:rejectionBrief(run,stages),checks:run.technical_checks.map(c=>({...c,action:actions[c.code]}))}
}
function showFollow(box,follow){
  if(!follow)return
  const cited=showBrief(box,follow)
  const signals={consistent:t('Matches rejection','与拒绝一致'),review:t('Check settings','核对设置'),
    unknown:t('Unknown','未知'),unavailable:t('Incomplete','未完成')}
  const table=add(box,'table')
  add(table,'caption',t('Rejection follow-up · same temporary session','拒绝后持续观测 · 同一临时会话'))
  const head=add(add(table,'thead'),'tr')
  for(const h of [t('Stage','阶段'),t('Preference','偏好信号'),t('Event attempts','事件尝试'),t('Audit blocked','审计拦截')])add(head,'th',h).scope='col'
  const body=add(table,'tbody')
  for(const s of follow.stages){
    const line=add(body,'tr')
    add(line,'th',s.id+' · '+s.title).scope='row'
    const toggles={statistics:t('Statistics','统计'),marketing:t('Marketing','营销'),preferences:t('Preferences','偏好')}
    const active=Object.keys(toggles).filter(k=>s.flags?.[k]).map(k=>toggles[k])
    const status=active.length?active.join(' / ')+t(' on','已开启'):signals[s.signal]||'—'
    const cell=add(line,'td',s.cmp_signals?.length?signals[s.signal]:status)
    if(s.cmp_signals?.length){
      add(cell,'div',cmpDetails(s.cmp_signals))
      if(active.length)add(cell,'small',status)
    }
    for(const n of [s.events,s.blocked])add(line,'td',s.signal==='unavailable'?'—':String(n))
  }
  if(!follow.stages.some(s=>s.id==='P'))add(box,'small',t('No second page selected. Cross-page persistence was not tested.','未选第二页，本次未验证跨页偏好。'))
  add(box,'p',t('Site settings alone cannot confirm tracking stopped. A new tab shares this session’s cookies. Browser restart and later visits were not tested.','网站设置无法单独证明追踪已停止。回访使用共享本次 Cookie 的新标签页，未验证重启浏览器或隔日访问。'))
  add(box,'h3',t('Technical review checklist','技术复核清单'))
  if(!follow.checks.length)add(box,'p',t('No additional checks flagged in the observed windows.','本次窗口未触发额外核查项，仍需确认覆盖范围。'))
  for(const c of follow.checks)add(box,'p',c.evidence.join(' / ')+' · '+c.action)
  const refs=new Set([...cited,...follow.checks.flatMap(c=>c.evidence)])
  for(const s of follow.stages){
    for(const r of s.attempts)if(refs.has(r.id))add(box,'small',r.id+' · '+r.host+' · '+attemptLabel(r)).style.display='block'
    for(const c of s.cookies)if(refs.has(c.id))add(box,'small',c.id+' · '+c.name+' @ '+c.domain).style.display='block'
  }
}
function showRejection(box,review,follow){
  if(!review)return
  add(box,'h3',t('After manual rejection','手动拒绝后'))
  if(!follow&&review.choice!=='consistent')add(box,'p',review.choice==='review'?
    t('Check the choice first. The site reported different settings.','请先核对选择。网站返回的设置与手动选择不一致。'):
    t('First confirm the site saved the rejection.','请先确认网站已保存拒绝选择。'),'alert')
  if(follow){
    const events=follow.stages.reduce((n,s)=>n+s.events,0)
    const blocked=follow.stages.reduce((n,s)=>n+s.blocked,0)
    add(box,'p',t(`Recorded windows · event attempts ${events} · blocked by audit ${blocked}. Receipt remains unverified.`,
      `已观测时段中，事件请求尝试 ${events} 次，审计已阻止 ${blocked} 次。是否送达仍需核实。`))
    showFollow(box,follow)
    return
  }
  for(const [label,n] of [[t('1 s after confirmation','确认后 1 秒'),review.confirmed],[t('Reload','重新加载'),review.reload]]){
    if(!n)continue
    add(box,'p',label+' · '+t(`Event attempts ${n.events} · blocked by audit ${n.blocked} · setup requests ${n.init} · scripts ${n.scripts}`,
      `事件请求尝试 ${n.events} 次 · 其中审计已阻止 ${n.blocked} 次 · 配置请求 ${n.init} 次 · 脚本请求 ${n.scripts} 次`))
  }
  const phases=[review.confirmed,review.reload].filter(Boolean)
  const note=phases.some(n=>n.events>n.blocked)?
    t('Check consent triggers and redacted server logs. Delivery is unknown for attempts without a confirmed block.','请核对同意触发条件及脱敏接收日志。未确认拦截的请求是否送达仍未知。'):
    phases.some(n=>n.events)?
    t('The audit blocked all observed event attempts. Verify behavior without relying on this guard.','观测到的事件请求尝试均被审计工具阻止。请核对网站自身的拦截设置。'):
    t('No recognized event requests in these windows. Scripts and configuration alone cannot confirm tracking.','这些时段未识别到事件请求。仅凭脚本或配置请求无法确认追踪，也不能排除其他追踪方式。')
  add(box,'p',note)
}

// The baseline is a pair, always in reject / accept order.
function consentSummary(runs){
  const samples=[runs.reject.before,runs.accept.before,runs.reject.after,runs.accept.after]
  if(new Set([...samples,runs.reject.confirmed,runs.accept.confirmed].filter(Boolean).map(x=>x.host)).size!==1 ||
     runs.accept.window_ms_after_dom!==runs.reject.window_ms_after_dom ||
     runs.accept.catalog!==runs.reject.catalog || runs.accept.confirmed?.window_ms!==runs.reject.confirmed?.window_ms)return null
  const rows=[]
  function group(kind, entries){
    const map=new Map()
    samples.forEach((sample,i)=>{
      for(const [label,n,hint,role,blocked] of entries(sample)){
        if(!map.has(label))map.set(label,{counts:[0,0,0,0],hint,role,blocked})
        map.get(label).counts[i]+=n
      }
    })
    for(const [label,item] of map)rows.push({kind,label,...item})
  }
  group('request',s=>s.attempts.map(x=>[[x.host,x.type,attemptKind(x),x.blocked_by_guard&&t('Audit blocked','审计已阻止')].filter(Boolean).join(' · '),x.count,null,x.role,Boolean(x.blocked_by_guard)]))
  group('cookie',s=>s.cookies.map(x=>[x.name+' @ '+x.domain,1,x.purpose_hint||'unknown']))
  rows.sort((a,b)=>Number(b.counts[2]>0)-Number(a.counts[2]>0)||a.label.split(' · ')[0].localeCompare(b.label.split(' · ')[0]))
  rows.forEach((row,i)=>row.id='E'+(i+1))
  const checks=[]
  function check(code,text,refs=[]){checks.push({code,text,evidence:refs.map(x=>x.id)})}
  if(Object.values(runs).some(r=>Object.values(r.blocked_methods).some(n=>n>0)))
    check('blocked',t('Verify that the site saved each choice. Inspect blocked methods before interpreting differences.','先核实网站是否保存了选择。查看各轮拦截的方法，再解释差异。'))
  if(Object.values(runs).some(r=>r.choice_signal==='review'))
    check('preference_conflict',t('Site settings differ from your choice. Reopen preferences and check enabled items.','网站返回的设置与手动选择不同，请重新打开偏好设置核对开启项。'))
  const flagged=rows.filter(x=>x.counts[2] && ['analytics','marketing'].includes(x.hint))
  if(flagged.length)check('cookie_purpose',t('Names suggest analytics or marketing after rejection. Check the issuer and actual use before drawing conclusions.','拒绝后出现疑似统计或营销 Cookie。请核实设置方与实际用途，不能仅凭名称判断。'),flagged)
  const drift=rows.filter(x=>x.counts[0]!==x.counts[1])
  if(drift.length)check('baseline',t('First visits differ. Repeat under the same conditions before attributing changes to consent.','两次首次访问有差异。请在相同条件下复测，再判断变化是否与选择有关。'),drift)
  const immediate=(runs.reject.confirmed?.attempts||[]).map((x,i)=>({...x,id:'R'+(i+1)}))
  const early=immediate.filter(x=>x.role==='events')
  if(early.length)check('reject_confirmed_events',t('Event attempts in the first second after confirmation. Review the block status separately from the reload.','确认拒绝后首秒有事件请求尝试。请单独核对这些请求的拦截记录，与重载结果分开判断。'),early)
  const rejected=rows.filter(x=>x.counts[2] && x.kind==='request')
  const events=rejected.filter(x=>x.role==='events')
  const unblocked=events.filter(x=>!x.blocked),blocked=events.filter(x=>x.blocked)
  if(unblocked.length)check('reject_events',t('Event attempts on reload. Check consent triggers and receipt logs. Delivery is unknown.','拒绝轮重载时有事件请求尝试。请核对同意触发条件与接收日志，是否送达未知。'),unblocked)
  if(blocked.length)check('reject_blocked',t('The audit blocked these event attempts on reload. Check whether the website suppresses them itself.','拒绝轮重载时，审计已阻止这些事件请求。请核查网站自身是否会阻止触发。'),blocked)
  const setup=rejected.filter(x=>x.role==='init')
  if(setup.length)check('reject_setup',t('Settings requested on reload. Check for separate event calls.','重载时尝试读取配置，请另查事件请求。'),setup)
  if(rejected.length&&!runs.reject.catalog)check('reject_requests',t('Requests appeared after rejection. Check the endpoint purpose and whether any data was sent.','拒绝后仍有请求尝试。请核对接口用途和数据是否实际发出。'),rejected)
  const cookies=rows.filter(x=>x.counts[2] && x.kind==='cookie')
  if(cookies.length)check('reject_cookies',t('Check cookies present after rejection against the preference and essential storage inventory.','核对拒绝后的 Cookie 是否用于保存偏好或维持必要功能。'),cookies)
  const only=rows.filter(x=>x.counts[3] && x.counts.slice(0,3).every(n=>!n))
  if(only.length)check('accept_only',t('Among the four page loads, these appeared only on the acceptance reload. Check the banner purposes.','在四次页面加载中，这些项目仅在同意轮重载时出现。请核对弹窗列出的用途。'),only)
  if(rows.every(x=>x.counts[2]===x.counts[3]))check('same',t('Reload results match. Check whether the choice persisted and whether services start later.','两次重载结果相同。请检查选择是否保存，以及服务是否延迟启动。'))
  const differences=rows.filter(x=>x.counts[2]!==x.counts[3]).length
  return {demo:Boolean(runs.accept.demo || runs.reject.demo),differences,version:'5.0.1',type:'consent-comparison',host:samples[0].host,
    rejection:rejectionReview(runs.reject),followup:followEvidence(runs.reject),columns:['before_reject','before_accept','reject','accept'],runs,rows,checks,
    totals:{attempts:samples.map(x=>x.total),cookies:samples.map(x=>x.cookies.length)},
    limits:t('Manual choices are unverified. Click-to-confirm traffic is excluded. Attempts do not prove delivery or a legal breach.','选择由用户确认，未独立验证。不含点击到返回确认之间的流量。请求尝试不能证明送达或违法。')}
}

function saveConsent(data,name){
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  link.download=name+'.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}

function combinedReport(box,runs){
  const result=consentSummary(runs)
  if(!result){
    add(box,'p',t('Different hosts, windows or rules. Repeat both runs to compare.','最终主机、观测窗口或规则版本不同，请重新观测两轮。'),'alert')
    return
  }
  const paper=add(box,'article',null,'consentPaper')
  add(paper,'small','AI PRIVACY AUDITOR   /   '+result.version)
  add(paper,'h2',t('Cookie consent review','Cookie 同意对比报告'))
  if(result.demo)add(paper,'p',t('SIMULATED EXAMPLE · No website visited','模拟示例 · 未访问网站'),'alert')
  add(paper,'strong',result.host)
  showRejection(paper,result.rejection,result.followup)
  add(paper,'p',t(result.differences+' of '+result.rows.length+' evidence rows differ between reloads. Start with the checks below.',
    '全部观测共记录 '+result.rows.length+' 类证据，其中 '+result.differences+' 类数量不同。建议按下方顺序核查。'))
  add(paper,'p',t('First visits are shown in rejection / acceptance order. Each reload is measured through 2 seconds after DOM readiness.','首次访问按拒绝轮 / 同意轮排列。每次重载记录至 DOM 就绪后 2 秒。'))
  function matrix(title,items){
    const table=add(paper,'table')
    add(table,'caption',title)
    const head=add(add(table,'thead'),'tr')
    for(const h of [t('Evidence','证据'),t('First visits','首次访问'),t('Rejected','拒绝后'),t('Accepted','同意后')]){
      add(head,'th',h).scope='col'
    }
    const body=add(table,'tbody')
    for(const [name,[a,b,c,d]] of items){
      const row=add(body,'tr')
      add(row,'th',name).scope='row'
      for(const n of [a+' / '+b,c,d])add(row,'td',String(n))
    }
  }
  matrix(t('01   Observations','01   观测概览'),[[t('Cross-site attempts','跨站请求尝试'),result.totals.attempts],['Cookie',result.totals.cookies]])
  add(paper,'h3',t('02   Review checklist · local rules','02   核查建议 · 本地规则'))
  for(const item of result.checks){
    const line=add(paper,'p',item.text)
    if(item.evidence.length)add(line,'small','  '+item.evidence.join(', '))
  }
  if(result.rows.length)matrix(t('03   Evidence · counts','03   证据明细 · 次数'),result.rows.map(x=>[x.id+'  '+x.label+(x.kind==='cookie'?' · '+purposeLabel(x.hint):''),x.counts]))
  else add(paper,'p',t('No cross-site attempts or cookies observed in these windows.','观测窗口内未记录到跨站请求尝试或 Cookie。'))
  for(const key of ['reject','accept']){
    const r=runs[key]
    if(r.confirmed){
      add(paper,'h3',key==='reject'?t('Reject · first second after confirmation','拒绝轮 · 确认后 1 秒'):t('Accept · first second after confirmation','同意轮 · 确认后 1 秒'))
      for(const [i,x] of r.confirmed.attempts.entries())
        add(paper,'p',(key==='reject'?'R':'A')+(i+1)+' · '+x.host+' · '+attemptLabel(x))
      if(!r.confirmed.total)add(paper,'p',t('No cross-site attempts observed.','未观测到跨站请求尝试。'))
    }
    add(paper,'p',(key==='reject'?t('Reject','拒绝轮'):t('Accept','同意轮'))+' · '+choiceSignal(r))
    add(paper,'p',(key==='reject'?t('Reject','拒绝轮'):t('Accept','同意轮'))+' · '+r.before.utc+' → '+r.after.utc+
      t(' · Entire session blocked methods: ',' · 整轮拦截方法统计：')+(Object.entries(r.blocked_methods).map(([k,n])=>k+' × '+n).join(', ')||'0'))
  }
  add(paper,'p',t('Cookie categories are name-based hints. Site-reported preferences do not verify actual processing.','Cookie 用途依名称推测，页面报告的偏好不能证明实际处理行为。'))
  add(paper,'p',result.limits)
  const save=add(box,'button',t('Combined JSON','综合报告 JSON'))
  save.type='button'
  save.onclick=()=>saveConsent(result,'consent-comparison')
  if(!result.demo && box===el('choiceReport')){
    const store=add(box,'button',t('Save Cookie history','保存 Cookie 历史'))
    store.type='button'
    store.title=t('Stores both observations in the local database.','两轮观测将保存在本机数据库。')
    store.onclick=async()=>{
      store.disabled=true
      try{
        await projectAPI('/choices','POST',{url:choiceUrl.trim(),runs,stamps:choiceStamps})
        store.textContent=t('Saved in Website projects','已保存到网站项目')
        await projectsAction()
      }catch(e){store.disabled=false;store.textContent=projectError(e)}
    }
  }
  printConsent(box,paper)
}
function printConsent(box,paper){
  const print=add(box,'button',t('Print / Save PDF','打印 / 保存 PDF'))
  print.type='button'
  print.onclick=()=>{
    el('consentPrint')?.remove()
    const copy=paper.cloneNode(true)
    copy.id='consentPrint'
    document.body.append(copy)
    window.addEventListener('afterprint',()=>copy.remove(),{once:true})
    window.print()
  }
}

function drawChoice(){
  const active=Boolean(choiceToken)
  if(active||el('dailyWork').hidden)homeView()
  auditScope()
  el('helpStart').disabled=active||busy||batchActive
  el('beginChoice').disabled=active || busy
  el('followPath').disabled=active || busy
  el('cancelChoice').hidden=!active
  el('confirmChoice').hidden=choiceState!=='ready'
  for(const id of ['start','demo','revision','doc','url']) el(id).disabled=active || busy || (id==='url' && pdfMode) || (id==='demo' && browserReady===false)
  el('choiceStatus').textContent=({
    loading:t('Opening the browser. Wait here before interacting.','正在启动浏览器，请先不要操作新窗口。'),
    ready:t('Choose on the website now. Return here within 3 minutes to confirm what you clicked. Cancel if no banner appears.','现在请在新窗口操作网站弹窗，3 分钟内回到这里确认刚才的选择。没有弹窗请取消。'),
    measuring:({delayed:t('Watching for delayed events for 8 more seconds…','继续观测 8 秒，检查延迟事件…'),
      other:t('Checking the authorized second page…','正在核对获授权的第二页…'),
      revisit:t('Returning to the original page in a new tab…','正在新标签页回访原页面…')})[choicePhase]||t('Reloading and recording…','正在重新加载并记录…'),
    path:t('Enter another public path such as /about. Remove parameters and fragments from both addresses.','请填写另一个公开路径，例如 /about。请移除两个地址中的参数和锚点。'),
    failed:t('Check the public URL and desktop browser. The window may have closed or timed out.','请检查公开网址和桌面环境，窗口可能已关闭或超时。'),
    busy:t('Another review is running.','已有观测正在进行。'),
    cancelled:t('Cancelled','已取消')
  })[choiceState]||''
  const box=el('choiceReport')
  box.replaceChildren()
  el('sampleChoice').disabled=active || busy
  el('sampleChoice').textContent=showingExample?t('Close example','关闭示例'):t('Preview sample report','预览示例报告')
  if(showingExample){
    combinedReport(box,consentExample())
    return
  }
  const {reject,accept}=choiceReports
  if(reject && accept)combinedReport(box,choiceReports)
  else if(reject || accept)add(box,'p',reject?
    t('1/2 · Open a fresh window and accept to complete the comparison.','1/2 · 再打开独立窗口并选择同意，生成综合报告。'):
    t('1/2 · Open a fresh window and reject to complete the comparison.','1/2 · 再打开独立窗口并选择拒绝，生成综合报告。'))
  for(const [key,r] of Object.entries(choiceReports)){
    const a=r.before,b=r.after
    if(key==='reject'&&!accept){
      const section=r.technical_checks?add(box,'article',null,'consentPaper'):box
      if(r.technical_checks)add(section,'strong',a.host)
      showRejection(section,rejectionReview(r),followEvidence(r))
      if(r.technical_checks){
        add(section,'small',a.utc+' → '+(r.revisit?.utc||r.delayed?.utc||b.utc))
        add(section,'p',t('Manual choice. The audit may block consent storage. Click-to-confirm traffic is excluded.','手动选择，审计拦截可能影响偏好保存。不含点击到返回确认之间的流量。'))
        printConsent(box,section)
      }
    }
    add(box,'p',choiceSignal(r))
    add(box,'h3',a.host+' · '+(key==='accept'?t('Accepted','已同意'):t('Rejected','已拒绝')))
    add(box,'small',t('First visit → reload · 2 seconds after DOM ready. Click-to-confirm traffic excluded.','首次访问 → 重新加载 · 记录至 DOM 就绪后 2 秒。不含点击至返回确认之间的流量。'))
    const values=(title,x,y)=>add(box,'p',title+'   '+x+' → '+y+'  ('+(y>x?'+':'')+(y-x)+')')
    values(t('Cross-site attempts','跨站请求尝试'),a.total,b.total)
    values('Cookie',a.cookies.length,b.cookies.length)
    const details=add(box,'details')
    add(details,'summary',t('Compare domains and cookies','核对域名与 Cookie'))
    for(const [title,items] of [['Cookie',s=>s.cookies.map(c=>c.name+' @ '+c.domain+' · '+purposeLabel(c.purpose_hint))],
        [t('Attempts','请求尝试'),s=>s.attempts.map(c=>c.host+' · '+attemptLabel(c))]]){
      add(details,'strong',title)
      for(const [name,s] of [[t('Before','首次'),a],[t('After','选择后'),b]])
        add(details,'p',name+' · '+(items(s).join(' / ')||'—'))
    }
    if(r.confirmed)add(details,'p',t('1 s after confirmation','确认后 1 秒')+' · '+(r.confirmed.attempts.map(c=>c.host+' · '+attemptLabel(c)).join(' / ')||'—'))
    add(box,'p',t('Manual label only. Blocked requests may prevent saving. Attempts do not prove tracking. Blocked: ','仅记录用户选择。拦截可能导致选择未保存，请求尝试不能证明追踪。拦截统计：')+JSON.stringify(r.blocked_methods))
    const save=add(box,'button',t('Download comparison JSON','下载对比 JSON'))
    save.type='button'
    save.onclick=()=>saveConsent(r.technical_checks?{...r,followup:followEvidence(r)}:r,'consent-'+key)
  }
}
el('sampleChoice').onclick=()=>{
  showingExample=!showingExample
  drawChoice()
}
let choiceSeq=0
async function choiceCommand(action){
  clearTimeout(choiceTimer)
  const seq=++choiceSeq
  if(action==='start'){
    if(!el('url').reportValidity())return
    showingExample=false
    if(choiceUrl!==el('url').value)choiceReports={}
    choiceUrl=el('url').value
    choiceToken=crypto.randomUUID().replaceAll('-','')
    choicePhase=''
    choiceState='loading'
  }
  if(['accept','reject','cancel'].includes(action))choiceState='measuring'
  if(action!=='poll')drawChoice()
  try{
    const response=await fetch('/consent',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action,token:choiceToken,audit_token:action==='start'?noticeToken:'',url:action==='start'?choiceUrl:'',follow_path:action==='start'?el('followPath').value.trim():''})})
    const data=await response.json()
    if(seq!==choiceSeq)return
    const old=choiceState,previousPhase=choicePhase
    choicePhase=data.phase||''
    choiceState=response.ok?data.state:response.status===429?'busy':response.status===422?'path':'failed'
    if(data.report){
      choiceReports[data.report.manual_choice]=data.report
      choiceStamps[data.report.manual_choice]=data.stamp
    }
    if(['loading','ready','measuring'].includes(choiceState)){
      choiceTimer=setTimeout(()=>choiceCommand('poll'),800)
      if(old===choiceState&&previousPhase===choicePhase)return
    }else choiceToken=''
  }catch{
    if(seq!==choiceSeq)return
    choiceState='failed'
    choiceToken=''
  }
  drawChoice()
}
for(const [id,action] of Object.entries({beginChoice:'start',cancelChoice:'cancel',acceptChoice:'accept',rejectChoice:'reject'}))
  el(id).onclick=()=>choiceCommand(action)

el('edit').onclick = () => {
  if (busy || choiceToken) return
  if(editing)pausedReview=''
  const onDashboard=el('projects').open
  el('projects').open=false
  editing = !!current && (onDashboard || !editing)
  switchMode(current && !editing ? reportPdf : pdfMode)
  goTop()
  if (!current || editing){
    refreshWorkspace()
    if(el('dailyWork').hidden)el(pdfMode?'file':'url').focus({preventScroll:true})
  }
}
let pdfMode = false, reportPdf = false
function switchMode(value) {
  pdfMode = value
  error = 0
  el('site').hidden = el('webOptions').hidden = value
  el('upload').hidden = !value
  el('url').required = !value
  el('file').required = value
  el('revision').hidden = value
  el('url').disabled = el('policyUrl').disabled = value
  el('file').disabled = !value
  render()
}
el('url').addEventListener('input',()=>{
  if(!choiceToken && choiceUrl!==el('url').value){
    el('followPath').value=''
    choiceReports={}
    choiceState=''
    drawChoice()
  }
})
el('web').onclick = () => { if (pdfMode) switchMode(false) }
el('doc').onclick = () => { if (!pdfMode) switchMode(true) }
let selected='', runId=0, readings=[], pending=false
let reviewController=null
let siteReadings=new Map(), siteFilter='', siteOpen=new Set(), siteRunning=false
function resetAI(){
  siteReadings=new Map()
  siteFilter=''
  siteOpen.clear()
  siteRunning=false
  reviewController?.abort()
  runId++
  readings=[]
  pending=false
}
const {settings, detect, openAISettings} = mountAISetup()
const interpretUrl=()=>'/interpret?selected='+encodeURIComponent(selected)
function nextCheck(focus){
  return ({
    withdrawal:t('Withdraw consent in a test account. Revisit the site and verify that optional processing stops.','使用测试账号撤回同意，重新访问并核实可选处理是否停止。'),
    retention:t('Compare the period and start date with deletion jobs and backup expiry. Correct any mismatch and retest.','将期限和起算点与删除任务、备份过期时间逐项对照。发现差异后修正并复测。'),
    recipients:t('Match each recipient to the fields actually shared. Update the recipient list or remove unnecessary fields.','逐一核对接收方和实际共享字段。补齐接收方清单或移除不必要的字段。'),
    consent:t('Repeat both choices in clean sessions. If optional tags start early, check their consent triggers.','用独立会话分别拒绝和同意。若可选标签提前加载，检查触发条件。'),
    tracking:t('Identify who loads each tag and why. Check cookie lifetimes and disable unused tags.','核实各标签的加载方和用途，检查 Cookie 有效期，停用闲置标签。'),
    deletion:t('Test a deletion request with a test account. Check downstream deletion and record the response time.','用测试账号验证删除流程，核对下游删除结果并记录响应时间。'),
    transfer:t('Check actual processing regions and subprocessors against the transfer notice.','对照跨境声明核实实际处理地区和下游服务商。'),
    collection:t('Compare the listed fields with the form. Remove unnecessary required fields.','对照表单核实收集字段，取消不必要的必填项。')
  })[focus]
}
async function localInsight(c,model,signal){
  const response=await fetch('/insight?selected='+encodeURIComponent(model),{
    method:'POST',signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({topic:c.topic,quote:c.quote})})
  if(!response.ok)throw Error('unavailable')
  const result=await response.json()
  if(result.model!==model||result.evidence!==c.quote)throw Error('unsupported')
  return result
}
function reviewReason(ai){
  const message=({
    unclear:t('The model could not classify this wording. Read the surrounding clauses.','模型无法确定表述，请查看上下文。'),
    mixed:t('Different clauses may have different scopes. Check each action separately.','不同分句的适用范围可能不同，请分开核实各项行为。'),
    uncertain:t('This describes a possibility or frequency. Verify when the practice applies.','原文描述可能性或频率，请核实实际发生条件。'),
    fragment:t('A heading or question alone cannot establish a practice. Find the answer or full clause.','标题或问题不足以说明实际做法，请查找正文或回答。'),
    conflict:t('The model and wording checks disagree. Check negation and conditions.','模型与措辞核对结果不一致，请检查否定范围和前提条件。'),
    topic:t('The topic could not be matched to the source.','未能在原文中核对主题。'),
    unsupported:t('The quote or review focus could not be verified. Check the full source.','引文或核查重点未通过核对，请查看完整原文。'),
    failed:t('Local review failed. Check the model and retry.','复核失败，请检查模型后重试。')
  })[ai.decision]||t('Check the source manually.','请人工核实原文。')
  return message+cueText(ai)
}
function cueText(ai){
  return ai.cue && ai.evidence?.includes(ai.cue) ? t(' Wording cue “',' 措辞线索「')+ai.cue+t('”','」'):''
}

const focusByTopic={'数据保留':'retention','共享':'recipients','第三方':'recipients','访问分析':'tracking',
    'Cookie':'tracking','广告与衡量':'tracking','删除请求':'deletion','跨境传输':'transfer','收集':'collection','撤回同意':'withdrawal'}

// Build the printable checklist solely from rule matches, even when AI is on.
function checklist(panel,items,locationOf){
  const rows=new Map()
  for(const c of items){
    const key=focusByTopic[c.topic]
    if(!key||c.truncated)continue
    if(!rows.has(key))rows.set(key,new Set())
    rows.get(key).add(c.line)
  }
  if(!rows.size)return
  const box=add(panel,'div',null,'checklist')
  const heading=t('Verification checklist','核查清单')
  add(box,'strong',heading)
  add(box,'p',t('Based on matched topics. These are checks to perform, not findings.','按原文主题整理，供逐项核实，不代表已发现问题。'))
  const lines=[heading]
  for(const [focus,refs] of rows){
    const row=add(box,'div')
    const task=nextCheck(focus)
    add(row,'span',task)
    for(const line of refs)add(row,'button',locationOf(line)+' ↗','trace').onclick=()=>revealLine(line)
    lines.push('[ ] '+task+'  '+[...refs].map(locationOf).join(', '))
  }
  const save=add(box,'button',t('Save checklist (.txt)','保存核查清单 (.txt)'))
  save.onclick=()=>{
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob(['\uFEFF'+lines.join('\r\n')],{type:'text/plain;charset=utf-8'}))
    link.download='privacy-checklist.txt'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),30000)
  }
}

function analysisCard(panel,d,c,ai,locationOf){
  if(!ai?.stance || !ai.focus)return
  const card=add(panel,'div',null,'aiCard transient')
  const refs=d.comparison.rows.filter(row=>row.topic===c.topic&&(row.requests||row.cookies))
  const ids=refs.flatMap(row=>row.requests?row.requests.map(n=>'R'+(n+1)):[row.cookies.length+' Cookie'])
  const conflict=refs.some(row=>priority(row)==='alert'&&row.citations.some(ref=>ref.line===c.line&&ref.quote===c.quote)) && ai.stance==='否定'
  add(card,'strong',label(c.topic)+' · '+label(ai.stance))
  add(card,'button',locationOf(c.line)+' ↗','trace').onclick=()=>revealLine(c.line)
  add(card,'p',c.quote)
  if(cueText(ai))add(card,'small',cueText(ai).trim())
  if(ids.length){
    const action=add(card,'button',ids.join(', ')+' ↗','trace')
    action.onclick=()=>{
      const first=refs[0]
      const button=el('evidence').querySelector('[data-key="all"]')
      button?.click()
      const target=el('evidence').querySelector('[data-row="'+d.comparison.rows.indexOf(first)+'"]')
      const toggle=target?.querySelector('.toggle')
      if(toggle?.getAttribute('aria-expanded')==='false')toggle.click()
      target?.scrollIntoView({block:'center'})
      toggle?.focus({preventScroll:true})
    }
    add(card,'p',conflict?t('Potential difference. Verify whether this denial covers the observed service and purpose.','可能有差异。先确认否定条款是否适用于观测到的服务及用途。'):
      ai.stance==='有条件'?t('Check which choice was active when the request started.','核实发出请求时的同意状态。'):
      t('The topic matches. Confirm the service and purpose independently.','主题相同，仍需单独确认服务和用途。'),conflict?'alert':'')
  }
  add(card,'p',t('Suggested check · ','建议核查 · ')+nextCheck(ai.focus))
}
function historyInsight(out,d){
  if(!d.excerpts?.length)return
  const panel=add(out,'div',null,'transient aiCard')
  add(panel,'strong',t('Policy change review','政策变化解读'))
  add(panel,'p',t('Up to three topic pairs. Only the quoted lines and topics below go to the local model.','最多三组主题，仅向本机模型发送下方变更行和主题。'))
  const targets=[]
  for(const pair of d.excerpts){
    const group=add(panel,'div',null,'aiPair')
    add(group,'strong',label(pair[0].topic))
    pair.forEach((c,i)=>add(group,'p',(i?t('Later','较晚'):t('Earlier','较早'))+' · L'+c.line+'  '+c.quote))
    targets.push(add(group,'div',null,'aiResult'))
  }
  const btn=add(panel,'button',enabled?t('Interpret changes locally','本机 AI 解读变化'):t('Choose a local model','选择本机模型'))
  btn.onclick=async()=>{
    if(!enabled){openAISettings();return}
    const model=selected
    btn.disabled=true
    btn.textContent=t('Reviewing…','复核中…')
    try{
      for(const [i,pair] of d.excerpts.entries()){
        const readings=[]
        for(const c of pair){
          if(!panel.isConnected||model!==selected)return
          readings.push(await localInsight(c,model))
        }
        const [a,b]=readings
        const result=targets[i]
        result.replaceChildren()
        if(!a.stance||!b.stance){
          for(const [i,item] of readings.entries())if(!item.stance)
            add(result,'p',(i?t('Later','较晚'):t('Earlier','较早'))+' · '+reviewReason(item))
          continue
        }
        if(pair[0].topic==='数据保留'){
          const terms=pair.map(c=>c.quote.match(/\d+\s*(?:days?\b|months?\b|years?\b|hours?\b|天|个月|年|小时)/gi)||[])
          if(terms.every(xs=>xs.length===1)&&terms[0][0]!==terms[1][0])
            add(result,'p',t('Period mentioned · ','原文期限 · ')+terms[0][0]+' → '+terms[1][0])
        }
        add(result,'strong',model+' · '+label(a.stance)+' → '+label(b.stance))
        add(result,'p',a.stance===b.stance?t('Wording has the same stance. Check changed scope, values and exceptions.','表述立场相同，仍须核对范围、数值和例外。'):t('The wording may have shifted. Verify both clauses in context before updating controls.','表述立场可能变化。调整配置前，请核对两条原文的上下文。'))
        for(const focus of new Set([a.focus,b.focus])) add(result,'p',nextCheck(focus))
      }
    }catch{
      add(panel,'p',t('Local review interrupted. The original comparison remains available.','本机分析中断，原始变化对比仍可查看。'),'alert')
    }finally{
      btn.disabled=false
      btn.textContent=t('Review again','重新复核')
    }
  }
}

function targetedCheck(answer,c,page){
  const duration=c.quote.match(/\b\d+\s*(?:days?|months?|years?|hours?)\b|\d+\s*(?:天|个月|年|小时)/gi)
  if(answer.focus==='retention'&&answer.stance==='肯定'&&duration?.length===1)
    return t('Check the stated period ('+duration[0]+') against the deletion job and backup expiry. Verify when the clock starts.',
      '对照原文期限（'+duration[0]+'）核查删除任务和备份过期时间，并确认起算条件。')
  if(['tracking','consent'].includes(answer.focus)){
    const rows=page.comparison.rows.filter(r=>r.topic===c.topic&&r.citations.some(x=>x.line===c.line&&x.start===c.start))
    const names=[...new Set(rows.flatMap(r=>[...(r.requests||[]).map(i=>page.third_party_attempts[i].host),
      ...(r.cookies||[]).map(i=>page.cookies[i].name)]))].slice(0,3)
    if(names.length){
      const scope=names.join(', ')
      return t('Same-topic observations to verify: ','待核实的同主题观测：')+scope+' · '+
        (answer.stance==='有条件'?t('Compare before, after rejection and after consent. Verify that this clause applies to each item.',
        '分别复测选择前、拒绝后及同意后，逐项确认条款适用范围。'):nextCheck(answer.focus))
    }
  }
  return nextCheck(answer.focus)
}

function siteBrief(d,anchor){
  if(!d.pages)return
  const pages=[{path:t('Main page','主页面'),report:d},...d.pages]
  const jobs=new Map(), sections=[]
  for(const {path,report:page} of pages){
    const items=[]
    for(const c of page?.overview||[]){
      const skip=c.truncated||c.exception_line||page.policy.truncated||
        page.comparison.rows.some(r=>r.citations.some(x=>x.exception&&x.line===c.line&&x.start===c.start))
      const key=JSON.stringify([c.topic,c.quote])
      if(!skip)jobs.set(key,c)
      items.push({key,c,skip})
    }
    sections.push({path,page,items})
  }
  const panel=block(t('Local AI · selected pages','本机 AI · 所选页面'),null,'brief transient')
  explain(panel,t(`Distinct excerpts ready for local review: ${jobs.size}. Check the model's interpretation against the source.`,`有 ${jobs.size} 组去重后的主题和摘录可供本机复核。请对照原文核实模型解读。`))
  anchor(panel,'siteBrief',t('Page analysis','逐页分析'))
  add(panel,'p',t('One excerpt per topic and page. Identical topic and quote pairs run once. Only text excerpts and topics go to the local model. Results stay in this tab.',
    '每页每个主题选一条摘录，相同主题和原文仅分析一次。仅向本机模型提供主题和摘录，结果留在当前标签页。'))
  if(!enabled){
    add(panel,'button',t('Choose a local model','选择本机模型'),'trace').onclick=()=>openAISettings()
  }else if(jobs.size){
    const action=add(panel,'button',pending?t('Reviewing…','正在复核…'):t('Review all pages locally','本机复核全部页面'))
    action.id='reviewSite'
    action.disabled=pending
    add(panel,'small',' '+siteReadings.size+' / '+jobs.size+' · '+selected)
    const remaining=[...jobs].filter(([key])=>!siteReadings.has(key)||siteReadings.get(key).decision==='failed')
    const resume=remaining.length&&siteReadings.size
    if(resume&&!pending)action.textContent=t('Resume remaining checks','继续未完成的核查')
    action.onclick=async()=>{
      const saved=resume?siteReadings:new Map()
      resetAI()
      siteReadings=saved
      siteRunning=true
      const id=runId, model=selected
      reviewController=new AbortController()
      pending=true
      render()
      for(const [key,c] of resume?remaining:jobs){
        try{
          const result=await localInsight(c,model,reviewController.signal)
          if(id!==runId)return
          siteReadings.set(key,result)
        }catch{
          if(id!==runId)return
          siteReadings.set(key,{decision:'failed'})
          break
        }
        render()
      }
      pending=false
      render()
    }
    if(pending&&siteRunning)add(panel,'button',t('Stop','停止')).onclick=()=>{
      reviewController?.abort()
      runId++
      pending=false
      render()
    }
    if(!pending&&siteReadings.size&&siteReadings.size<jobs.size)add(panel,'p',t('Partial review. Remaining excerpts require manual checks.','仅完成部分复核，剩余摘录请人工检查。'))
  }
  const filter=add(panel,'select')
  filter.id='siteFilter'
  filter.setAttribute('aria-label',t('Review outcome','复核结果'))
  const status=x=>{
    if(x.skip)return 'manual'
    const r=siteReadings.get(x.key)
    return r?.stance?'checked':!r||r.decision==='failed'?'waiting':'manual'
  }
  const all=sections.flatMap(s=>s.items)
  for(const [v,name] of Object.entries({'':t('All excerpts','全部摘录'),manual:t('Manual review','人工核对'),waiting:t('Pending or interrupted','待处理或中断'),checked:t('Evidence checked','证据已核对')})){
    filter.add(new Option(name+' · '+all.filter(x=>!v||status(x)===v).length,v))
  }
  filter.value=siteFilter
  filter.onchange=()=>{siteFilter=filter.value;render();el('siteFilter')?.focus()}
  const skipped=[...siteReadings.values()].filter(r=>r.skipped).length
  if(skipped)add(panel,'small',t(' Local rules deferred '+skipped+' unique checks without inference.',' 本机规则将 '+skipped+' 项直接交由人工复核，未调用模型。'))
  for(const [index,{path,page,items}] of sections.entries()){
    const visible=items.filter(x=>!siteFilter||status(x)===siteFilter)
    if(siteFilter&&!visible.length)continue
    const box=add(panel,'details')
    box.open=siteOpen.has(index)||!!siteFilter
    box.ontoggle=()=>{
      if(!box.isConnected||siteFilter)return
      if(box.open)siteOpen.add(index)
      else siteOpen.delete(index)
    }
    const passed=items.filter(x=>!x.skip&&siteReadings.get(x.key)?.stance).length
    add(box,'summary',path+' · '+passed+'/'+items.length+t(' evidence checks passed',' 条通过证据核对'))
    if(!items.length)add(box,'p',t('No usable excerpts. Check the source manually.','无可用摘录，请人工检查来源。'))
    if(page?.policy.source)add(box,'p',page.policy.source)
    for(const {key,c,skip} of visible){
      const item=add(box,'article'), answer=!skip&&siteReadings.get(key)
      add(item,'strong',label(c.topic)+' · '+t('Line ','行 ')+c.line)
      add(item,'p',c.quote)
      if(skip){
        add(item,'small',t('Partial text or adjacent qualification. Review manually.','正文不完整或存在相邻限定语，请人工核对。'))
        if(c.exception_line)add(item,'p',page.policy.text.split(/\r?\n/)[c.exception_line-1]?.slice(0,500))
      }else if(answer?.stance){
        add(item,'strong',label(answer.stance),'siteStance')
        if(answer.cue)add(item,'small',cueText(answer))
        add(item,'p',targetedCheck(answer,c,page))
      }else if(answer)add(item,'p',reviewReason(answer))
    }
  }
}

function brief(d,locationOf,anchor){
  if(!d.overview?.length) return
  const panel=block(d.pages?t('Main page highlights','主页面政策摘要'):t('Policy highlights','政策摘要'),null,'brief')
  anchor(panel,'brief',t('Highlights','政策摘要'))
  const items=d.overview
  const hasException=c=>c.exception_line||d.comparison.rows.some(r=>r.topic===c.topic&&r.citations.some(ref=>
    ref.line===c.line&&ref.exception&&ref.start===c.start))
  const total=d.policy.truncated?0:items.filter(c=>!c.truncated&&!hasException(c)).length
  explain(panel,t(`The policy matched ${items.length} topics. Each example shows one passage. Read nearby clauses for exceptions.`,`政策中匹配到 ${items.length} 个主题，每个主题选取一段原文。请结合上下文核实例外条件。`))
  if(enabled && total){
    const action=add(panel,'button',pending?t('Reviewing…','复核中…'):t('Review '+total+' topics locally','用本机 AI 复核 '+total+' 个主题'))
    action.id='reviewAll'
    action.disabled=pending
    if(pending&&!siteRunning){
      add(panel,'button',t('Stop','停止'),'transient').onclick=()=>{
        reviewController?.abort()
        runId++
        pending=false
        render()
      }
      add(panel,'small',' '+readings.filter(Boolean).length+' / '+total,'transient')
    }
    action.onclick=async()=>{
      resetAI()
      const id=runId
      reviewController=new AbortController()
      pending=true
      render()
      for(const [i,c] of items.entries()){
        if(c.truncated||hasException(c)) continue
        try{
          const answer=await localInsight(c,selected,reviewController.signal)
          if(id!==runId)return
          readings[i]=answer
        }catch{if(id!==runId)return; readings[i]={decision:'failed'};break}
        render()
      }
      pending=false
      render()
    }
  }else if(!enabled){
    add(panel,'button',t('Choose a local model','选择本机模型'),'trace').onclick=()=>{
      openAISettings()
    }
  }
  const prompts={
    recipient:t('Who are the partners? Check the recipient list and data categories.','“合作伙伴”指谁？核对接收方清单与共享数据类别。'),
    duration:t('What ends the retention period? Check deletion triggers and backup schedules.','何时停止保存？核对删除条件和备份清理周期。'),
    purpose:t('Which feature requires this data? Check the stated purpose against the data fields.','哪些功能需要这些数据？逐项核对用途与数据字段。')
  }
  const groups=new Map()
  for(const [i,c] of items.entries()){
    const key=c.line+'-'+c.start
    if(!groups.has(key)) groups.set(key,[])
    groups.get(key).push(i)
  }
  if(readings.length){
    const summary=add(panel,'div',null,'transient digest')
    add(summary,'strong',t('AI summary · ','AI 摘要 · ')+selected)
    const reviewed=readings.filter(x=>x?.stance).length
    add(summary,'p',t('Evidence checks passed: ','证据核对通过：')+reviewed+' / '+total)
    add(summary,'small',t('The model selects a focus. Suggested checks are local templates.','模型判断核查重点，具体建议来自本地模板。'))
    if(!pending && readings.filter(Boolean).length<total)add(summary,'p',t('Partial review. Remaining topics use the original rules.','复核未完成，其余主题沿用规则结果。'))
    for(const stance of ['肯定','否定','有条件',null]){
      const topics=items.flatMap((c,i)=>readings[i] && readings[i].stance===stance?[label(c.topic)+' ('+c.line+')']:[])
      if(topics.length) add(summary,'p',({
        '肯定':t('Affirmative wording','原文肯定提及'),
        '否定':t('Negative wording','原文否定提及'),
        '有条件':t('Check conditions','需核实适用条件'),
        'null':t('Needs manual interpretation','需人工解读')
      })[stance]+' · '+topics.join(t(', ','、')))
    }
    add(summary,'small',t('Numbers refer to source lines. Statements describe the policy, not verified behaviour.','括号内为原文行号。仅解释政策措辞，实际行为仍需核实。'))
  }
  checklist(panel,items,locationOf)
  for(const [i,c] of items.entries())analysisCard(panel,d,c,readings[i],locationOf)
  for(const indices of groups.values()){
    const c=items[indices[0]]
    const box=add(panel,'article')
    add(box,'strong',indices.map(i=>label(items[i].topic)).join(' · '))
    add(box,'button',locationOf(c.line)+' ↗','trace').onclick=()=>revealLine(c.line)
    add(box,'p',c.quote)
    if(indices.some(i=>hasException(items[i])))add(box,'small',t('Adjacent exception. Read both clauses manually.','相邻条款含例外，请人工对照两句。'))
    if(c.truncated) add(box,'small',t('Partial sentence · Read the full line','句子已截取 · 请查看完整原文'))
    for(const flag of new Set(indices.flatMap(i=>items[i].flags))) add(box,'p',t('Check wording · ','措辞待核实 · ')+prompts[flag],'check')
    for(const i of indices){
      const matches=d.comparison.rows.filter(x=>x.topic===items[i].topic && (x.requests||x.cookies))
      const ai=readings[i]
      if(ai?.stance && ai.focus)continue
      if(ai)add(box,'p',label(items[i].topic)+' · '+reviewReason(ai),'transient')
      if(matches.length){
        const ids=matches.map(row=>row.requests?row.requests.map(n=>'R'+(n+1)).join(', '):row.cookies.length+' Cookie').join(', ')
        add(box,'p',ids+' · '+(ai?.stance==='否定'?t('Check whether the denial covers the observed service.','请核实否定表述是否涵盖观测到的服务。'):
          ai?.stance==='有条件'?t('Compare the stated condition to consent at the time of observation.','对照观测时的同意状态，核实条件是否满足。'):
          t('Same topic only. Verify provider and purpose.','仅主题相同，请核对提供方与用途。')),ai?.stance?'transient why':'why')
      }
    }
  }
}

let historyQuery='', historyFilter='all'
let snapshots=[], checked=[], difference=null, storedId='', rawReport='', signature='', loadingHistory=false
const historyHeaders={'X-History':'1'}
async function archiveRequest(path='',options={}){
  const response=await fetch('/history'+path,{...options,headers:{...historyHeaders,...options.headers},cache:'no-store'})
  if(!response.ok) throw Error(String(response.status))
  return response
}
let projectData={sites:[],choices:[]},projectLoading=false,openedPair=null
const choiceStamps={}
async function projectAPI(path='',method='GET',data){
  const r=await fetch('/projects'+path,{method,headers:{...historyHeaders,'Content-Type':'application/json'},
    cache:'no-store',body:data?JSON.stringify(data):undefined})
  if(!r.ok){
    const code=(await r.json().catch(()=>({}))).detail
    throw Error(accessMessage(code)?code:String(r.status))
  }
  return r.json()
}
function projectError(e){
  if(accessMessage(e.message))return accessMessage(e.message)
  return ({
    '409':t('Duplicate URL or expired review.','网址重复或报告已过期。'),
    '422':t('Use a public HTTP(S) URL without credentials, query or fragment.','请使用不含登录信息、查询参数和片段的公开 HTTP(S) 网址。'),
    '429':t('Another review is running. Try later.','已有观测正在进行，请稍后重试。'),
    '502':t('Visit failed. Earlier reports are unchanged.','访问失败，已保留之前的报告。')
  })[e.message]||t('Local storage unavailable. Refresh and retry.','本地记录不可用，请刷新后重试。')
}
const pickedSites=new Set()
let batchRows=[], batchActive=false, stopBatch=false
function batchView(){
  const box=el('batchBar')
  box.hidden=!projectData.sites.some(inClient)
  if(box.hidden)return
  const valid=new Set(projectData.sites.filter(s=>inClient(s)&&allowed(s)).map(s=>s.id))
  for(const id of pickedSites)if(!valid.has(id))pickedSites.delete(id)
  batchRows=batchRows.filter(r=>valid.has(r.id))
  box.replaceChildren()
  const toolbar=add(box,'div',null,'batchTools')
  const selected=projectData.sites.filter(s=>pickedSites.has(s.id))
  const visible=[...el('projectList').children].filter(c=>!c.hidden&&!c.querySelector(".pickSite").disabled)
  const all=add(toolbar,'button',t('Select visible','选择可见项目'))
  all.disabled=projectLoading||!visible.length
  all.onclick=()=>{
    for(const card of visible)pickedSites.add(card.dataset.project)
    projectView()
  }
  const clear=add(toolbar,'button',t('Clear','清空选择'))
  clear.disabled=projectLoading||!selected.length
  clear.onclick=()=>{pickedSites.clear();projectView()}
  const run=add(toolbar,'button',t('Check & save','检查并保存')+' · '+selected.length)
  run.id='runBatch'
  run.disabled=projectLoading||busy||!selected.length
  run.onclick=()=>runBatch(selected)
  if(selected.length&&!batchActive)add(box,'small',t('Selected, including hidden projects · ','已选项目（含筛选隐藏项）· ')+selected.map(s=>s.name).join(' / '))
  if(!batchRows.length)return
  const done=batchRows.filter(r=>r.state==='ok'||r.state==='failed')
  const failed=batchRows.filter(r=>r.state==='failed')
  const meter=add(box,'progress')
  meter.max=batchRows.length
  meter.value=done.length
  meter.setAttribute('aria-label',t('Batch progress','批量进度'))
  add(box,'strong',t('Saved ','已保存 ')+(done.length-failed.length)+' / '+batchRows.length+t(' · Failed ',' · 失败 ')+failed.length)
  if(batchActive){
    const stop=add(box,'button',stopBatch?t('Stopping…','正在停止…'):t('Stop after current site','当前站点完成后停止'))
    stop.disabled=stopBatch
    stop.onclick=()=>{stopBatch=true;batchView()}
  }else{
    const retry=batchRows.filter(r=>r.state!=='ok')
    if(retry.length){
      const btn=add(box,'button',t('Retry unfinished','重试未完成项')+' · '+retry.length)
      btn.id='retryBatch'
      btn.disabled=projectLoading||busy
      btn.onclick=()=>runBatch(retry,true)
    }
  }
  for(const r of batchRows){
    const row=add(box,'div',null,'batchResult')
    add(row,'span',r.name)
    add(row,'b',({ok:t('Saved','已保存'),running:t('Checking…','检查中…'),queued:t('Queued','等待中'),failed:projectError(Error(r.error)),stopped:t('Skipped','已跳过')})[r.state])
  }
}
async function runBatch(sites,retry=false){
  if(projectLoading||busy||batchActive||choiceToken||!sites.length)return
  if(!confirm(t('Visit these public URLs in order and save reports locally?','按顺序访问以下公开网址，并将报告保存至本机？')+'\n'+sites.map(s=>s.url).join('\n')))return
  if(!retry)batchRows=sites.map(({id,name,url})=>({id,name,url,state:'queued'}))
  for(const r of batchRows)if(r.state!=='ok')r.state='queued'
  batchActive=true
  stopBatch=false
  try{
    await projectsAction(async()=>{
      for(const r of batchRows){
        if(r.state==='ok')continue
        if(stopBatch){r.state='stopped';continue}
        r.state='running'
        batchView()
        try{await projectAPI('/'+r.id+'/run','POST');r.state='ok'}
        catch(e){r.state='failed';r.error=e.message;if(['429','http_429'].includes(e.message))stopBatch=true}
      }
    })
  }finally{batchActive=false;projectView()}
}

async function projectsAction(work){
  if(projectLoading)return
  projectLoading=true
  batchView()
  el('clientDesk').inert=el('projectForm').inert=true
  el('projectList').inert=true
  el('savedChoices').inert=true
  el('projectNotice').textContent=t('Working…','处理中…')
  let error=''
  let afterRender
  try{if(work)afterRender=await work()}catch(e){error=projectError(e)}
  try{projectData=await projectAPI()}catch(e){error=projectError(e)}
  projectLoading=false
  el('clientDesk').inert=el('projectForm').inert=false
  el('projectList').inert=false
  el('savedChoices').inert=false
  el('projectNotice').textContent=error
  projectView()
  if(!error&&typeof afterRender==='function')afterRender()
}
let dashboardFilter='all'
function openProjects(filter='all'){
  dashboardFilter=filter
  el('projectSearch').value=''
  const alreadyOpen=el('projects').open
  el('projects').open=true
  if(alreadyOpen)projectView()
  window.scrollTo(0,0)
  el('projectTitle').focus({preventScroll:true})
}
function matchesProject(site,key){
  if(key==='scheduled')return site.days>0
  if(key==='changed')return site.changed
  if(key==='attention')return site.status==='failed'||site.pending>0||!!site.grant&&(!allowed(site)||site.gap)
  return true
}
function filterSites(){
  const query=el('projectSearch').value.trim().toLowerCase()
  let visible=0
  Array.from(el('projectList').children).forEach((card,i)=>{
    const site=projectData.sites[i]
    card.hidden=!inClient(site)||!matchesProject(site,dashboardFilter)||!(site.name+' '+site.url).toLowerCase().includes(query)
    if(!card.hidden)visible++
  })
  requestAnimationFrame(()=>{
    for(const plot of el('projectList').querySelectorAll('.visitPlot:not([data-ready])')){
      if(plot.clientWidth){plot.scrollLeft=plot.scrollWidth;plot.dataset.ready='1'}
    }
  })
  batchView()
  const hasSites=projectData.sites.some(inClient)
  el('projectSearch').parentElement.hidden=!hasSites
  el('noSites').hidden=visible>0||(!hasSites&&!!activeClient)
  el('noSites').textContent=projectData.sites.length?t('No matching projects. Clear the search or choose All.','没有匹配的项目，请清空搜索或选择全部。'):t('Add an authorized URL above, then run your first check to establish a baseline.','在上方添加获授权网址，首次检查后即可建立对比基线。')
}
function savedReviewName(visit){
  const kind={demo:t('Demo','示例'),pdf:t('Policy PDF','政策 PDF'),notice:t('Policy only','仅政策'),
    revision:t('Policy update','政策补充版'),assisted:t('Assisted visit','人工辅助')}[visit.kind]
  return [kind,visit.host].filter(Boolean).join(' · ')||t('Saved review','已保存报告')
}
// Use saved work, never the number of observations, to decide what needs follow-up.
function workspaceSteps(data,clients){
  const steps=[]
  const library=followupLibrary()
  for(const request of data.reminders||[]){
    const group=library[request.topic]
    if(!group)continue
    const reason=(request.overdue?t('Overdue · ','已逾期 · '):request.today?t('Due today · ','今天跟进 · '):'')+reminderText(request.stage)
    const missing=request.missing?t(request.missing+' outstanding','缺 '+request.missing+' 份材料'):''
    steps.push({rank:request.overdue?0:request.today?0.5:2.5,client:clients.get(request.client),visit:request,request,
      name:(request.kind==='demo'?t('Demo · ','模拟示例 · '):'')+(request.name||(request.kind==='pdf'?t('Policy PDF','政策 PDF'):t('Saved review','已保存报告'))),
      reason,detail:[group.title,missing].filter(Boolean).join(' · '),label:t('Follow up','跟进回复')})
  }
  function appendTasks(visit,client){
    for(const task of visit.tasks){
      const reason=task.overdue?t('Overdue','已逾期'):task.today?t('Due today','今天到期'):task.linked?t('Retest linked','已关联复测'):t('Open task','整改未完成')
      const topic=task.topic==='coverage'?t('Policy coverage','政策完整性'):
        task.topic==='wording'?t('Policy versions','政策版本'):task.topic?label(task.topic):''
      const caption=task.linked?t('Verify retest','核对复测结果'):t('Continue task','继续整改')
      steps.push({rank:task.overdue?0:task.today?0.5:task.linked?2:3,client,visit,task,label:caption,
        name:visit.name||savedReviewName(visit),reason,detail:[topic,task.owner].filter(Boolean).join(' · ')})
    }
  }
  for(const visit of data.independent||[])appendTasks(visit)
  for(const client of clients.values()){
    for(const visit of client.archive)appendTasks(visit,client)
    if(!client.archive.length&&!data.sites.some(s=>s.grant?.client===client.id))
      steps.push({rank:6,client,reason:t('No website yet','尚未添加网站'),label:t('Add website','添加网站')})
  }
  for(const site of data.sites){
    const client=clients.get(site.grant?.client)
    const item={client,site,name:site.name}
    if(!allowed(site)){
      const reason={paused:t('Authorization paused','授权已暂停'),expired:t('Authorization expired','授权已过期'),
        future:t('Authorization starts on ','授权开始日期 ')+site.grant.start}[site.grant.state]
      steps.push({...item,rank:1,step:'grant',reason,label:t('Review authorization','核对授权')})
    }
    else if(site.status==='failed')steps.push({...item,rank:4,step:'run',reason:t('Last check failed','上次检查失败'),label:t('Review site settings','检查网站设置')})
    else if(!site.visits.length)steps.push({...item,rank:5,step:'run',reason:t('Ready for first review','尚未开展首次审计'),label:t('Prepare review','准备审计')})
  }
  const demo=item=>Number(item.visit?.kind==='demo')
  return steps.sort((a,b)=>demo(a)-demo(b)||a.rank-b.rank||(a.task?.due||a.request?.due||'9999-99-99').localeCompare(b.task?.due||b.request?.due||'9999-99-99'))
}

// Suggestions use only the saved work summary. Never treat a browser signal as a deadline.
function nextWorkAdvice(item){
  const {task,request,site}=item
  if(request){
    return {
      draft:t('Check the questions and record whether they were shared.','核对问题清单，确认是否已交给客户。'),
      waiting:t('Check for a reply before following up with the client.','先确认是否已收到回复，再决定是否提醒客户。'),
      missing:t('Confirm what is still missing and agree on a delivery date.','核对缺少的材料，与客户约定补交日期。'),
      review:t('Compare the reply with the evidence before closing this topic.','对照证据核实回复，再决定能否结束跟进。')
    }[request.stage]
  }
  if(task){
    if(task.linked)return t('Compare the retest with the original evidence before closing the task.','先对照原始证据与复测结果，再决定是否结案。')
    if(task.topic==='coverage')return t('Ask for the full notice that applied on the visit date.','请网站负责人提供访问当天适用的完整政策。')
    if(task.topic==='数据保留')return t('Confirm when deletion starts and whether it includes backups.','请数据负责人确认删除时间和备份清理范围。')
    if(task.topic==='共享'||task.topic==='访问分析')return t('Ask the site owner to confirm the provider, purpose and data involved.','请网站负责人核实服务商、使用目的及涉及的数据。')
    return task.owner?t('Check progress with the owner and record evidence for a retest.','与负责人确认进展，记录复测所需的证据。'):
      t('Confirm who will handle the task and how to verify the outcome.','确认由谁处理，以及如何验证整改结果。')
  }
  if(item.step==='grant')return site.grant.state==='future'?
    t('Check the agreed start date. Wait for authorization to take effect.','核对约定的开始日期，等待授权生效。'):
    t('Confirm scope and dates with the client before a new visit.','再次访问前，请与客户核实授权范围和有效期。')
  if(site?.status==='failed')return t('Check the address and access requirements before trying again.','重试前先确认网址和访问条件。')
  if(site)return t('Confirm the approved address before the first visit.','首次访问前，请核对获授权的网址。')
  if(!item.visit)return t('Add the approved site and record the authorization period.','添加获授权的网站，并记录授权期限。')
}

function projectAdvice(site){
  if(!allowed(site))return nextWorkAdvice({site,step:'grant'})
  if(site.status==='failed'||!site.visits.length)return nextWorkAdvice({site})
  if(site.gap)return t('Check which evidence is missing in the latest report before drawing conclusions.','先查看最新报告中缺少哪些证据，补齐后再判断。')
  if(site.alerts)return t('Compare the flagged observations with the original policy wording.','对照政策原文，核实报告中标出的潜在差异。')
  if(site.changed)return t('Compare the latest two reports to see what changed.','对照最近两份报告，确认具体变化。')
  if(site.pending)return t('Review the observations in the latest report with the site owner.','与网站负责人核实最新报告中的待核查事项。')
}

function workGroup(item){
  if(item.visit?.kind==='demo')return 'demo'
  if(item.task?.overdue||item.request?.overdue)return 'late'
  if(item.task?.today||item.request?.today)return 'today'
  return 'other'
}

let workScope='', workGroupFilter='', unavailableWorkspace=null
function workFilters(panel,steps){
  const scopes=new Map()
  for(const item of steps){
    if(item.visit?.kind==='demo')scopes.set('demo',t('Demo','模拟示例'))
    else if(item.client)scopes.set(item.client.id,item.client.name)
    else scopes.set('independent',t('No client assigned','未关联客户'))
  }
  if(!scopes.has(workScope))workScope=''
  const scoped=steps.filter(item=>!workScope||(item.visit?.kind==='demo'?'demo':item.client?.id||'independent')===workScope)
  const filters=add(panel,'div',null,'workFilters')
  const names={late:t('Overdue','已逾期'),today:t('Due today','今天到期'),other:t('Other work','其他待办'),demo:t('Demo','示例')}
  const counts=new Map()
  for(const key of Object.keys(names)){
    const count=scoped.filter(item=>workGroup(item)===key).length
    if(count)counts.set(key,count)
  }
  if(!counts.has(workGroupFilter)||counts.size<2)workGroupFilter=''
  function change(id){
    homeView()
    const target=el(id)||panel.querySelector('.dailyHeading button')
    target?.focus({preventScroll:true})
  }
  if(counts.size>1){
    const group=add(filters,'div',null,'workTabs')
    group.setAttribute('role','group')
    group.setAttribute('aria-label',t('Filter by deadline','按期限筛选'))
    for(const [key,count] of [['',scoped.length],...counts]){
      const tab=add(group,'button',key?names[key]:t('All','全部'))
      tab.id='workTab-'+(key||'all')
      tab.dataset.group=key
      tab.setAttribute('aria-pressed',String(workGroupFilter===key))
      add(tab,'span',count)
      tab.onclick=()=>{workGroupFilter=key;change(tab.id)}
    }
  }
  if(scopes.size>1){
    const select=add(filters,'select')
    select.id='workClient'
    select.setAttribute('aria-label',t('Filter work by client','按客户筛选待办'))
    for(const [key,name] of [['',t('All clients','全部客户')],...scopes])
      select.add(new Option(name,key,false,key===workScope))
    select.onchange=()=>{workScope=select.value;workGroupFilter='';change(select.id)}
  }
  if(!filters.childElementCount)filters.remove()
  return scoped.filter(item=>!workGroupFilter||workGroup(item)===workGroupFilter)
}

let homeExpanded=false, pausedReview=''
function homeView(){
  const panel=el('dailyWork')
  panel.hidden=true
  panel.removeAttribute('aria-labelledby')
  panel.replaceChildren()
  if(busy||choiceToken||batchActive||current&&!editing||el('projects').open)return
  if(unavailableWorkspace===projectData){
    panel.hidden=false
    add(panel,'p',t('Could not load your local work. Your saved records have not changed.','暂时无法读取待办。已保存的记录未改动。'),'workError').setAttribute('role','alert')
    const retry=add(panel,'button',t('Try again','重新读取'))
    const inbox=el('tryTasks')
    inbox.replaceChildren()
    entryIcon(inbox,'tryTasks')
    add(inbox,'strong',t('Reload to-do list','重新读取待办'))
    inbox.onclick=()=>retry.click()
    retry.onclick=()=>{retry.disabled=true;refreshWorkspace()}
    return
  }
  const clients=new Map((projectData.clients||[]).map(c=>[c.id,c]))
  const steps=workspaceSteps(projectData,clients)
  if(steps.length<2)workScope=workGroupFilter=''
  const inbox=el('tryTasks')
  inbox.replaceChildren()
  entryIcon(inbox,'tryTasks')
  add(inbox,'strong',t('To-do list','处理待办')+' · '+steps.length)
  add(inbox,'small',steps.length?t('Review outstanding work','查看待跟进事项'):t('No outstanding items','暂无待办'))
  inbox.onclick=()=>{
    if(!steps.length){
      panel.hidden=false
      panel.removeAttribute('aria-labelledby')
      panel.replaceChildren()
      add(panel,'h2',t('No outstanding items','暂无待办'))
      add(panel,'p',t('Client replies, overdue tasks and authorization reminders will appear here.','客户回复、逾期任务和授权提醒将在这里显示。'))
      add(panel,'button',t('Back','返回')).onclick=()=>{homeView();inbox.focus()}
    }else{
      homeExpanded=true
      workScope=workGroupFilter=''
      homeView()
    }
    panel.tabIndex=-1
    panel.focus({preventScroll:true})
    panel.scrollIntoView({block:'start'})
  }
  const recent=steps.length?[]:projectData.sites.filter(s=>s.visits.length)
    .map(s=>({client:clients.get(s.grant?.client),name:s.name,visit:s.visits[0]}))
    .sort((a,b)=>Date.parse(b.visit.started)-Date.parse(a.visit.started))
  if(!steps.length&&projectData.recent){
    const visit=projectData.recent
    if(visit.kind!=='demo'||!recent.length){
      recent.push({name:savedReviewName(visit),visit,independent:true})
      recent.sort((a,b)=>Date.parse(b.visit.started)-Date.parse(a.visit.started))
    }
  }
  const items=steps.length?steps:recent
  if(items.length<2)homeExpanded=false
  if(!items.length)return
  panel.hidden=false
  const head=add(panel,'div',null,'dailyHeading')
  const title=add(head,'h2',steps.length?(homeExpanded?t('Work queue','待办清单'):t('Recommended next','建议优先处理')):
    recent.some(x=>x.independent)?t('Continue a saved review','继续已保存的审计'):t('Recent project reports','最近的项目报告'))
  title.id='dailyTitle'
  panel.setAttribute('aria-labelledby',title.id)
  if(steps.length&&!homeExpanded){
    const due=steps.filter(x=>workGroup(x)==='today').length
    const late=steps.filter(x=>workGroup(x)==='late').length
    if(late)add(head,'span',t(late+' overdue',late+' 项已逾期'),'lateCount')
    if(due)add(head,'span',t(due+' due today',due+' 项今天到期'),'todayCount')
  }
  if(items.length>1){
    const more=add(head,'button',homeExpanded?t('Show less','收起'):t('View all ('+items.length+')','查看全部（'+items.length+'）'))
    more.setAttribute('aria-expanded',String(homeExpanded))
    more.onclick=()=>{homeExpanded=!homeExpanded;workScope=workGroupFilter='';homeView();panel.querySelector('button')?.focus()}
  }
  const names=new Set(), repeated=new Set()
  for(const item of steps){
    if(!item.task||item.client)continue
    if(names.has(item.name))repeated.add(item.name)
    names.add(item.name)
  }
  const shown=!homeExpanded?items.slice(0,1):steps.length?workFilters(panel,steps):items
  for(const item of shown){
    const row=add(panel,'div',null,'dailyRow')
    row.dataset.group=workGroup(item)
    const info=add(row,'div')
    add(info,'strong',[item.client?.name,item.name].filter(Boolean).join(' · '))
    const date=item.visit?.started?new Date(item.visit.started).toLocaleString(document.documentElement.lang,
      {year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):''
    const details=add(info,'small',[item.reason,item.detail].filter(Boolean).join(' · '))
    const due=item.task?.due||item.request?.due
    if(due){
      details.append(' · ')
      add(details,'time',due,'dueDate').dateTime=due
    }
    if(date&&!item.request&&(!item.task||!item.client&&repeated.has(item.name)))
      add(details,'time',date).dateTime=item.visit.started
    if(item.task?.overdue||item.request?.overdue)row.classList.add('late')
    if(item===shown[0]){
      const advice=nextWorkAdvice(item)
      if(advice)add(info,'p',advice,'workAdvice')
    }
    const action=add(row,'button',item.label||t('Open report','打开报告'))
    action.setAttribute('aria-label',[action.textContent,info.firstElementChild.textContent,details.textContent].filter(Boolean).join(' · '))
    action.onclick=async()=>{
      if(busy||choiceToken||batchActive||projectLoading||loadingHistory)return
      if(item.visit){
        if(storedId===item.visit.id&&current&&editing){
          el('edit').click()
          if(item.task){
            const list=report.querySelector('.executive details')
            resetTaskFilters(list,current)
            list.dataset.focusTask=item.task.task
            list.open=true
            list.scrollIntoView()
          }
        }else{
          if(current&&workLogs.get(current)?.drafts.size&&!confirm(t('Discard unsaved task edits and open another report?','放弃未保存的整改修改，打开另一份报告？')))return
          action.disabled=true
          action.setAttribute('aria-busy','true')
          action.textContent=t('Opening…','正在打开…')
          await openVisit(item.visit,item.task?.task)
          action.disabled=false
          action.removeAttribute('aria-busy')
          action.textContent=item.label||t('Open report','打开报告')
          if(el('notice').textContent){
            panel.querySelector('.workError')?.remove()
            const alert=add(panel,'p',el('notice').textContent,'workError')
            alert.setAttribute('role','alert')
          }
        }
        if(item.request&&storedId===item.visit.id&&!editing)openCorrespondence(item.request.topic)
        return
      }
      selectClient(item.client?.id||'')
      homeTarget=item
      openProjects()
    }
  }
  if(homeExpanded&&steps.some(x=>x.client&&x.task))remediationButton(panel,'')
}

let homeTarget=null
function continueFromHome(){
  const item=homeTarget
  homeTarget=null
  if(!item||!el('projects').open||el('projectNotice').textContent)return
  if(!item.site){
    if(el('clientSelect').value===item.client.id)el('projectUrl').focus()
    return
  }
  const site=projectData.sites.find(s=>s.id===item.site.id&&inClient(s))
  if(site)focusProject(site.id,allowed(site)?item.step:'grant')
  else el('projectNotice').textContent=t('This site changed. Check the current project list.','网站记录已变更，请查看最新的项目列表。')
}

function dashboard(){
  homeView()
  const sites=el("projects").open?projectData.sites.filter(inClient):projectData.sites
  const panel=el('overview')
  panel.replaceChildren()
  panel.hidden=!sites.length || !!(current&&!editing) && !el('projects').open || !!projectData.clients?.length&&el('projects').open
  const options=[['all',t('All projects','全部项目')],['scheduled',t('Scheduled','定期检查')],['changed',t('Latest changes','最近有变化')],['attention',t('Needs attention','待核查项目')]]
  const select=el('projectFilter')
  select.replaceChildren()
  for(const [key,name] of options){
    const count=sites.filter(s=>matchesProject(s,key)).length
    select.add(new Option(name+' · '+count,key,false,key===dashboardFilter))
    const tile=add(panel,'button',null,'statTile')
    tile.dataset.filter=key
    tile.dataset.active=String(count>0)
    tile.setAttribute('aria-pressed',String(el('projects').open && dashboardFilter===key))
    add(tile,'span',name)
    add(tile,'strong',count)
    add(tile,'small','↗').setAttribute('aria-hidden','true')
    tile.onclick=()=>openProjects(key)
  }
  el('projectSearch').placeholder=t('Find by name or URL','搜索名称或网址')
  el('projectSearch').setAttribute('aria-label',el('projectSearch').placeholder)
  select.setAttribute('aria-label',t('Filter projects','筛选项目'))
  el('edit').hidden=!current&&!el('projects').open
  if(el('projects').open)el('edit').textContent=t('+  New review','＋  新建审计')
  else if(editing&&pausedReview&&pausedReview===storedId)el('edit').textContent=t('Saved locally · Back to report','已保存 · 返回报告')
  else if(current)el('edit').textContent=editing?t('← Back to report','← 返回报告'):t('← Workspace','← 返回工作台')
  if(el('projects').open)el('where').textContent=t('Workspace  /  Clients & projects','工作台  /  客户与项目')
  else el('where').textContent=current&&!editing?t('Workspace  /  Report','工作台  /  审计报告'):t('Workspace  /  Home','工作台  /  首页')
  el('dashboardNav').textContent=t('Clients & projects','客户与项目')
  el('dashboardNav').setAttribute('aria-expanded',String(el('projects').open))
  el('historyNav').textContent=t('Review history','历史报告')
  el('projectBack').textContent=t('← Back to workspace','← 返回工作台')
}
function trend(card,site,openVisit){
  const points=site.visits.slice(0,8).reverse()
  if(points.length<2)return
  const chart=add(card,'div',null,'siteTrend')
  const caption=add(chart,'div',null,'chartCaption')
  add(caption,'strong',t('Recent visits','近期观测'))
  add(caption,'span',t('Cross-site hosts','跨站主机'),'hostKey')
  add(caption,'span','Cookie','cookieKey')
  const plot=add(chart,'div',null,'visitPlot')
  const max=Math.max(1,...points.flatMap(v=>[v.hosts,v.cookies]))
  for(const v of points){
    const date=new Date(v.started)
    const bar=add(plot,'button',null,'visitBar')
    bar.title=date.toLocaleString()+t(' · Open report',' · 打开报告')
    bar.setAttribute('aria-label',bar.title+' · '+v.hosts+t(' hosts',' 个主机')+' · '+v.cookies+' Cookie')
    bar.onclick=()=>openVisit(v)
    const bars=add(bar,'span',null,'columns')
    for(const n of [v.hosts,v.cookies]){
      const mark=add(bars,'span')
      mark.style.height=(n/max*64)+'px'
      add(mark,'span',String(n))
    }
    add(bar,'small',date.toLocaleDateString(t('en-US','zh-CN'),{month:'numeric',day:'numeric'}))
  }
  add(chart,'small',t('Oldest to newest · Select a visit to open its evidence.','从早到晚排列，选择一列查看当次证据。'))
}
window.addEventListener('resize',()=>{
  for(const plot of el('projectList').querySelectorAll('.visitPlot'))plot.scrollLeft=plot.scrollWidth
})
el('projectSearch').oninput=filterSites
el('projectFilter').onchange=e=>{dashboardFilter=e.target.value;dashboard();filterSites()}
function openClientList(){
  if(activeClient&&!batchActive&&!projectLoading&&!homeTarget)selectClient('')
  openProjects()
}
el('dashboardNav').onclick=openClientList
el('historyNav').onclick=()=>{
  el('projects').open=false
  el('archive').open=true
  el('archiveTitle').focus()
  el('archiveTitle').scrollIntoView({block:'start'})
}
el('projectBack').onclick=()=>{el('projects').open=false;goTop()}

const openVisit=(visit,task)=>historyAction(async()=>{
  if(current&&!storedId&&!confirm(t('Replace unsaved report?','替换未保存报告？')))return
  const r=await archiveRequest('/'+visit.id)
  installReport(await r.text(),r.headers.get('X-Review'),visit.id)
  switchMode(reportPdf)
  el('projects').open=false
  goTop()
  if(task){
    const list=report.querySelector('.executive details')
    if(list){
      list.dataset.focusTask=task
      list.open=true
      list.scrollIntoView()
    }
  }
})
let activeClient=''
const inClient=s=>!activeClient||s.grant?.client===activeClient
const allowed=s=>!s.grant||s.grant.state==='active'
function deskField(parent,label,value,max){
  const input=add(add(parent,'label',label),'input')
  if(max)input.maxLength=max
  else input.type='date'
  input.required=true
  input.value=value||''
  return input
}
function deskForm(parent,title){
  const section=add(parent,'details',null,'governForm')
  add(section,'summary',title)
  return add(section,'form')
}
function selectClient(id){
  openedPair=null
  activeClient=id
  pickedSites.clear()
  batchRows=[]
  dashboardFilter='all'
  el('projectSearch').value=''
  el('projectForm').reset()
}
function control(topic){
  const rows={
    '政策覆盖':['1.3–1.5, 5','12–14',t('Confirm the current notice and check what individuals see at collection.','获取现行政策，核实收集时向个人展示的告知内容。')],
    '数据保留':['11.2','5(1)(e), 13(2)(a), 14(2)(a)',t('Verify retention periods, deletion logs and applicable exceptions.','核对留存期限、删除日志及适用例外。')],
    '共享':['5, 6','6, 13(1)(e), 14(1)(e)',t('Check recipient contracts, transmitted fields, purpose and lawful basis.','核对接收方合同、实际字段、用途和合法依据。')],
    '跨境传输':['8, 1.4(f)–(g)','44–49',t('Confirm actual destinations, safeguards and exceptions with the client. A host name cannot establish a transfer.','向客户核实实际目的地、保障措施及例外，域名无法证明跨境传输。')],
    'Cookie':['3, 5','5(1)(c), 6, 7(3)',t('Identify personal data and purpose. Retest consent withdrawal if consent is used. Check separate cookie rules.','核实个人信息及用途。若依赖同意，复测撤回流程。另核对 Cookie 专项规则。')],
    '撤回同意':['3, 6','7(3)',t('If relying on consent, test withdrawal and check subsequent processing. Review Australian collection and use separately.','若依赖同意，测试撤回及后续处理。澳洲另核对收集和使用。')],
    '删除请求':['11.2','17',t('Verify erasure handling and exceptions. APP 11.2 concerns disposal of unneeded information, not a general right to erasure.','核对删除处理及例外。APP 11.2 关注不再需要的信息处置，不代表一般删除请求权。')],
    '收集':['3, 5','5(1)(c), 6, 13–14',t('Map the fields collected to purpose, necessity, legal basis and notice.','逐项核对字段、目的、必要性、合法依据和告知。')]
  }
  rows['访问分析']=['3, 5, 6','5(1)(b), 6, 13–14',t('Verify which analytics events are sent, what starts collection and which purposes are disclosed.','核对分析事件、触发收集的条件和已告知的用途。')]
  rows['广告与衡量']=['5, 6, 7','6, 13–14, 21',t('Check audience use, applicable direct marketing rules and the objection or opt-out route.','核实受众用途、直接营销适用条件及拒绝或退出途径。')]
  const [au,eu,action]=rows[topic]||rows['共享']
  return {refs:'APP '+au+'   ·   GDPR Art. '+eu,action}
}
// These components contain only report data. Draft notes and assignee names stay local.
function coverBand(root,version,kind,title,subject){
  const cover=add(root,'div',null,'coverBand')
  const line=add(cover,'div',null,'coverLine')
  add(line,'strong','AI PRIVACY AUDITOR   /   '+version)
  add(line,'span',kind)
  add(cover,'h1',title)
  add(cover,'p',subject)
}
function printBar(root,values,total){
  const track=add(root,'div',null,'barTrack')
  track.setAttribute('aria-hidden','true')
  if(total>0)values.forEach((value,i)=>{
    const part=add(track,'i')
    if(values.length>1)part.dataset.rank=i+1
    part.style.width=100*value/total+'%'
  })
}
function followUpSheet(root,items,reportData){
  const ordered=reportData?workOrder(reportData,items,Object.fromEntries(items.map(x=>[x.key,x])),
    Object.fromEntries(items.map(x=>[x.key,x.review]))):items.map((x,i)=>({x,i}))
  const open=ordered.filter(({x})=>x.state!=='resolved'&&!dismissed(x.review))
  if(!open.length)return
  const sheet=add(root,'div',null,'followUp')
  if(open.length<=14)sheet.style.breakInside='avoid'
  add(sheet,'h2',t('Follow-up checklist','整改跟进清单'))
  add(sheet,'p',t('Agree an owner and due date for each item that needs action. Record the retest date and evidence reference before closing it.',
    '请为需要跟进的事项确认负责人和截止日期。关闭任务前，请记录复测日期及证据编号。'))
  const table=add(sheet,'table')
  const header=add(add(table,'thead'),'tr')
  for(const title of [t('Item','核查事项'),t('Owner','负责人'),t('Due date','截止日期'),t('Retest / evidence','复测日期及证据编号')]){
    add(header,'th',title).scope='col'
  }
  const body=add(table,'tbody')
  for(const {x,i} of open){
    const tr=add(body,'tr')
    const topic=reportData&&taskRow(reportData,x.key)?.status==='服务未识别'?t('Unknown provider','服务商待确认'):x.topic==='政策覆盖'?t('Policy coverage','政策覆盖'):x.topic?label(x.topic):x.title
    const page=x.topic&&x.title?.match(/^E0[0-9]+ · /)?.[0]||''
    const cell=add(tr,'th',followupId(i)+'   '+page+topic)
    cell.scope='row'
    if(reportData){
      const priority=add(cell,'span',x.review?.outcome==='confirmed'?t('Confirmed issue','已确认问题'):priorityName(x.rank),'sheetPriority')
      priority.dataset.rank=x.rank
    }
    add(tr,'td')
    add(tr,'td',x.due||'')
    const refs=reportData?x.evidenceIds||[]:
      [...x.refs,...x.citations.flatMap(c=>[c,c.exception].filter(Boolean).map(q=>'L'+q.line))]
    const retest=x.retest===true?t('Retest linked','已关联复测'):x.retest?'#'+x.retest.slice(0,16):''
    const ids=[...new Set(refs)]
    const basis=ids.length?ids.slice(0,4).join(' · ')+(ids.length>4?' …':''):
      x.topic==='政策覆盖'?t('Source gap','原文缺口'):followupId(i)
    add(tr,'td',[basis,retest].filter(Boolean).join(' · '))
  }
  add(sheet,'small',t('Use the item number to find the corresponding evidence in this report. A retest link alone does not confirm resolution.',
    '请按事项编号回查本报告中的证据。仅有关联复测记录，仍需人工确认整改结果。'))
}
function clientCharts(root,d,trend){
  const pair=add(root,'div',null,'chartPair')
  const comparison=add(pair,'div')
  add(comparison,'b',t('Potential discrepancies','潜在差异'))
  if(d.comparable){
    const max=Math.max(1,d.prior,d.current)
    for(const [label,value] of [[t('Previous','上次'),d.prior],[t('Latest','最新'),d.current]]){
      const row=add(comparison,'div',null,'barRow')
      add(row,'span',label)
      printBar(row,[value],max)
      add(row,'strong',value)
    }
    add(comparison,'small',t(d.comparable+(d.comparable===1?' comparable site':' comparable sites'),d.comparable+' 个可比网站'))
  }else add(comparison,'small',trend)
  const progress=add(pair,'div')
  add(progress,'b',t('Remediation progress','整改进度'))
  if(d.tracked){
    printBar(progress,[d.resolved],d.tracked)
    add(progress,'small',t(`Resolved ${d.resolved} of ${d.tracked} · ${d.tracked-d.resolved} remaining`,`已登记 ${d.tracked} 项，已解决 ${d.resolved} 项，剩余 ${d.tracked-d.resolved} 项`))
  }else add(progress,'small',t('No saved task updates. Completion cannot be calculated.','暂无任务更新记录，无法计算完成率。'))
  add(progress,'small',t('Overdue tasks · ','逾期任务 · ')+d.tasks.filter(x=>x.overdue).length)
}

function portfolioCharts(panel,d,trend){
  const charts=add(panel,'div',null,'portfolioCharts')
  const progress=add(charts,'div')
  add(progress,'b',t('Remediation progress','整改进度'))
  if(d.tracked){
    const bar=add(progress,'progress')
    bar.max=d.tracked
    bar.value=d.resolved
    bar.setAttribute('aria-label',t('Saved tasks resolved','已登记任务完成率'))
    add(progress,'small',t(`Resolved ${d.resolved} of ${d.tracked} · Remaining ${d.tracked-d.resolved}`,`已解决 ${d.resolved} 项，共 ${d.tracked} 项 · 剩余 ${d.tracked-d.resolved} 项`))
  }else add(progress,'small',t('Save a task update to start tracking progress.','保存任务更新后即可查看整改进度。'))
  const comparison=add(charts,'div')
  add(comparison,'b',t('Potential discrepancies','潜在差异'))
  if(!d.comparable){
    add(comparison,'small',trend)
    return
  }
  const max=Math.max(d.prior,d.current,1)
  for(const [label,n] of [[t('Previous','上次'),d.prior],[t('Latest','最新'),d.current]]){
    const line=add(comparison,'div',null,'compareBar')
    add(line,'span',label)
    const track=add(line,'div')
    track.setAttribute('aria-hidden','true')
    add(track,'i').style.width=100*n/max+'%'
    add(line,'b',n)
  }
  add(comparison,'small',t(d.comparable+(d.comparable===1?' comparable site':' comparable sites'),`${d.comparable} 个可比网站`))
}
// Only the latest archived observation per current site contributes to coverage.
// A failed retry keeps its earlier evidence, but cannot establish current coverage.
function clientOverview(root,d,client){
  const sites=d.sites, visited=sites.filter(s=>s.points.length)
  const latest=visited.filter(s=>s.status!=='failed')
  const sufficient=latest.filter(s=>!s.points[0].gap)
  const total=latest.reduce((n,s)=>n+s.points[0].alerts,0)
  const overdue=d.tasks.filter(task=>task.overdue).length
  const outstanding=d.topics.reduce((n,x)=>n+x.counts.missing+x.counts.more+x.counts.pending,0)
  const grid=add(root,'div',null,'deskMetrics')
  function metric(title,value,note,warn){
    const box=add(grid,'div',null,warn?'needsReview':'')
    add(box,'span',title)
    add(box,'strong',value)
    add(box,'small',note)
  }
  const failed=sites.filter(s=>s.status==='failed').length
  const inactive=sites.filter(s=>s.grant!=='active').length
  metric(t('Sites reviewed','已审计网站'),sites.length?visited.length+' / '+sites.length:'—',
    [failed?t(failed+' failed last check',failed+' 站上次失败'):'',inactive?t(inactive+' inactive grants',inactive+' 站需核对授权'):''].filter(Boolean).join(' · ')||
      (sites.length?t('Sites with a saved review','已有归档的网站'):t('No current sites','暂无在管网站')),failed||inactive)
  metric(t('Potential discrepancies','潜在差异'),latest.length?total:'—',
    latest.length?t('Check against the notice','需对照政策人工核实'):t('No current results','暂无本次可用结果'),total)
  metric(t('Policy evidence','政策证据'),latest.length?sufficient.length+' / '+latest.length:'—',
    outstanding?t(outstanding+' materials to check',outstanding+' 份材料待核实'):t('Sufficient text / usable visits','正文充分 / 可用结果'),outstanding||sufficient.length<latest.length)
  metric(t('Tasks resolved','已解决整改'),d.tracked?d.resolved+' / '+d.tracked:'—',
    d.tracked?t(overdue+' overdue · '+(d.tracked-d.resolved)+' open',overdue+' 项逾期 · '+(d.tracked-d.resolved)+' 项未完成'):t('No tasks recorded','暂无已登记任务'),overdue)
  const issues=[]
  for(const task of d.tasks.filter(task=>task.overdue).sort((a,b)=>a.due.localeCompare(b.due))){
    issues.push([-1,task.name,[t('Overdue','已逾期'),label(task.topic),task.due].join(' · '),
      ()=>openVisit({id:task.id},task.key)])
  }
  for(const s of sites){
    const point=s.points[0]
    const site=projectData.sites.find(x=>x.grant?.client===client.id&&x.url===s.url)
    if(!site)continue
    if(s.grant!=='active')issues.push([1,s.name,t('Check authorization before another visit','再次访问前请核对授权'),()=>focusProject(site.id,'grant')])
    if(s.status==='failed'){
      issues.push([0,s.name,t('Latest check failed. Verify access first.','上次检查失败，请先核实访问条件。'),()=>focusProject(site.id,s.grant==='active'?'run':'grant')])
    }else if(point){
      const reasons=[]
      if(point.gap)reasons.push(t('Incomplete evidence','证据不完整'))
      if(point.alerts)reasons.push(t(point.alerts+' possible discrepancies',point.alerts+' 项潜在差异'))
      if(reasons.length)issues.push([2,s.name,reasons.join(' · '),()=>openVisit(point)])
    }else if(s.grant==='active')issues.push([4,s.name,t('First review pending','尚未首次审计'),()=>focusProject(site.id,'run')])
  }
  for(const x of d.topics){
    const n=x.counts.missing+x.counts.more+x.counts.pending
    const topic=followupLibrary()[x.topic]?.title
    if(n)issues.push([3,x.name,[topic,t(n+' materials to check',n+' 份材料待核实')].filter(Boolean).join(' · '),async()=>{
      await openVisit({id:x.id})
      if(storedId===x.id&&!editing)openCorrespondence(x.topic)
    }])
  }
  if(!issues.length)return
  const list=add(root,'div',null,'clientIssues')
  add(list,'h3',t('Review first','优先核查'))
  let rest
  issues.sort((a,b)=>a[0]-b[0]).forEach(([,name,reason,go],i)=>{
    if(i===2){
      rest=add(list,'details')
      add(rest,'summary',t('More items ('+(issues.length-2)+')','另有 '+(issues.length-2)+' 项'))
    }
    const link=add(rest||list,'button')
    add(link,'strong',name)
    add(link,'span',reason)
    add(link,'b',' →').setAttribute('aria-hidden','true')
    link.onclick=go
  })
}

function deliveryStatus(box,client,state,opened=false){
  box.replaceChildren()
  const message=add(box,'div')
  const date=state.confirmed?new Date(state.confirmed).toLocaleString(document.documentElement.lang):''
  const title=state.current?t('Delivery confirmed manually','已人工确认交付'):
    state.confirmed?t('Records changed since delivery','交付后记录有变化'):opened?t('Report opened · delivery unconfirmed','已打开报告 · 交付待确认'):t('Delivery unconfirmed','尚未确认交付')
  add(message,'strong',title)
  add(message,'small',state.current?t('Recorded ','登记于 ')+date:
    state.confirmed?t('Last confirmed ','上次确认于 ')+date+t(' · Review the new version.',' · 请复核新版。'):
    t('Only confirm after sharing the report yourself.','请在自行交付报告后再确认。'))
  if(!opened&&!state.confirmed)return
  const confirmNew=opened&&!state.current
  const action=add(box,'button',confirmNew?t('Confirm delivery','确认已交付'):t('Undo confirmation','撤销确认'))
  action.onclick=async()=>{
    if(!confirm(confirmNew?t('Have you shared this report with the client? This only records delivery locally.','已将这份报告交给客户？本操作只在本机登记。'):t('Remove the last delivery confirmation?','撤销最近一次交付确认？')))return
    action.disabled=true
    try{
      const next=await projectAPI('/clients/'+client.id+'/delivery','PUT',
        {version:state.version,confirmed:state.confirmed,delivered:confirmNew})
      deliveryStatus(box,client,next,opened)
    }catch(e){
      action.disabled=false
      action.textContent=t('Refresh records','刷新记录')
      action.onclick=()=>projectsAction()
      message.lastElementChild.textContent=e.message==='409'?t('Records changed. Refresh and review again.','记录已变化，请刷新后重新核对。'):projectError(e)
    }
  }
}
function portfolioView(root,client){
  const overview=add(root,'div',null,'clientOverview')
  const panel=add(root,'div',null,'portfolio')
  const status=add(panel,'div',null,'clientStatus')
  status.setAttribute('role','status')
  const summary=add(status,'strong',t('Loading client records…','正在读取客户记录…'))
  const button=add(panel,'button',t('Client report / PDF','客户综合报告 / PDF'))
  button.id='clientPDF'
  button.disabled=true
  projectAPI('/clients/'+client.id+'/report').then(d=>{
    if(!panel.isConnected)return
    clientOverview(overview,d,client)
    const hasRecords=d.sites.some(s=>s.points.length)||d.tracked||d.topics.length
    if(hasRecords)deliveryStatus(status,client,d.delivery)
    else summary.textContent=t('No report evidence yet','暂无可汇总的报告证据')
    const charts=add(panel,'details',null,'clientTrends')
    add(charts,'summary',t('Remediation and trends','整改进度与变化趋势'))
    const trend=t('Trend requires two comparable reviews of a site.','每站至少需要两次可比观测才能展示趋势。')
    portfolioCharts(charts,d,trend)
    add(charts,'small',t('Same version and adequate text coverage. PDF contains URLs and excerpts. Review before sharing.','仅汇总同版本且正文覆盖充分的报告。PDF 包含网址与摘录，请核对后分享。'))
    button.disabled=!hasRecords
    button.onclick=()=>reviewDelivery({
      portfolio:true,
      load:()=>projectAPI('/clients/'+client.id+'/report'),
      send:(paper,w,fresh)=>{
        const doc=w.document
        doc.title=paper.printTitle
        doc.documentElement.lang=paper.printLang
        for(const css of paper.printStyles)add(doc.head,'style',css)
        doc.body.className='delivery'
        add(doc.body,'button',t('Print / Save PDF','打印 / 另存为 PDF')).onclick=()=>w.print()
        doc.body.append(...paper.childNodes)
        deliveryStatus(status,client,fresh.delivery,true)
      },
      build:buildPortfolio
    })
    function buildPortfolio(d,rows){
      const completion=d.tracked?Math.round(100*d.resolved/d.tracked)+'% ('+d.resolved+'/'+d.tracked+')':'—'
      const doc=document.implementation.createHTMLDocument()
      const body=doc.createElement('div')
      doc.title='AI Privacy Auditor · '+d.name
      doc.documentElement.lang=t('en','zh-CN')
      add(doc.head,'style',`
        @page{size:A4;margin:16mm;@bottom-left{content:"AI Privacy Auditor";font:8pt sans-serif;color:#48605c}@bottom-right{content:counter(page) "  /  " counter(pages);font:9pt sans-serif;color:#48605c}}
        body{max-width:178mm;margin:22px auto;font:10pt/1.39 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#173834;overflow-wrap:anywhere}
        h1{font-size:24pt;line-height:1.18;margin:8px 0}h2{font-size:15pt;margin:22px 0 6px;border-top:2px solid #176153;padding-top:10px;break-after:avoid}
        p{margin:5px 0}small{display:block;color:#49635e;font-size:9pt}b,a{color:#086956}a{margin-right:16px}
        article,tr,.stats{break-inside:avoid}article{padding:7px 0;border-bottom:1px solid #bccfc9}
        blockquote{margin:6px 0;padding-left:10px;border-left:2px solid #589081}
        .stats{display:flex;gap:14px;margin:18px 0}.stats div{flex:1;border-left:3px solid #14816a;padding-left:10px}.stats strong{display:block;font-size:16pt}
        button{background:#075744;color:white;padding:10px 18px;border:0;border-radius:8px;cursor:pointer;float:right}
        @media print{*{font-variant-ligatures:none!important}button{display:none}body{margin:0}h2+small{break-after:avoid}}
        :root{print-color-adjust:exact;-webkit-print-color-adjust:exact}
        body{color:#1b3345;font-size:10pt;line-height:1.43}
        body>b:first-of-type{display:block;border-top:4px solid #0a7261;padding-top:14px;letter-spacing:1.1px;font-size:9pt;margin-right:46mm}
        h1{color:#113548;font-size:26pt;letter-spacing:-.03em;margin:12px 0 2px}
        h1+p{color:#496477;font-size:11pt}
        h2{font-size:14pt;line-height:1.35;margin:18px 0 9px;border-color:#a7c1ca;border-width:1px;white-space:pre-wrap}
        .stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
        .stats div{padding:12px;background:#edf4f6;border-radius:5px;border:0;border-bottom:2px solid #b9ced6}
        .stats div:first-child{background:#153d4c;color:white;border-color:#153d4c}
        .stats div:first-child small{color:#cbefe5}
        .stats strong{font-size:15pt;line-height:1.25;font-variant-numeric:tabular-nums}
        .stats small{margin-top:6px}
        article{padding:12px 0;border-color:#d4e0e6}
        article strong{display:block;font-size:11pt;color:#123e50;margin-bottom:3px}
        article small{font-size:8.5pt}
        article blockquote{background:#f2f7f8;padding:7px 10px;border-color:#227562}
        article b{display:block;font-size:9pt;margin:7px 0 3px}
        .evidence{break-before:page;border-top:4px solid #0a7261}
        .entryHeading{display:flex;gap:10px;justify-content:space-between;align-items:start}
        .pill{flex:none;padding:3px 8px;border-radius:5px;background:#e9f0f4;color:#294e62;font-size:9pt}
        .late{background:#fff0e1;color:#904119}.done{background:#dcf3e9;color:#09594d}
        .action{margin-bottom:0}
        .reading{background:#eff6f6;border-left:3px solid #107565;padding:10px 12px;break-inside:avoid}
        @media print{
          .evidence ~ article{padding:7px 0}
          .evidence ~ article p{margin:3px 0 0}
          .evidence ~ article b{margin:4px 0 0}
          .evidence ~ article blockquote{margin:4px 0;padding:4px 9px}
        }
        @media screen{html{background:#e9eff2}body{padding:36px;background:white;box-shadow:0 8px 28px #17344b14}}
        @media screen and (max-width:600px){body{padding:16px}.stats{grid-template-columns:1fr 1fr}button{float:none;margin-bottom:12px}}
      `)
      add(doc.head,'style',el('deliveryStyle').textContent)
      body.className='delivery'
      coverBand(body,'5.0',t('CLIENT REVIEW','客户复核'),d.name,
        t('Privacy evidence & remediation','隐私审计证据与整改')+'   /   '+new Date(d.generated).toISOString().slice(0,16).replace('T',' ')+' UTC')
      add(body,'h2',t('01   Executive summary','01   管理层摘要'))
      const reviewed=verdictSummary([...d.tasks,...d.findings].map(x=>x.review).filter(Boolean))
      if(reviewed)add(body,'p',t('Human review · ','人工复核 · ')+reviewed,'humanVerdict')
      const stats=add(body,'div',null,'stats')
      const gaps=d.sites.filter(s=>s.status==='failed'||!s.points.length||s.points[0].gap).length
      for(const [title,n] of [[t('Current sites','当前网站'),d.sites.length],[t('Evidence gaps','证据缺口网站'),gaps],[t('Resolved','完成率'),completion],[t('Linked retests','已关联复测'),d.tasks.filter(x=>x.retest).length]]){
        const tile=add(stats,'div');add(tile,'strong',n);add(tile,'small',title)
      }
      const overdue=d.tasks.filter(x=>x.overdue).length
      const usable=d.sites.filter(s=>s.status!=='failed'&&s.points.length)
      const alerts=usable.reduce((sum,s)=>sum+s.points[0].alerts,0)
      const openConflicts=[...d.tasks,...d.findings].some(x=>!dismissed(x.review)&&x.state!=='resolved'&&x.status?.startsWith('潜在'))
      const focus=overdue?t('Confirm an owner and a new review date for overdue work.','请先为逾期事项确认负责人和复核日期。'):
        gaps?t('Complete the missing evidence before drawing conclusions.','请先补齐缺失证据，再作判断。'):
        alerts&&openConflicts?t('Check each apparent conflict against the applicable wording.','逐项核对潜在差异与适用的政策条款。'):
        t('Check the coverage and confirm which actions still need evidence.','核对审计范围，确认哪些事项仍需补充证据。')
      const observed=usable.length>0
      add(body,'p',t('Automated flags before human review · ','人工复核前的自动提示 · ')+(observed?alerts:'—')+'   /   '+t('Overdue tasks · ','逾期任务 · ')+overdue+'     '+focus,'officeNote')
      clientCharts(body,d,trend)
      add(body,'p',t('Each site contributes its latest two saved reviews only when both have adequate policy text and matching app and detection rule versions. Visits may have different dates. Failed attempts leave earlier evidence visible.','各站取最近两份应用和检测规则版本相同且政策正文覆盖充分的归档，检查日期可能不同。访问失败后仍显示此前证据。'))
      add(body,'small',t('Completion counts manually resolved tasks among all saved tasks, including removed projects. A linked retest does not prove resolution.','完成率为所有已保存任务中人工标记解决的比例，含已移除项目。关联复测不能证明整改完成。'))
      add(body,'h2',t('02   Current sites','02   当前网站'))
      if(!d.sites.length)add(body,'p',t('No current sites.','暂无在管网站。'))
      for(const s of d.sites){
        const a=add(body,'article')
        const states={active:'有效',paused:'暂停',expired:'已过期',future:'未生效'}
        add(a,'strong',s.name+'   /   '+t('Authorization · '+s.grant,'授权 · '+states[s.grant]))
        add(a,'small',s.url)
        if(s.status==='failed')add(a,'b',t('Last visit failed','最近访问失败'))
        if(!s.points.length)add(a,'p',t('No archived visit','尚无归档'))
        else{
          const x=s.points[0]
          add(a,'p',new Date(x.started).toLocaleString()+'   ·   '+x.hosts+t(' cross-site hosts',' 个跨站主机')+'   ·   '+x.cookies+' Cookie'+(x.gap?t(' · Limited evidence',' · 证据有限'):''))
          add(a,'small',t('Potential discrepancies, oldest first (up to 8). A dash marks limited evidence or different rules.','潜在差异，最早至最新（最多八次），横线表示证据不足或规则版本不同。')+'  '+s.points.slice().reverse().map(p=>p.gap||p.different_rules?'—':p.alerts).join(' → '))
        }
      }
      add(body,'h2',t('03   Interpretation and sources','03   解读与来源'))
      add(body,'p',t('Review prompts only. Confirm jurisdiction, role, exemptions and personal data before applying any provision. A browser observation cannot establish legality or a transfer.','以下为复核线索。先确认适用范围、角色、例外及是否涉及个人信息。浏览器观测不能判定违法或跨境传输。'))
      for(const [name,url] of [['OAIC · APPs','https://www.oaic.gov.au/privacy/australian-privacy-principles/read-the-australian-privacy-principles'],['EUR-Lex · GDPR','https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng']])add(body,'a',name).href=url
      add(body,'h2',t('04   Evidence and actions','04   证据与整改'),d.tasks.length+d.findings.length?'evidence':'')
      add(body,'small',t('Saved tasks from all visits, followed by untracked items from the latest site reports. R = request, C = cookie, L = policy line. IDs identify archived snapshots.','先列全部归档已保存任务，再列各站最新报告未登记条目。R 为请求，C 为 Cookie，L 为政策行号。编号对应归档快照。'))
      if(!d.tasks.length&&!d.findings.length)add(body,'p',t('No items recorded.','暂无记录。'))
      const ordered=[...d.tasks].sort((a,b)=>Number(b.overdue)-Number(a.overdue)||Number(a.state==='resolved')-Number(b.state==='resolved'))
      const entries=[...ordered,...d.findings]
      for(const [i,x] of entries.entries()){
        const a=add(body,'article'), rule=control(x.topic)
        const state={pending:t('Pending','待处理'),active:t('In progress','处理中'),resolved:t('Resolved','已解决')}[x.state]||t('Untracked','未登记')
        const heading=add(a,'div',null,'entryHeading')
        add(heading,'strong','A'+String(i+1).padStart(2,'0')+'   /   '+x.name+'   /   '+(x.topic==='政策覆盖'?t('Notice coverage','政策覆盖'):label(x.topic)))
        add(heading,'span',x.overdue?state+t(' · Overdue',' · 逾期'):state,'pill'+(x.overdue?' late':x.state==='resolved'?' done':''))
        add(a,'small',[x.url,x.started.slice(0,10),'#'+x.id.slice(0,16),x.key,x.due&&t('Due ','截止 ')+x.due,x.overdue&&t('Overdue','逾期'),x.retest&&t('Retest #','复测 #')+x.retest.slice(0,16)].filter(Boolean).join(' · '))
        if(reviewLine(x.review))add(a,'strong',reviewLine(x.review),'humanVerdict')
        add(a,'p',[x.page,x.status&&label(x.status),x.host,x.refs.join(', '),x.status&&evidenceBasis(x),x.blocked?.length&&t('Blocked by this audit ','本次审计已阻止发送 ')+x.blocked.join(', ')].filter(Boolean).join(' · '))
        if(x.source)add(a,'small',x.source)
        for(const c of x.citations.flatMap(c=>[c,c.exception].filter(Boolean)))add(a,'blockquote','L'+c.line+'  '+c.quote+(c.partial||c.truncated?' …':''))
        add(a,'b',rule.refs)
        if(dismissed(x.review))continue
        const specific=x.status?reviewAction(x):''
        const owner=x.status?reviewPrompt({...x,cookies:x.topic==='Cookie'})[0]:t('Policy owner','政策负责人')
        add(a,'div',t('Suggested team · ','建议责任团队 · ')+owner,'taskRole')
        add(a,'p',t('Next step · ','下一步 · ')+[specific,rule.action].filter(Boolean).join(' '),'action')
      }
      deliverySection(body,rows,[],{},false)
      followUpSheet(body,entries)
      // The review dialog adopts the paper, so retain the print-only stylesheet separately.
      body.printStyles=[...doc.querySelectorAll('style')].map(node=>node.textContent)
      body.printTitle=doc.title
      body.printLang=doc.documentElement.lang
      return body
    }
  }).catch(()=>{
    if(!panel.isConnected)return
    status.textContent=t('Unable to load the client summary.','暂时无法读取客户概览。')
    button.disabled=false
    button.textContent=t('Retry','重新读取')
    button.onclick=()=>projectsAction()
  })
}

// The shortcut moves focus only. Authorization and each visit still require explicit actions.
function focusProject(id,step){
  dashboardFilter='all'
  el('projectSearch').value=''
  el('projectFilter').value='all'
  dashboard()
  filterSites()
  const card=Array.from(el('projectList').children).find(c=>c.dataset.project===id)
  if(!card)return
  const grant=card.querySelector('.governForm')
  if(step==='grant'&&grant)grant.open=true
  const target=step==='grant'?grant?.querySelector('input'):card.querySelector(step==='run'?'.projectTools button':'.latestReport')
  if(target&&!target.disabled){
    target.focus({preventScroll:true})
    target.scrollIntoView({block:'center'})
  }
}
function clientPath(desk,sites,archive){
  const paused=sites.find(s=>!allowed(s))
  const failed=sites.find(s=>allowed(s)&&s.status==='failed')
  const ready=failed||sites.find(s=>allowed(s)&&!s.visits.length)
  const open=archive.flatMap(a=>a.tasks.map(task=>({a,task})))
  const due=open.sort((a,b)=>(a.task.due||'9999-12-31').localeCompare(b.task.due||'9999-12-31'))[0]
  const issue=sites.find(s=>s.visits.length&&(s.gap||s.alerts))
  let stage=4
  if(due?.task.overdue||due?.task.today)stage=3
  else if(ready)stage=2
  else if(paused)stage=1
  else if(due)stage=3
  else if(issue)stage=2
  else if(!sites.length&&!archive.length)stage=0
  const path=add(desk,'div',null,'clientPath')
  const steps=add(path,'ol')
  const stages=[t('Website','网站'),t('Authorization','授权'),t('Review','审计'),t('Remediation','整改'),t('Report','报告')]
  stages.forEach((label,i)=>{
    const step=add(steps,'li',label)
    if(i===stage)step.setAttribute('aria-current','step')
  })
  const action=add(path,'button',[
    t('Add first website','添加首个网站'),
    t('Review authorization','核对授权'),
    failed?t('Review site settings','检查网站设置'):ready?t('Go to first check','前往首次检查'):t('Check findings','核对发现'),
    t('Open saved task','打开整改任务'),
    t('Review evidence','查看归档证据')
  ][stage])
  action.id='nextReview'
  const target=stage===1?paused:stage===2?ready:null
  if(target)add(path,'small',target.name+' · '+target.url)
  else if(stage===3)add(path,'small',[due.a.name,due.task.owner,due.task.due].filter(Boolean).join(' · '))
  action.onclick=()=>{
    if(!stage){el('projectUrl').focus();return}
    if(target){focusProject(target.id,stage===1?'grant':'run');return}
    if(due){openVisit(due.a,due.task.task);return}
    if(issue){openVisit(issue.visits[0]);return}
    const log=desk.querySelector('.archiveLog')
    log.open=true
    log.querySelector('button')?.focus()
  }
}

// The queue orders follow-up work, not legal risk. Count each client once per filter.
let clientFilter='all', clientQuery='', clientLimit=8
function clientWork(client,sites,reminders,status){
  const tasks=client.archive.flatMap(a=>a.tasks)
  const late=tasks.filter(x=>x.overdue).length
  const replies=reminders.filter(x=>x.overdue).length
  const today=[...tasks,...reminders].filter(x=>x.today).length
  const failed=sites.filter(s=>s.status==='failed').length
  const grants=sites.filter(s=>!allowed(s)).length
  const evidence=sites.filter(s=>s.status!=='failed'&&s.visits.length&&(s.gap||s.alerts)).length
  const missing=reminders.reduce((n,x)=>n+(x.missing||0),0)
  const reasons=[
    late&&t(late+(late===1?' overdue task':' overdue tasks'),late+' 项整改逾期'),
    replies&&t(replies+(replies===1?' overdue follow-up':' overdue follow-ups'),replies+' 项跟进逾期'),
    today&&t(today+' due today',today+' 项今天到期'),
    failed&&t(failed+(failed===1?' failed check':' failed checks'),failed+' 站检查失败'),
    grants&&t(grants+(grants===1?' grant to check':' grants to check'),grants+' 站需核对授权'),
    missing&&t(missing+(missing===1?' missing document':' missing documents'),missing+' 份材料待补'),
    evidence&&t(evidence+(evidence===1?' site to verify':' sites to verify'),evidence+' 站需核实证据'),
    status==='changed'&&t('Review updated records','复核交付后的变化'),
    status==='unknown'&&t('Check delivery status','核对交付记录')
  ]
  const priority=reasons.findIndex(Boolean)
  const pending=status==='pending'
  const next=tasks.length?t(tasks.length+(tasks.length===1?' open task':' open tasks'),tasks.length+' 项整改未完成'):
    reminders.length?t('Follow up with client','跟进客户回复'):
    sites.some(s=>!s.visits.length)?t('First review pending','等待首次审计'):
    pending?t('Review before sharing','交付前复核报告'):
    !sites.length?t('No current sites','暂无在管网站'):t('No priority items','暂无优先事项')
  return {client,status,late,pending,priority:priority>=0,sites:sites.length,
    rank:priority>=0?priority:pending?10:tasks.length||reminders.length?11:12,
    reason:reasons.filter(Boolean).slice(0,2).join(' · ')||next}
}

function showClient(id){
  if(batchActive||projectLoading)return
  guidedReview.leave()
  selectClient(id)
  projectView()
  el('projectTitle').focus({preventScroll:true})
  window.scrollTo(0,0)
}

async function clientBoard(desk,clients){
  const board=add(desk,'section',null,'clientBoard')
  board.setAttribute('aria-label',t('Client priorities','客户处理顺序'))
  const notice=add(board,'small',t('Checking local records…','正在核对本地记录…'))
  notice.setAttribute('role','status')
  const data=projectData
  let states={}
  try{states=await projectAPI('/clients/delivery-status')}catch{}
  if(!board.isConnected||data!==projectData)return
  const grouped=new Map(clients.map(c=>[c.id,{sites:[],reminders:[]}]))
  for(const site of data.sites)grouped.get(site.grant?.client)?.sites.push(site)
  for(const reminder of data.reminders||[])grouped.get(reminder.client)?.reminders.push(reminder)
  const entries=clients.map(c=>{
    const group=grouped.get(c.id)
    return clientWork(c,group.sites,group.reminders,states[c.id]||'unknown')
  })
  entries.sort((a,b)=>a.rank-b.rank||b.late-a.late||a.client.name.localeCompare(b.client.name,document.documentElement.lang))
  const unknown=entries.some(r=>r.status==='unknown')
  if(unknown){
    notice.textContent=t('Some delivery records are unavailable. Counts may be incomplete.','部分交付记录暂时无法读取，统计可能不完整。')
    add(board,'button',t('Retry','重新读取')).onclick=()=>projectsAction()
  }else notice.remove()
  const filters=add(board,'div',null,'clientFilters')
  const buttons=[]
  for(const [key,title] of [['all',t('All clients','全部客户')],['priority',t('Priority','优先处理')],
      ['late',t('Overdue tasks','整改逾期')],['pending',t('Awaiting confirmation','交付待确认')],['changed',t('Changed since delivery','交付后有变化')]]){
    const count=entries.filter(r=>matches(r,key)).length
    const b=add(filters,'button')
    b.dataset.filter=key
    add(b,'span',title)
    add(b,'strong',unknown&&['pending','changed'].includes(key)&&!count?'—':count)
    b.onclick=()=>{clientFilter=key;draw()}
    buttons.push(b)
  }
  function matches(row,key){return key==='all'||(key==='changed'?row.status==='changed':!!row[key])}
  const tools=add(board,'div',null,'clientSearch')
  const search=add(tools,'input')
  search.type='search'
  search.placeholder=t('Find a client','搜索客户名称')
  search.setAttribute('aria-label',search.placeholder)
  search.value=clientQuery
  const total=add(tools,'small')
  total.setAttribute('role','status')
  const list=add(board,'div',null,'clientRows')
  const labels={empty:t('No report data','暂无报告资料'),pending:t('Delivery unconfirmed','交付待确认'),
    confirmed:t('Confirmed','已确认交付'),changed:t('Changed since delivery','交付后有变化'),unknown:t('Status unavailable','交付状态未知')}
  function draw(reset=true){
    if(reset)clientLimit=8
    for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.filter===clientFilter))
    list.replaceChildren()
    const visible=entries.filter(r=>matches(r,clientFilter)&&r.client.name.toLowerCase().includes(clientQuery.trim().toLowerCase()))
    total.textContent=t(visible.length+(visible.length===1?' client':' clients')+' · Priority first',visible.length+' 家客户 · 优先事项在前')
    for(const r of visible.slice(0,clientLimit)){
      const button=add(list,'button',null,'clientLine')
      button.disabled=batchActive
      button.dataset.status=r.status
      const name=add(button,'span')
      add(name,'strong',r.client.name)
      add(name,'small',t(r.sites+(r.sites===1?' site':' sites'),r.sites+' 个网站'))
      add(button,'span',r.reason,r.late?'clientLate':'clientReason')
      add(button,'span',labels[r.status],'clientBadge')
      add(button,'b','→').setAttribute('aria-hidden','true')
      button.onclick=()=>showClient(r.client.id)
    }
    if(!visible.length){
      add(list,'p',unknown&&['pending','changed'].includes(clientFilter)?t('Retry to verify delivery records.','请重新读取，核实交付状态。'):t('No clients match these filters.','没有符合当前条件的客户。'))
      add(list,'button',t('Show all clients','显示全部客户')).onclick=()=>{
        search.value=clientQuery='';clientFilter='all';draw();search.focus()
      }
    }
    if(visible.length>clientLimit){
      const more=add(list,'button',t('Show more clients','显示更多客户'))
      more.onclick=()=>{const start=clientLimit;clientLimit+=8;draw(false);list.children[start].focus()}
    }
  }
  search.oninput=()=>{clientQuery=search.value;draw()}
  draw(false)
}

function clientDesk(){
  const desk=el('clientDesk'), clients=projectData.clients||[]
  desk.replaceChildren()
  const row=add(desk,'div',null,'deskRow')
  add(row,'strong',t('Client workspace','客户治理工作台'))
  const select=add(row,'select')
  select.id='clientSelect'
  select.setAttribute('aria-label',t('Client','客户'))
  select.add(new Option(clients.length?t('All clients','全部客户'):t('All projects','全部项目'),''))
  for(const c of clients)select.add(new Option(c.name,c.id))
  select.value=activeClient
  if(clients.length)remediationButton(row,activeClient)
  select.disabled=batchActive
  select.onchange=()=>{guidedReview.leave();selectClient(select.value);projectView()}
  const client=clients.find(c=>c.id===activeClient)
  if(client){
    el('projectTitle').textContent=client.name
    el('projectHelp').textContent=t('Findings exclude failed checks. Tasks include archived projects.','网站统计不含失败检查的旧发现，整改任务包含历史归档。')
    row.firstElementChild.textContent=t('Client overview','客户概览')
    const back=add(row,'button',t('← All clients','← 全部客户'),'clientListBack')
    back.disabled=batchActive
    back.onclick=()=>showClient('')
  }
  for(const c of client?[null,client]:[null]){
    const form=deskForm(desk,c?t('Edit profile','编辑档案'):t('New client','新建客户'))
    const name=deskField(form,t('Client name','客户名称'),c?.name,100)
    const contact=deskField(form,t('Contact (optional)','联系人（选填）'),c?.contact,160)
    const notes=deskField(form,t('Notes (optional)','备注（选填）'),c?.notes,500)
    contact.required=notes.required=false
    add(form,'button',t('Save client','保存客户')).disabled=batchActive
    form.onsubmit=e=>{
      e.preventDefault()
      if(batchActive||!name.value.trim())return
      projectsAction(async()=>{
        const saved=await projectAPI(c?'/clients/'+c.id:'/clients',c?'PUT':'POST',
          {name:name.value,contact:contact.value,notes:notes.value})
        if(!c)guidedReview.linkedClient(saved.id)
        selectClient(saved.id)
      }).then(()=>{
        if(!c&&!el('projectNotice').textContent)el('projectUrl').focus()
      })
    }
  }
  if(!client){
    if(clients.length){
      el('projectHelp').textContent=t('Counts are clients and may overlap. Delivery requires manual confirmation.','按客户数统计，同一客户可出现在多组。交付状态由人工确认。')
      clientBoard(desk,clients)
    }
    add(desk,'small',t('Select a client before adding a site to require authorization. New projects here are independent.','请先选择客户，再添加需授权的网站。当前视图新增的项目为独立项目。'))
    return
  }
  const sites=projectData.sites.filter(inClient), archive=client.archive
  if(!sites.length&&!archive.length){
    const profile=desk.querySelectorAll('.governForm')[1]
    add(profile,'button',t('Remove empty profile','删除空档案')).onclick=()=>{
      if(confirm(t('Remove this empty client profile?','确认删除该空客户档案？')))
        projectsAction(async()=>{await projectAPI('/clients/'+client.id,'DELETE');selectClient('')})
    }
  }
  if(client.contact||client.notes)add(desk,'p',[client.contact,client.notes].filter(Boolean).join(' · '))
  clientPath(desk,sites,archive)
  el('projectAdd').textContent=t('Add site','添加网站')
  if(!archive.length && !sites.some(s=>s.last||s.status==='failed')){
    add(desk,'small',sites.some(allowed)?t('Authorization active. Start the first review when ready.','授权已生效，准备好后即可开始首次审计。'):sites.length?
      t('Save the authorization and enable checks before the first visit. You choose when to run it.','请先保存授权并启用检查，再手动开始首次审计。'):
      t('Paste the approved website URL below. You can name it or use the domain. Adding a site does not start a visit.','在下方粘贴获授权的网址即可，网站名称可留空。添加后不会自动访问。'))
    return
  }
  portfolioView(desk,client)
  const tasks=archive.flatMap(a=>a.tasks.map(task=>({...task,visit:a})))
  if(tasks.length){
    const work=add(desk,'details')
    add(work,'summary',t('Open tasks by due date','待处理任务 · 按期限排序')+' · '+tasks.length)
    for(const x of tasks.sort((a,b)=>(a.due||'9999-12-31').localeCompare(b.due||'9999-12-31','en',{numeric:true})||0)){
      const item=add(work,'div',null,'deskEntry')
      const topic=x.topic==='coverage'?t('Policy coverage','政策完整性'):
        x.topic==='wording'?t('Policy versions','政策版本'):x.topic?label(x.topic):t('Task','整改任务')
      add(item,'button',[x.visit.name,new Date(x.visit.started).toLocaleDateString(),topic].join(' · ')+' ↗').onclick=()=>openVisit(x.visit,x.task)
      add(item,'span',(x.owner||t('Unassigned','待分配'))+' · '+(x.due||t('No deadline','未设期限')))
      if(x.overdue)add(item,'b',t('Overdue','已逾期'),'attentionTag')
      add(item,'small',x.linked?t('Retest linked','已关联复测'):t('No linked retest','未关联复测'))
    }
  }
  const log=add(desk,'details',null,'archiveLog')
  add(log,'summary',t('Evidence archive','审计证据归档')+' · '+archive.length)
  for(const a of archive){
    const entry=add(log,'div',null,'deskEntry')
    add(entry,'button',a.name+' ↗').onclick=()=>openVisit(a)
    add(entry,'span',new Date(a.started).toLocaleString()+' · '+a.url)
    add(entry,'small',a.tracked+t(' tracked · ',' 项已跟进 · ')+a.overdue+t(' overdue · ',' 项逾期 · ')+a.linked+t(' linked retests',' 项关联复测'))
  }
  add(desk,'small',t('New sites start paused. Record authorization for each entry URL below.','新增网站默认暂停。请在下方逐一登记入口网址授权。'))
}
function renderGrant(card,site){
  const g=site.grant
  if(!g)return
  const name=projectData.clients.find(c=>c.id===g.client)?.name
  const state={paused:t('Paused','已暂停'),future:t('Upcoming','未生效'),expired:t('Expired','已过期'),active:t('Active','有效')}[g.state]
  const form=deskForm(card,[name,t('Authorization','授权'),state,g.end].filter(Boolean).join(' · '))
  add(form,'small',t('Approved entry URL only · ','仅限已登记入口 · ')+site.url)
  const ref=deskField(form,t('Approval reference','授权凭据编号'),g.reference,120)
  const start=deskField(form,t('Valid from','生效日期'),g.start,0)
  const end=deskField(form,t('Through (inclusive)','截止日期（含当日）'),g.end,0)
  const enabled=add(add(form,'label',t('Enable checks','启用检查')),'input')
  enabled.type='checkbox'
  enabled.checked=g.enabled
  add(form,'button',t('Save authorization','保存授权'))
  form.onsubmit=e=>{
    e.preventDefault()
    if(start.value>end.value||!ref.value.trim()){
      el('projectNotice').textContent=accessMessage('invalid_grant')
      return
    }
    projectsAction(async()=>{
      const saved=await projectAPI('/'+site.id+'/grant','PUT',
        {client:g.client,reference:ref.value,start:start.value,end:end.value,enabled:enabled.checked})
      if(saved.state==='active')return ()=>{if(!guidedReview.authorized(site.id))focusProject(site.id,'run')}
    })
  }
}

function projectView(){
  dashboard()
  el('projectTitle').textContent=el('projects').open?t('Clients & projects','客户与项目'):t('Projects & Cookie history','网站项目与 Cookie 历史')
  el('projectHelp').textContent=t('Only add authorized public URLs. Paths and full reports are saved locally. Checks never click banners. Schedules run while the local server is on. One catch-up per overdue project.','仅添加获授权的公开网址。网址、路径及完整报告保存在本机。检查不点击弹窗。定期任务仅在本地服务运行时执行，逾期项目各补查一次。')
  el('projectName').placeholder=t('Name (defaults to domain)','名称（选填，默认使用域名）')
  el('projectName').setAttribute('aria-label',el('projectName').placeholder)
  el('projectUrl').setAttribute('aria-label',t('Project URL','项目网址'))
  el('projectAdd').textContent=t('Add project','添加项目')
  el('projectRefresh').textContent=t('Refresh','刷新')
  const list=el('projectList')
  if(!el('projects').open)return
  clientDesk()
  const expandedSites=new Set([...list.querySelectorAll('details[open]')].map(d=>d.dataset.site))
  list.replaceChildren()
  const date=n=>new Date(n*1000).toLocaleString()
  for(const site of projectData.sites){
    const card=add(list,'article',null,'projectCard')
    const heading=add(card,'div',null,'projectHeading')
    card.dataset.project=site.id
    const pick=add(heading,'input')
    pick.type='checkbox'
    pick.className='pickSite'
    pick.checked=allowed(site)&&pickedSites.has(site.id)
    pick.setAttribute('aria-label',t('Select ','选择 ')+site.name)
    pick.onchange=()=>{if(pick.checked)pickedSites.add(site.id);else pickedSites.delete(site.id);batchView()}
    add(heading,'h3',site.name)
    if(site.status==='failed')add(heading,'span',t('Check failed','检查失败'),'attentionTag')
    if(site.changed)add(heading,'span',t('Changed','有变化'),'changedTag')
    if(site.pending)add(heading,'span',site.pending+t(' to review',' 项待核查'),'attentionTag')
    add(card,'small',site.url)
    const advice=projectAdvice(site)
    if(advice)add(card,'p',advice,'siteAdvice')
    const line=add(card,'div',null,'projectTools')
    const run=add(line,'button',t('Check now & save','立即检查并保存'))
    renderGrant(card,site)
    run.disabled=pick.disabled=!allowed(site)
    run.onclick=()=>projectsAction(async()=>{
      await projectAPI('/'+site.id+'/run','POST')
      if(site.grant)return ()=>focusProject(site.id,'report')
    })
    if(site.grant&&allowed(site)){
      const guided=add(line,'button',t('Choose checklists','选择本次核查清单'),'chooseScope')
      guided.onclick=()=>guidedReview.forSite(site)
    }
    const select=add(line,'select')
    select.setAttribute('aria-label',t('Check frequency','检查频率')+' · '+site.name)
    for(const [n,title] of [[0,t('Manual','手动')],[1,t('Daily','每天')],[7,t('Weekly','每周')],[30,t('Every 30 days','每 30 天')]])
      select.add(new Option(title,n,false,site.days===n))
    select.onchange=()=>projectsAction(()=>projectAPI('/'+site.id,'PUT',{days:Number(select.value)}))
    const remove=add(line,'button',t('Remove project','移除项目'))
    remove.onclick=()=>{
      if(confirm(t('Stop monitoring and remove this project? Saved reports stay in Local history.','停止监测并移除该项目？已保存的报告保留在本地历史中。')))
        projectsAction(()=>projectAPI('/'+site.id,'DELETE'))
    }
    if(site.due)add(card,'p',t('Next check · ','下次检查 · ')+date(site.due))
    if(site.last)add(card,'p',(site.status==='failed'?t('Last attempt failed · ','最近检查失败 · '):t('Last check · ','最近检查 · '))+date(site.last),site.status==='failed'?'alert':'')
    const [latest,previous]=site.visits
    if(previous){
      const summary=add(card,'p',t('Comparing…','正在对比…'))
      if(latest.host!==previous.host)summary.textContent=t('Final host changed. Compare manually.','最终主机不同，请人工核对。')
      else archiveRequest('/'+previous.id+'/compare/'+latest.id).then(r=>r.json()).then(d=>{
        const counts=g=>' +'+g.added.length+' / −'+g.absent.length
        summary.textContent=t('Latest two successful visits · Hosts','最近两次成功观测 · 主机')+counts(d.hosts)+' · Cookie'+counts(d.cookies)+' · '+
          (!d.available?t('Policy unavailable','政策不可比'):d.count?t('Changed lines ','变动行数 ')+d.count:t('Policy text matches','政策文本一致'))+
          (d.partial?t(' · Partial',' · 部分正文'):'')+(d.sources[0]!==d.sources[1]?t(' · Source changed',' · 来源变化'):'')
      }).catch(()=>summary.textContent=t('Refresh to retry comparison','刷新重试对比'))
      if(latest.host===previous.host)add(card,'button',t('View changes','查看变化')).onclick=()=>historyAction(async()=>{
        await refreshHistory()
        checked=[previous.id,latest.id]
        difference=await (await archiveRequest('/'+previous.id+'/compare/'+latest.id)).json()
        el('archive').open=true
      })
    }else add(card,'p',latest?t('Baseline saved. Check again to compare.','已保存基线，再检查一次即可对比。'):t('No baseline yet.','尚无基线。'))
    if(latest){
      const log=add(card,'details')
      log.dataset.site=site.id
      log.open=expandedSites.has(site.id)
      add(log,'summary',t('Saved visits','历史观测')+' · '+site.visits.length)
      const latestButton=add(heading,'button',t('Latest report ↗','最新报告 ↗'),'latestReport')
      latestButton.onclick=()=>openVisit(latest)
      for(const visit of site.visits)add(log,'button',new Date(visit.started).toLocaleString()).onclick=()=>openVisit(visit)
      trend(card,site,openVisit)
    }
  }
  filterSites()
  const pairs=el('savedChoices')
  pairs.hidden=!!activeClient
  pairs.replaceChildren()
  add(pairs,'h3',t('Saved Cookie comparisons','已保存的 Cookie 对比')+' · '+projectData.choices.length)
  for(const item of projectData.choices){
    const row=add(pairs,'div',null,'projectTools')
    add(row,'span',item.host+' · '+new Date(item.started).toLocaleString())
    add(row,'button',t('Reopen','重新查看')).onclick=()=>projectsAction(async()=>{
      openedPair={id:item.id,runs:await projectAPI('/choices/'+item.id)}
    })
    add(row,'button',t('Delete','删除')).onclick=()=>{
      if(confirm(t('Permanently delete this comparison?','永久删除此对比记录？')))projectsAction(async()=>{
        await projectAPI('/choices/'+item.id,'DELETE')
        if(openedPair?.id===item.id)openedPair=null
      })
    }
  }
  el('choiceHistory').replaceChildren()
  if(openedPair && !projectData.choices.some(x=>x.id===openedPair.id))openedPair=null
  if(openedPair)combinedReport(el('choiceHistory'),openedPair.runs)
}
el('projects').ontoggle=()=>{
  dashboard()
  if(!el('projects').open){
    homeTarget=null
    guidedReview.leave()
    el('projectTitle').textContent=t('Projects & Cookie history','网站项目与 Cookie 历史')
  }
  if(el('projects').open){
    window.scrollTo(0,0)
    el('projectTitle').textContent=t('Clients & projects','客户与项目')
    projectsAction().then(()=>{guidedReview.focusClient();continueFromHome()})
  }
}
el('projectRefresh').onclick=()=>projectsAction()
// Refresh visible results only. The server owns scheduling, including when this tab is closed.
setInterval(async()=>{
  if(document.hidden || el('remediationCenter') || document.querySelector('.governForm[open]') || projectLoading || (!projectData.reminders?.length&&!projectData.sites.some(s=>s.days||s.grant)))return
  const previous=projectData
  try{
    const next=await projectAPI()
    if(projectLoading || previous!==projectData || JSON.stringify(previous)===JSON.stringify(next))return
    projectData=next
    projectView()
  }catch(e){el('projectNotice').textContent=projectError(e)}
},30000)
el('projectForm').onsubmit=e=>{
  e.preventDefault()
  projectsAction(async()=>{
    const url=el('projectUrl').value.trim()
    let name=el('projectName').value.trim()
    if(!name){
      try{name=new URL(url).hostname.slice(0,80)}catch{throw Error('422')}
    }
    const saved=await projectAPI('','POST',{name,url,client:activeClient||null})
    if(activeClient)guidedReview.linkedSite(activeClient,saved.id)
    dashboardFilter='all'
    el('projectSearch').value=''
    el('projectForm').reset()
    return activeClient?()=>focusProject(saved.id,'grant'):null
  })
}

let evidenceImages={}
function renderPages(d,anchor){
  if(!d.pages&&!d.screenshot&&!d.page_scope)return
  const title=t('Page evidence','逐页证据')
  const panel=block(title,null,'pageEvidence')
  const visited=[d,...(d.pages||[]).map(x=>x.report)].filter(Boolean)
  const withText=visited.filter(page=>page.policy?.text).length
  if(!d.pages) explain(panel,withText?t('Policy text was retrieved. Check that the source applies to this page and region.','已取得政策正文。请核对政策来源是否适用于当前页面和地区。'):t('No policy text was retrieved. Verify the source before comparing this visit with the policy.','本页未取得政策正文，请先核实政策来源再进行对照。'))
  else explain(panel,t(`Policy text was available for ${withText} of ${visited.length} page reports. Check individual pages for differences in scope.`,`共生成 ${visited.length} 份页面报告，其中 ${withText} 份取得政策正文。请逐页核对适用范围是否一致。`))
  anchor(panel,'pageEvidence',title)
  if(d.pages)add(panel,'p',t('Independent visits. The summary and client PDF cover all visited pages. Check language and scope before interpreting text differences.','各页独立访问。摘要、任务及客户 PDF 覆盖所有已访问页面。文字差异需结合语言和适用范围核实。'))
  if(d.pages||d.screenshot){
    const grid=add(panel,'div',null,'pageGrid')
    for(const [i,item] of [{report:d,path:t('Main page','主页面')},...(d.pages||[])].entries()){
      const card=add(grid,'article'), page=item.report
      add(card,'h3',item.path)
      if(i&&(!page||page.comparison.coverage!=='extracted')){
        card.classList.add('coverageGap')
        if(!el('firstGap'))card.id='firstGap'
        add(card,'strong',page?t('Check the full policy for this page','请核实本页适用的完整政策'):t('Page not checked','此页未完成检查'))
      }
      if(!page){add(card,'p',accessMessage(item.error)||t('Unavailable or redirected outside scope','无法访问或跳转超出范围'));continue}
      const c=item.consistency
      if(c){
        add(card,'strong',({same:t('Same text','正文相同'),different:t('Text differs','正文有差异'),unknown:t('Insufficient text','正文证据不足')})[c.wording])
        if(c.same_source!=null)add(card,'span',c.same_source?t(' · Same source',' · 同一来源'):t(' · Different source',' · 来源不同'))
        if(c.samples) c.samples.forEach((s,n)=>add(card,'p',(n?t('Here · ','本页 · '):t('Main · ','主页 · '))+s))
      }
      add(card,'p',page.policy.source||t('No policy source recovered','未取得政策来源'))
      const hosts=page.services.hosts
      add(card,'b',hosts.length+t(' cross-site hosts',' 个跨站主机')+' · '+page.cookies.length+' Cookie')
      const list=add(card,'details')
      add(list,'summary',t('Inspect observations','查看观测明细'))
      for(const h of hosts)add(list,'p',h.host+' × '+h.count+' · '+(h.service||t('Unknown','未识别'))+(h.endpoint_role?' / '+h.endpoint_role:''))
      for(const x of page.cookies)add(list,'p',x.name+' @ '+x.domain+' · '+purposeLabel(x.purpose_hint))
      const hash=page.screenshot?.sha256
      if(hash){
        add(card,'small','SHA-256 · '+hash)
        if(evidenceImages[hash]){
          const box=add(card,'div',null,'transient')
          const img=add(box,'img')
          img.alt=item.path
          img.src='data:image/jpeg;base64,'+evidenceImages[hash]
          const link=add(box,'a',t('Save JPEG','保存 JPEG'))
          link.href=img.src
          link.download='evidence-'+i+'-'+hash.slice(0,12)+'.jpg'
        }
      }else if(page.screenshot)add(card,'p',t('Capture unavailable','截图失败'))
    }
    if(Object.keys(evidenceImages).length)add(panel,'button',t('Discard all images','丢弃全部截图')).onclick=()=>{
      evidenceImages={}
      panel.querySelectorAll('.transient').forEach(x=>x.remove())
      render()
    }
  }
  if(!storedId){add(panel,'p',t('Save locally to view trends for this page set.','保存到本机后可查看这组页面的历史趋势。'));return}
  const btn=add(panel,'button',t('Show saved trends','查看已保存的趋势'))
  btn.onclick=async()=>{
    btn.disabled=true
    try{
      const rows=await (await archiveRequest('/'+storedId+'/trend')).json()
      btn.remove()
      add(panel,'p',t('Up to 8 matching visits from 80 recent site records. Counts are unique across pages. Policy changes show changed / comparable pages.','从本站最近 80 条记录中选取最多 8 次同范围访问。各项跨页去重，政策变化按变化页数 / 可比较页数显示。'))
      const table=add(add(panel,'div',null,'trendScroll'),'table')
      const header=add(table,'tr')
      for(const s of [t('Local time','本地时间'),t('Pages','页面'),t('Hosts','跨站主机'),'Cookie',t('Services','服务'),t('Policy Δ','政策变化')])add(header,'th',s)
      for(const row of rows){
        const tr=add(table,'tr')
        add(tr,'td',new Date(row.start).toLocaleString())
        add(tr,'td',row.completed+'/'+row.total)
        for(const key of ['hosts','cookies','services']){
          const cell=add(tr,'td',row[key]??'—')
          if(row[key])add(cell,'div',null,'trendBar').style.width=100*row[key]/Math.max(...rows.map(r=>r[key]||0))+'%'
        }
        add(tr,'td',row.compared?row.changed+'/'+row.compared:'—')
      }
    }catch{btn.disabled=false;btn.textContent=t('Retry trends','重试趋势')}
  }
}
function installReport(raw,token,id='',images={}){
  evidenceImages=images
  const data=JSON.parse(raw)
  el('clientPaper')?.remove()
  openGuides.clear()
  evidenceOpen=false
  current=data
  noticeToken=''
  rawReport=raw
  signature=token
  storedId=id
  resetAI()
  if(download) URL.revokeObjectURL(download)
  editing=false
  reportPdf=data.mode==='pdf'
  expanded.clear()
  activeFilter='all'
  download=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
}
async function historyAction(task){
  if(loadingHistory||busy)return
  loadingHistory=true
  el('savedList').disabled=true
  el('savedList').setAttribute('aria-busy','true')
  if(el('saveLocal'))el('saveLocal').disabled=true
  el('notice').textContent=t('Loading…','处理中…')
  try{
    const message=await task()
    el('notice').textContent=message||''
  }catch(e){
    el('notice').textContent=e.message==='409'?t('Report changed or server restarted. Download JSON to keep a copy.','报告已变更或服务已重启，请下载 JSON 留存。'):
      t('History unavailable. Refresh the list and retry.','记录不可用，请刷新列表后重试。')
  }finally{
    loadingHistory=false
    el('savedList').disabled=false
    el('savedList').setAttribute('aria-busy','false')
    if(el('saveLocal'))el('saveLocal').disabled=busy||!!storedId
    archiveView()
  }
}
async function refreshHistory(){
  snapshots=await (await archiveRequest()).json()
  checked=checked.filter(id=>snapshots.some(s=>s.id===id))
  if(checked.length!==2)difference=null
}
el('archive').ontoggle=()=>{
  if(el('archive').open&&!loadingHistory)historyAction(refreshHistory)
}
async function saveCurrent(resume=false){
  let prompt=t('Save this report, including the policy text, on this computer?', '将这份报告和政策正文保存到本机？')
  if(Object.keys(evidenceImages).length)prompt+='\n\n'+t(
    'Saved reports exclude screenshot images. To keep them, cancel and save the JPEG files before leaving.',
    '本地报告不保存截图。如需保留，请先取消，在页面证据中保存 JPEG，再离开报告。')
  if(!confirm(prompt))return false
  if(resume!==true)el('archive').open=true
  await historyAction(async()=>{
    const report=current
    const r=await archiveRequest('',{method:'POST',headers:{'X-Review':signature,'Content-Type':'application/json'},body:rawReport})
    const {id}=await r.json()
    if(current===report){
      storedId=id
      render()
      if(resume!==true)el('archive').scrollIntoView({block:'start'})
    }
    await refreshHistory()
    historyQuery=''
    historyFilter='all'
    checked=[id]
    difference=null
    archiveView()
    return t('Saved. Select an earlier review to compare.','已保存。可勾选另一份记录进行对比。')
  })
}
function archiveView(){
  el('archiveTitle').textContent=t('Local history & changes','本地历史与变化对比')
  el('storage').textContent=t('Select two visits to the same host within one project or two versions of one PDF. Policy updates are not new visits.','可对比同一项目下同一网站的两次访问，或同一 PDF 的两个版本。政策补充版不算新访问。')
  const list=el('savedList')
  list.replaceChildren()
  const selectedRows=snapshots.filter(s=>checked.includes(s.id))
  const format=s=>new Date(s.started).toLocaleString(en?'en-US':'zh-CN')
  const searchBox=add(list,'div',null,'historySearch')
  const query=add(searchBox,'input')
  query.type='search'
  query.id='historyQuery'
  query.autocomplete='off'
  query.placeholder=t('Client, site, date or report ID','客户、网站、日期或报告编号')
  query.setAttribute('aria-label',query.placeholder)
  query.value=historyQuery
  const filter=add(searchBox,'select')
  filter.id='historyFilter'
  filter.setAttribute('aria-label',t('Filter reports','筛选报告'))
  for(const [value,label] of [['all',t('All reports','全部报告')],['open',t('Open tracked tasks','有未解决的已登记任务')],['web',t('Website visits','网站检查')],['doc',t('Policy or PDF','政策或 PDF')],['demo',t('Examples','示例')]]){
    add(filter,'option',label).value=value
  }
  filter.value=historyFilter
  const reset=add(searchBox,'button',t('Reset filters','清除筛选'))
  const matches=add(list,'small')
  matches.id='historyMatches'
  matches.setAttribute('role','status')
  const names=new Map(), projects=new Map()
  // A site's current authorization may differ from the archived visit's client.
  for(const site of projectData.sites||[]){
    for(const visit of site.visits)names.set(visit.id,site.name)
  }
  for(const client of projectData.clients||[]){
    for(const visit of client.archive||[]){
      names.set(visit.id,[client.name,visit.name].filter(Boolean).join(' · '))
      projects.set(visit.id,visit.project)
    }
  }
  const rows=[]
  const toolbar=add(list,'div',null,'archiveBar')
  const compare=add(toolbar,'button',t('Compare','对比')+' ('+checked.length+'/2)')
  compare.id='compareSaved'
  compare.disabled=busy||checked.length!==2
  compare.onclick=()=>historyAction(async()=>{
    difference=await (await archiveRequest('/'+checked[0]+'/compare/'+checked[1])).json()
    return ''
  })
  add(toolbar,'button',t('Refresh list','刷新列表')).onclick=()=>historyAction(refreshHistory)
  if(checked.length){
    add(toolbar,'button',t('Clear selection','取消勾选')).onclick=()=>{
      checked=[]
      difference=null
      archiveView()
      el('historyQuery').focus()
    }
  }
  const entries=add(list,'div',null,'entries')
  if(!snapshots.length) add(entries,'p',t('No saved reviews yet. Save a report to start.','暂无历史记录。可在报告中点击「保存到本机」。'))
  for(const s of snapshots){
    const row=add(entries,'div',null,'savedRow')
    const title=add(row,'label')
    const check=add(title,'input')
    check.type='checkbox'
    check.checked=checked.includes(s.id)
    const first=selectedRows[0]
    check.disabled=busy||s.kind==='revision'||(!check.checked && (checked.length>=2||!!first&&(s.kind!==first.kind||s.host!==first.host||projects.get(s.id)!==projects.get(first.id))))
    check.onchange=()=>{
      checked=check.checked?[...checked,s.id]:checked.filter(k=>k!==s.id)
      difference=null
      el('notice').textContent=''
      archiveView()
    }
    const desc=add(title,'span',(s.kind==='revision'?t('Policy update · ','政策补充版 · '):s.kind==='notice'?t('Policy only · ','仅政策 · '):s.kind==='assisted'?t('Assisted · ','人工辅助 · '):s.kind==='demo'?t('Demo · ','示例 · '):'')+(s.host||'PDF')+' · '+format(s))
    if(names.get(s.id))add(desc,'small',' · '+names.get(s.id))
    add(desc,'small',' #'+s.id.slice(0,7))
    const local=new Date(s.started)
    const date=[local.getFullYear(),String(local.getMonth()+1).padStart(2,'0'),String(local.getDate()).padStart(2,'0')].join('-')
    rows.push({row,s,text:[desc.textContent,date,s.id].join(' ').toLowerCase()})
    if(s.tracked)add(desc,'small',t(' · Tracked '+s.tracked+' · Resolved '+s.resolved,' · 已跟踪 '+s.tracked+' 项 · 已解决 '+s.resolved+' 项'))
    const open=add(row,'button',t('Open','打开'),'reopen')
    open.disabled=busy
    open.onclick=()=>historyAction(async()=>{
      if(current&&!storedId&&!confirm(t('Replace the unsaved report in this tab?','替换当前未保存的报告？')))return
      const r=await archiveRequest('/'+s.id)
      if(busy)return
      installReport(await r.text(),r.headers.get('X-Review'),s.id)
      switchMode(reportPdf)
      el('projects').open=false
      el('archive').open=false
      goTop()
    })
    add(row,'button',t('Delete','删除'),'remove').onclick=()=>historyAction(async()=>{
      if(!confirm(t('Delete this report, task notes, replies and files? Linked retests will be detached.','永久删除此报告、整改备注、回复和附件？其他任务对本报告的复测关联也将解除。')+' '+format(s)))return
      try{await archiveRequest('/'+s.id,{method:'DELETE'})}
      catch(e){
        if(e.message==='409')return t('Keep the original while related versions exist.','有关联版本，需保留原始报告。')
        throw e
      }
      if(current&&storedId!==s.id&&el('report').querySelector('.taskBar'))render()
      await projectsAction()
      if(storedId===s.id){storedId='';render()}
      await refreshHistory()
      return t('Saved copy deleted.','已删除本地副本。')
    })
  }
  function applyFilters(){
    historyQuery=query.value
    historyFilter=filter.value
    const terms=historyQuery.trim().toLowerCase().split(/\s+/)
    let visible=0,hiddenSelections=0
    for(const {row,s,text} of rows){
      const kind=s.kind==='demo'?'demo':['pdf','notice','revision'].includes(s.kind)?'doc':'web'
      const pass=historyFilter==='all'||historyFilter===kind||(historyFilter==='open'&&s.tracked>s.resolved)
      row.hidden=!pass||!terms.every(term=>text.includes(term))
      if(!row.hidden)visible++
      else if(checked.includes(s.id))hiddenSelections++
    }
    reset.disabled=!historyQuery&&historyFilter==='all'
    matches.textContent=!rows.length?'':(visible?t(visible+' of '+rows.length+' reports','显示 '+visible+' / '+rows.length+' 份报告'):
      t('No matches. Try another name or reset filters.','没有匹配的报告，请换个关键词或清除筛选。'))+
      (hiddenSelections?t(' · Selected outside filter: '+hiddenSelections,' · 有 '+hiddenSelections+' 份已勾选报告被隐藏'):'')
  }
  query.oninput=filter.onchange=applyFilters
  reset.onclick=()=>{query.value='';filter.value='all';applyFilters();query.focus()}
  searchBox.hidden=!rows.length
  applyFilters()
  const out=el('difference')
  out.replaceChildren()
  if(!difference||selectedRows.length!==2)return
  const d=difference
  add(out,'h3',selectedRows.slice().reverse().map(format).join(' → '))
  add(out,'p',t('Earlier → later · Differences may reflect extraction, language or visit conditions.','较早 → 较晚 · 提取范围、语言和访问条件都可能造成差异。'))
  if(d.sources[0]!==d.sources[1])add(out,'p',t('Policy sources differ. Verify both URLs.','政策来源不同，请核对两个网址。')+' '+d.sources.join(' → '))
  historyInsight(out,d)
  if(d.partial)add(out,'p',t('Only extracted portions were compared.','正文存在截断，仅比较已提取部分。'))
  if(!d.pdf){
    for(const [key,name] of [['hosts',t('Cross-site hosts','跨站主机')],['cookies','Cookie']]){
      const group=d[key]
      add(out,'h4',name+'  +'+group.added.length+' / −'+group.absent.length)
      for(const side of ['added','absent']) for(const x of group[side]){
        const desc=key==='hosts'?x:x[0]+' @ '+x[1]+' · Secure='+x[2]+' · HttpOnly='+x[3]+' · SameSite='+x[4]
        add(out,'p',(side==='added'?t('+ Newly observed · ','+ 新观测到 · '):t('− Not observed this time · ','− 本次未观测到 · '))+desc,side)
      }
    }
  }
  add(out,'h4',!d.available?t('Missing text · comparison unavailable','正文缺失，无法比较政策'):d.count?t('Changed lines · ','变动行数 · ')+d.count:t('Extracted policy lines match','提取的政策文本行一致'))
  if(d.count>d.lines.length)add(out,'p',t('Showing the first 200 changed lines.','仅展示前 200 行变化。'))
  for(const [side,n,line] of d.lines)add(out,'p',side+' L'+n+'  '+line,side==='+'?'added':'absent')
  out.scrollIntoView({block:'nearest'})
}

const guidedReview=mountGuidedReview()
let browserReady = null
// The workspace is local-only. Icons use fixed paths and inherit the text colour.
function entryIcon(button,id){
  const paths={
    tryTasks:'M9 5h12M9 12h12M9 19h12M2 5l1.5 1.5L6 3M2 12l1.5 1.5L6 10M2 19l1.5 1.5L6 17',
    tryHistory:'M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l4 2',
    tryProject:'M3 7a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 11h18',
    demo:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM10 8l6 4-6 4Z'
  }
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
  svg.setAttribute('viewBox','0 0 24 24')
  svg.setAttribute('aria-hidden','true')
  const path=document.createElementNS(svg.namespaceURI,'path')
  path.setAttribute('d',paths[id])
  svg.append(path)
  button.prepend(svg)
}
function quickActions(){
  const options=[
    ['tryProject',t('Manage clients','管理客户'),t('Sites, permissions and retests','网站、授权和复测')],
    ['tryHistory',t('Saved reports','历史报告'),t('Reopen or compare reviews','查看报告或对比变化')],
    ['demo',t('Run demo','运行内置示例'),t('Try a fictional store offline','离线体验模拟商店')]
  ]
  for(const [id,label,description] of options){
    const button=el(id)
    button.replaceChildren()
    entryIcon(button,id)
    add(button,'strong',label)
    add(button,'small',description)
  }
}
function auditScope(){
  const flags=[]
  if(!pdfMode){
    if(el('assisted').checked)flags.push(t('Visible browser','可见浏览器'))
    else if(el('multi').checked)flags.push(t('Multiple pages','多页面'))
    if(el('capture').checked)flags.push(t('Screenshots','截图'))
    if(el('policyUrl').value.trim())flags.push(t('Custom policy','指定政策'))
  }
  const names={AU:t('Australia','澳大利亚'),EU:t('EU','欧盟'),CN:t('China','中国')}
  const regions=Array.from(document.querySelectorAll('#form fieldset input:checked'),x=>names[x.value])
  if(regions.length!==3)flags.push(regions.length?regions.join(' / '):t('No checklists','未选法域'))
  if(!flags.length)flags.push(pdfMode?t('Text only','仅分析正文'):t('One page · Find policy automatically','单个页面 · 自动查找隐私政策'))
  if(choiceToken)flags.unshift(t('Cookie comparison in progress','Cookie 对比进行中'))
  el('scopePreview').textContent=flags.join(' · ')
}
el('form').addEventListener('input',auditScope)
el('form').addEventListener('change',auditScope)
// Keep one set of workspace shortcuts across desktop and narrow layouts.
const wideHome=matchMedia('(min-width: 851px)')
function positionShortcuts(){
  const shortcuts=el('entryPoints')
  const focused=shortcuts.contains(document.activeElement)?document.activeElement:null
  if(wideHome.matches)el('dashboardNav').parentElement.before(shortcuts)
  else el('overview').before(shortcuts)
  if(focused)focused.focus({preventScroll:true})
}
wideHome.addEventListener('change',positionShortcuts)
positionShortcuts()
function onboarding(hidden){
  el('entryPoints').hidden=hidden
  el('practice').hidden=hidden||pdfMode||!!choiceToken||browserReady===false
  el('practiceHint').textContent=t('Want to practice first?','想先熟悉流程？')
  el('demo').disabled=hidden||!!choiceToken||browserReady===false

  el('helpStart').hidden=hidden
  el('helpStart').disabled=!!choiceToken||batchActive
  el('helpStart').textContent=t('Guide me','带我操作')
}
el('helpStart').onclick=()=>guidedReview.start()
el('tryHistory').onclick=()=>el('historyNav').click()
el('tryProject').onclick=openClientList
function showAddressExtras(){
  const extras=el('addressExtras')
  extras.hidden=pdfMode||!/[?#]/.test(el('url').value)||!el('addressIssue').hidden
  el('url').setAttribute('aria-describedby',extras.hidden?'addressIssue':'parameterHint')
}
el('stripExtras').onclick=()=>{
  const field=el('url')
  field.value=field.value.split(/[?#]/,1)[0]
  field.dispatchEvent(new Event('input',{bubbles:true}))
  field.focus()
}
function addressFeedback(message=''){
  const field=el('url'),issue=el('addressIssue')
  field.setCustomValidity(message)
  field.setAttribute('aria-invalid',String(!!message))
  issue.textContent=message
  issue.hidden=!message||pdfMode
  el('clearAddress').hidden=!field.value
  showAddressExtras()
}
el('clearAddress').onclick=()=>{
  const field=el('url')
  field.value=''
  field.dispatchEvent(new Event('input',{bubbles:true}))
  field.focus()
}
el('url').addEventListener('input',()=>addressFeedback())
el('url').addEventListener('blur',()=>normalizeAddress())
el('url').addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.isComposing)normalizeAddress()})
el('url').addEventListener('invalid',event=>{
  event.preventDefault()
  normalizeAddress(true)
  event.target.focus()
})
function normalizeAddress(required=false){
  const field=el('url'),value=field.value.trim()
  if(pdfMode)return
  if(!value){
    addressFeedback(required?t('Enter a website address, such as example.com.','请输入网站地址，例如 example.com。'):'')
    return
  }
  if(/^[^\s/:?#@]+\.[^\s/:?#@]+(?:[/?#]|$)/u.test(value))field.value='https://'+value
  let url
  try{url=new URL(field.value)}catch{}
  if(!url||!/^https?:\/\//i.test(field.value)||/[\s\\]/.test(field.value)||field.validity.typeMismatch){
    addressFeedback(t('Enter a public website, such as example.com or https://example.com.','请填写公开网址，例如 example.com 或 https://example.com。'))
  }else if(url.username||url.password){
    addressFeedback(t('Remove the sign-in details and use the public page address.','请删除网址中的登录信息，改用公开页面地址。'))
  }else if(url.port&&!['80','443'].includes(url.port)){
    addressFeedback(t('Use the public website address on port 80 or 443.','请使用端口为 80 或 443 的公开网址。'))
  }else addressFeedback()
}
fetch('/setup').then(r=>r.json()).then(data=>{
  browserReady=data.browser
  onboarding(busy || !!(current && !editing))
}).catch(()=>{})

// These fields are deliberately separate from signed evidence and history.
const clientFields=new WeakMap()
// Keep drafts in the current report only. Never mutate the signed report.
function reviewNames(){
  return {unreviewed:t('Not reviewed','未复核'),confirmed:t('Confirmed issue','已确认问题'),
    explained:t('Reasonable explanation','合理解释'),false_positive:t('False positive','误报'),
    needs_evidence:t('More evidence needed','待补充证据')}
}
function dismissed(review){
  return ['explained','false_positive'].includes(review?.outcome)
}
function stillOpen(x,progress){
  return progress?.tasks?.[x.key]?.state!=='resolved'&&!dismissed(progress?.reviews?.[x.key])
}
function reviewLine(review){
  return review&&review.outcome!=='unreviewed'?t('Human review · ','人工复核 · ')+reviewNames()[review.outcome]:''
}
function verdictSummary(reviews){
  const outcomes=Object.values(reviews||{}).map(r=>r.outcome)
  return Object.entries(reviewNames()).filter(([k])=>k!=='unreviewed'&&outcomes.includes(k))
    .map(([k,name])=>name+' '+outcomes.filter(x=>x===k).length).join(' · ')
}
function reviewEditor(item,baseline,x,log,initial,onSave){
  const url='/'+baseline+'/reviews/'+x.key
  const draftKey='review/'+x.key
  let saved=initial||{revision:0,outcome:'unreviewed',reviewer:'',rationale:''}
  const draft=log.drafts.get(draftKey)||{...saved}
  const box=add(item,'div',null,'reviewEditor transient')
  const field=add(box,'label',t('Human review','人工复核'))
  const outcome=add(field,'select')
  for(const [k,name] of Object.entries(reviewNames()))outcome.add(new Option(name,k))
  outcome.value=draft.outcome
  const save=add(box,'button',t('Save conclusion','保存结论'),'saveReview')
  const details=add(box,'details')
  add(details,'summary',t('Private notes and review history','内部备注与复核历史'))
  const who=add(add(details,'label',t('Reviewer (optional)','复核人（选填）')),'input')
  who.maxLength=100
  who.value=draft.reviewer
  const note=add(add(details,'label',t('Evidence or explanation (optional, local only)','依据或说明（选填，仅本机可见）')),'textarea')
  note.maxLength=500
  note.rows=2
  note.value=draft.rationale
  const history=add(details,'div')
  const status=add(box,'small')
  status.setAttribute('role','status')
  function stamp(){
    save.disabled=true
    status.textContent=(saved.updated?t('Saved · ','已保存 · ')+new Date(saved.updated).toLocaleString()+' · ':'')+
      t('Only the conclusion appears in the client PDF. Task status stays separate.','仅结论进入客户 PDF，整改状态单独管理。')
  }
  async function refreshLog(){
    if(!details.open)return
    try{
      const rows=await (await archiveRequest(url)).json()
      history.replaceChildren()
      for(const r of rows)add(history,'p',[new Date(r.updated).toLocaleString(),reviewNames()[r.outcome],r.reviewer,r.rationale].filter(Boolean).join(' · '))
    }catch{history.textContent=t('Reopen to retry history.','请重新展开以读取历史。')}
  }
  details.ontoggle=refreshLog
  function dirty(){
    if(outcome.value===saved.outcome&&who.value===saved.reviewer&&note.value===saved.rationale){
      log.drafts.delete(draftKey)
      stamp()
      return
    }
    log.drafts.set(draftKey,{outcome:outcome.value,reviewer:who.value,rationale:note.value,revision:draft.revision})
    status.textContent=t('Unsaved · Save before exporting.','尚未保存，请先保存再导出。')
    save.disabled=false
  }
  outcome.onchange=who.oninput=note.oninput=dirty
  if(log.drafts.has(draftKey))dirty()
  else stamp()
  function apply(record){
    saved=record
    who.value=saved.reviewer
    note.value=saved.rationale
    Object.assign(draft,saved)
    log.drafts.delete(draftKey)
    onSave(saved)
    stamp()
    refreshLog()
  }
  save.onclick=async()=>{
    const change=log.drafts.get(draftKey)
    if(!change)return
    save.disabled=outcome.disabled=who.disabled=note.disabled=true
    try{
      const response=await archiveRequest(url,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(change)})
      apply(await response.json())
      if(storedId===baseline){
        el('workChecklist')?.refresh()
        refreshWorkspace()
      }
    }catch(e){
      status.textContent=e.message==='409'?t('Changed elsewhere. Copy your notes and refresh records.','其他窗口已更新，请复制备注后刷新记录。'):t('Could not save. Try again.','保存失败，请重试。')
      save.disabled=false
    }finally{outcome.disabled=who.disabled=note.disabled=false}
  }
  return apply
}
// Reuse the same evidence, draft objects and retest controls in both views.
function findingDesk(list,area,d,tasks,items,data,log,editors,update,baseline){
  const start=add(area,'button',t('Review one at a time','逐项复核'),'startDesk')
  const head=add(list,'div',null,'deskHead transient')
  area.after(head)
  const back=add(head,'button',t('All findings','全部发现'),'deskBack')
  const select=add(head,'select')
  select.setAttribute('aria-label',t('Current finding','当前发现'))
  const progress=add(head,'small')
  const bar=add(list,'div',null,'deskFoot transient')
  const message=add(bar,'small')
  message.setAttribute('role','status')
  const preview=add(bar,'button',t('Client PDF','客户 PDF'),'deskPDF')
  const next=add(bar,'button',null,'deskNext')
  const reviewed=x=>data.reviews[x.key]&&data.reviews[x.key].outcome!=='unreviewed'
  const dirty=x=>log.drafts.has(x.key)||log.drafts.has('review/'+x.key)
  const index=()=>tasks.findIndex(x=>x.key===log.focusKey)
  function pending(i){
    const ordered=workOrder(d,tasks,data.records,data.reviews)
    const pos=ordered.findIndex(item=>item.i===i)
    const candidates=pos<0?ordered:ordered.slice(pos+1).concat(ordered.slice(0,pos))
    return (candidates.find(({x})=>dirty(x))||
      candidates.find(({x})=>!reviewed(x)&&data.records[x.key]?.state!=='resolved'))?.i??-1
  }
  function sync(){
    const i=index()
    head.hidden=bar.hidden=i<0
    list.classList.toggle('oneFinding',i>=0)
    if(i<0)return
    const done=tasks.filter(reviewed).length
    progress.textContent=t(done+' of '+tasks.length+' reviewed','已复核 '+done+' / '+tasks.length)
    tasks.forEach((x,j)=>{
      const label=(dirty(x)?'• ':reviewed(x)?'✓ ':'')+followupId(j)+' · '+x.title
      if(!select.options[j])select.add(new Option(label,x.key))
      else if(select.options[j].textContent!==label)select.options[j].textContent=label
    })
    select.value=log.focusKey
    const changed=dirty(tasks[i]),last=pending(i)<0
    next.textContent=last?(changed?t('Save & preview PDF','保存并预览 PDF'):t('Preview client PDF','预览客户 PDF')):
      changed?t('Save & continue','保存并继续'):t('Next finding','下一项')
    preview.hidden=last
    preview.textContent=changed?t('Save & preview PDF','保存并预览 PDF'):t('Preview PDF','预览 PDF')
    preview.disabled=next.disabled=!!log.running||!!log.saving
    select.disabled=back.disabled=!!log.running||!!log.saving
    message.textContent=changed?t('Unsaved edits on this finding','本项有未保存的修改'):
      reviewLine(data.reviews[log.focusKey])||t('Choose a conclusion or skip this item.','请选择复核结论，也可跳过本项。')
  }
  function show(i,scroll=true){
    if(log.saving)return
    log.focusKey=tasks[i]?.key
    update()
    items.forEach((node,j)=>{
      node.classList.toggle('deskCurrent',i===j)
      if(i>=0)node.hidden=i!==j
    })
    sync()
    if(scroll){
      const target=i<0?start:items[i]
      target.tabIndex=i<0?0:-1
      target.focus({preventScroll:true})
      ;(i<0?area:head).scrollIntoView({block:'start'})
    }
  }
  start.onclick=()=>{
    const first=pending(-1)
    show(first<0?decisionHighlights(d,tasks,data.records,data.reviews)[0]?.[0]??0:first)
  }
  back.onclick=()=>show(-1)
  select.onchange=()=>show(select.selectedIndex)
  list.showFinding=show
  list.syncDesk=sync
  list.addEventListener('input',e=>{if(e.target.closest('.deskCurrent'))sync()})
  list.addEventListener('change',e=>{if(e.target.closest('.deskCurrent'))sync()})
  async function advance(pdf){
    const i=index(),x=tasks[i],item=items[i]
    if(!x||log.running||log.saving)return
    if(dirty(x)){
      const invalid=item.querySelector(':invalid')
      if(invalid){invalid.reportValidity();return}
      const review=log.drafts.get('review/'+x.key)
      const task=log.drafts.get(x.key)
      const remediation=task&&editors[i].payload()
      log.saving=true
      select.disabled=back.disabled=next.disabled=preview.disabled=true
      item.inert=true
      message.textContent=t('Saving locally…','正在保存到本机…')
      try{
        const response=await archiveRequest('/'+baseline+'/findings/'+x.key,{method:'PUT',
          headers:{'Content-Type':'application/json'},body:JSON.stringify({review,remediation})})
        const changes=await response.json()
        if(changes.review)editors[i].review(changes.review)
        if(changes.remediation)editors[i].task(changes.remediation)
        if(current!==d||storedId!==baseline)return
        if(!list.isConnected){log.saving=false;render();return}
        el('workChecklist')?.refresh()
        refreshWorkspace()
      }catch(e){
        message.textContent=e.message==='409'?t('Records changed elsewhere. Keep your notes and refresh from All findings.','记录已在其他窗口变更，请保留草稿内容，返回全部发现刷新。'):
          t('Save failed. Your edits are still here. Check the fields and retry.','保存失败，修改已保留。请检查填写内容后重试。')
        return
      }finally{
        log.saving=false
        select.disabled=back.disabled=next.disabled=preview.disabled=false
        item.inert=false
      }
    }
    const j=pending(i)
    if(pdf||j<0){
      const other=tasks.findIndex(dirty)
      if(other>=0){
        show(other)
        message.textContent=t('Save this draft before previewing.','预览前请先保存这项草稿。')
        return
      }
      sync()
      el('clientPrint').click()
    }else show(j)
  }
  preview.onclick=()=>advance(true)
  next.onclick=()=>advance(false)
  const initial=list.dataset.deskKey||log.focusKey
  delete list.dataset.deskKey
  show(tasks.findIndex(x=>x.key===initial),Boolean(initial))
}
const workLogs=new WeakMap()
function remediation(list,d,tasks){
  if(!tasks.length)return
  const baseline=storedId
  const area=add(list,'div',null,'taskBar')
  list.insertBefore(area,list.children[1])
  if(!baseline){
    const hint=add(area,'p',t('Save locally to confirm findings and track tasks.','保存到本机后，可逐项复核证据、确认结论并跟踪整改。'))
    const track=add(area,'button',t('Save locally and review findings','保存到本机并复核发现'))
    track.onclick=async()=>{
      if(loadingHistory||busy)return
      track.disabled=true
      const saved=await saveCurrent(true)
      track.disabled=false
      if(saved===false||current!==d||editing)return
      if(!storedId){
        hint.setAttribute('role','alert')
        hint.textContent=el('notice').textContent
        return
      }
      const reopened=el('taskList')
      if(list.dataset.deskKey)reopened.dataset.deskKey=list.dataset.deskKey
      else reopened.dataset.focusTask=list.dataset.focusTask||tasks[0].key
      reopened.open=true
      reopened.scrollIntoView({block:'start'})
    }
    return
  }
  const path='/'+baseline+'/tasks'
  const states={pending:t('Pending','待处理'),active:t('In progress','处理中'),resolved:t('Resolved','已解决')}
  const log=workLogs.get(d)||{drafts:new Map(),filter:'',open:false}
  workLogs.set(d,log)
  list.open=log.open
  const message=add(area,'p')
  message.setAttribute('role','status')
  const rootItems=[...list.querySelectorAll('.caseItem')]
  async function load(){
    if(area.dataset.loaded)return
    area.dataset.loaded='1'
    message.textContent=t('Loading tasks…','正在读取整改记录…')
    try{
      const data=await (await archiveRequest(path)).json()
      if(!area.isConnected)return
      const grant=d.engagement
      const clientVisit=grant&&projectData.clients?.find(c=>c.id===grant.client)?.archive
        .some(a=>a.id===baseline&&a.project===grant.project&&a.url===grant.url)
      const canRetest=clientVisit&&/^[a-f0-9]{32}$/.test(grant.project)
      const selectors=[],editors=[]
      data.reviews??={}
      message.textContent=canRetest?t('Retest the approved URL and compare the new report here. Save the task to keep the link. You decide when to close it.','可在任务下直接复测授权网址并比对。保存任务后才会关联新报告，是否关闭由你决定。'):t('Stored locally. Save edits per task. To retest, run and save a later review, reopen this baseline and select it below. Confirm the same page or document. Only you can close a task.','请核对本机存储保护状态，请逐项保存。复测时，重新审计并保存，再打开这份基线报告，选择下方的后续记录。请核对页面或文档一致性，任务需手动关闭。')
      const filter=add(area,'select')
      filter.setAttribute('aria-label',t('Filter tasks','筛选整改任务'))
      const rank=add(area,'select')
      rank.id='taskRank'
      rank.setAttribute('aria-label',t('Task priority','任务优先级'))
      rank.add(new Option(t('All priorities','全部优先级'),''))
      for(const n of [1,2,3])rank.add(new Option('P'+n,String(n)))
      rank.value=log.rank||''
      const source=add(area,'select')
      source.id='taskPage'
      source.hidden=!d.pages
      source.setAttribute('aria-label',t('Task page','任务页面'))
      source.add(new Option(t('All pages','全部页面'),''))
      source.add(new Option(t('Main page','主页面'),'main'))
      for(const [i,p] of (d.pages||[]).entries())source.add(new Option(p.path,String(i)))
      source.value=log.page||''
      rank.onchange=source.onchange=()=>{log.rank=rank.value;log.page=source.value;update()}
      const count=add(area,'span')
      const refresh=add(area,'button',t('Refresh records','刷新记录'))
      refresh.onclick=()=>{
        if(log.drafts.size&&!confirm(t('Discard unsaved edits and reload?','放弃未保存的修改并刷新？')))return
        log.drafts.clear()
        render()
      }
      function update(){
        const state=x=>data.records[x.key]?.state||'pending'
        const matches=x=>(!rank.value||String(x.rank)===rank.value)&&
          (!source.value||source.value===(x.key.startsWith('page:')?x.key.split(':')[1]:'main'))
        const total=s=>tasks.filter(x=>matches(x)&&(!s||state(x)===s)).length
        filter.replaceChildren(...Object.entries({'':t('All','全部'),...states}).map(([v,name])=>new Option(name+' · '+total(v),v)))
        filter.value=log.filter
        count.textContent=t('Resolved ','已解决 ')+total('resolved')+' / '+total('')
        rootItems.forEach((node,i)=>{node.hidden=!matches(tasks[i])||(!!log.filter&&state(tasks[i])!==log.filter)})
      }
      const filteredBack=add(area,'button',t('Saved · Back to workspace','已保存 · 返回工作台'),'taskBack')
      filteredBack.hidden=true
      filteredBack.onclick=()=>el('edit').click()
      filter.onchange=()=>{filteredBack.hidden=true;log.filter=filter.value;update()}
      update()
      tasks.forEach((x,i)=>{
        const item=rootItems[i]
        item.dataset.task=x.key
        const evidence=document.createElement('div')
        evidence.className='deskEvidence'
        evidence.append(...item.childNodes)
        item.append(evidence)
        const review=reviewEditor(item,baseline,x,log,data.reviews[x.key],record=>{data.reviews[x.key]=record})
        const controls=add(item,'div',null,'taskControls')
        if(list.dataset.focusTask===x.key){
          delete list.dataset.focusTask
          requestAnimationFrame(()=>{state.focus();item.scrollIntoView({block:'center'})})
        }
        const saved=data.records[x.key]||{state:'pending',note:'',revision:0,retest:null}
        const edit=log.drafts.get(x.key)||{...saved}
        const state=add(add(controls,'label',t('Task status','整改状态')),'select')
        state.setAttribute('aria-label',t('Task status','整改状态'))
        for(const [v,name] of Object.entries(states))state.add(new Option(name,v))
        state.value=edit.state
        const owner=deskField(controls,t('Owner','整改责任人'),edit.owner,100)
        const due=deskField(controls,t('Due date','截止日期'),edit.due_date,0)
        owner.required=due.required=false
        const note=add(add(controls,'label',t('Remediation notes','整改备注'),'taskNote'),'textarea')
        note.maxLength=1000
        note.rows=2
        note.placeholder=t('What changed? Avoid sensitive data.','整改备注，请勿填写敏感信息。')
        note.setAttribute('aria-label',t('Remediation notes','整改备注'))
        note.value=edit.note
        const later=add(add(controls,'label',t('Retest report','复测报告'),'retestChoice'),'select')
        later.setAttribute('aria-label',t('Retest report','复测报告'))
        later.add(new Option(data.candidates.length?t('No linked retest','未关联复测'):t('No later saved review','暂无后续已保存报告'),''))
        for(const c of data.candidates)later.add(new Option(new Date(c.started).toLocaleString()+' · #'+c.id.slice(0,7),c.id))
        later.value=edit.retest||''
        selectors.push(later)
        const save=add(controls,'button',t('Save task','保存整改'))
        const back=add(controls,'button',t('Back to workspace','返回工作台'),'taskBack')
        back.hidden=true
        back.onclick=()=>el('edit').click()
        const status=add(controls,'small')
        status.setAttribute('role','status')
        const proof=add(item,'div',null,'retestProof')
        let serial=0
        function stamp(){
          status.textContent=edit.updated?t('Saved · ','已保存 · ')+new Date(edit.updated).toLocaleString():''
        }
        function dirty(){
          Object.assign(edit,{state:state.value,owner:owner.value,due_date:due.value||null,note:note.value,retest:later.value||null})
          back.hidden=true
          const original=data.records[x.key]||saved
          if(edit.revision===original.revision&&['state','owner','due_date','note','retest'].every(k=>(edit[k]||'')===(original[k]||''))){
            log.drafts.delete(x.key)
            stamp()
            return
          }
          log.drafts.set(x.key,edit)
          status.textContent=t('Unsaved','尚未保存')
        }
        if(log.drafts.has(x.key))dirty()
        else stamp()
        state.onchange=note.oninput=owner.oninput=due.oninput=dirty
        async function compare(){
          const id=++serial
          proof.replaceChildren()
          if(!later.value)return
          proof.textContent=t('Checking evidence…','正在比对证据…')
          try{
            const result=await (await archiveRequest(path+'/'+x.key+'/compare/'+later.value)).json()
            if(serial!==id)return
            showRetestEvidence(proof,result,d.started_utc)
          }catch{if(serial===id)proof.textContent=x.key.startsWith('page:')?t('Repeat this page set successfully before comparing.','请先成功复测相同的页面组合。'):t('Retest unavailable. Refresh records.','复测不可用，请刷新记录。')}
        }
        const verify=add(controls,'button',t('Compare evidence','比对证据'))
        verify.disabled=!later.value
        verify.onclick=compare
        later.onchange=()=>{dirty();verify.disabled=!later.value;compare()}
        if(canRetest){
          const run=add(controls,'button',t('Retest & compare','复测并比对'),'retestNow')
          run.title=grant.url
          const result=add(controls,'small',null,'runResult')
          result.setAttribute('role','status')
          run.onclick=async()=>{
            if(log.running||save.disabled)return
            log.running=true
            list.syncDesk?.()
            list.querySelectorAll('.retestNow').forEach(b=>b.disabled=true)
            save.disabled=later.disabled=verify.disabled=true
            ++serial
            proof.replaceChildren()
            result.textContent=t('Checking authorization and revisiting ','核对授权并复测 ')+grant.url
            let savedVisit=false
            try{
              const {id}=await projectAPI('/'+grant.project+'/run','POST')
              savedVisit=true
              const next=await (await archiveRequest(path)).json()
              if(!area.isConnected)return
              const candidate=next.candidates.find(c=>c.id===id)
              if(!candidate){
                result.textContent=t('Report saved, but it cannot be compared with this visit. Check the final host and date.','报告已保存，暂不能与本次访问比对。请检查最终主机和访问时间。')
                return
              }
              for(const field of selectors){
                field.options[0].text=t('No linked retest','未关联复测')
                if(!Array.from(field.options).some(o=>o.value===id))
                  field.add(new Option(new Date(candidate.started).toLocaleString()+' · #'+id.slice(0,7),id),1)
              }
              later.value=id
              dirty()
              result.textContent=t('New report saved. Review the evidence below, then save this task to link it.','新报告已保存。请核对下方证据，保存本项修改后即可关联复测。')
              await compare()
            }catch(e){
              result.textContent=savedVisit?t('Report saved. Refresh the task list to load it.','报告已保存，请刷新任务列表载入。'):projectError(e)
            }finally{
              log.running=false
              list.syncDesk?.()
              if(current===d)report.querySelectorAll('.retestNow').forEach(b=>b.disabled=false)
              save.disabled=later.disabled=false
              verify.disabled=!later.value
            }
          }
          run.disabled=!!log.running
        }
        controls.append(status)
        function payload(){
          const {state,note,revision,retest,owner,due_date}=edit
          return {state,note,revision,retest,owner,due_date}
        }
        function apply(record){
          data.records[x.key]=record
          Object.assign(edit,record)
          owner.value=record.owner
          log.drafts.delete(x.key)
          back.hidden=false
          const result=controls.querySelector('.runResult')
          if(result)result.textContent=''
          stamp()
        }
        editors.push({review,task:apply,payload})
        save.onclick=async()=>{
          dirty()
          save.disabled=owner.disabled=due.disabled=state.disabled=note.disabled=later.disabled=true
          try{
            const r=await archiveRequest(path+'/'+x.key,{method:'PUT',headers:{'Content-Type':'application/json'},
              body:JSON.stringify(payload())})
            apply(await r.json())
            el('workChecklist')?.refresh()
            refreshWorkspace()
            update()
            // Changing state may remove the saved row from the current filter.
            filteredBack.hidden=!item.hidden
            if(item.hidden&&list.open)filteredBack.focus()
            if(el('archive').open&&!loadingHistory)historyAction(refreshHistory)
            if(!area.isConnected&&current===d&&storedId===baseline)render()
          }catch(e){
            status.textContent=e.message==='409'?t('Changed in another tab. Copy your note before refreshing.','其他页面已修改，请复制备注后刷新。'):t('Save failed. Check the reports and retry.','保存失败，请检查记录后重试。')
          }finally{save.disabled=owner.disabled=due.disabled=state.disabled=note.disabled=later.disabled=false}
        }
      })
      findingDesk(list,area,d,tasks,rootItems,data,log,editors,update,baseline)
    }catch{
      delete area.dataset.loaded
      message.textContent=t('Could not load tasks. Reopen this section to retry.','无法载入整改任务，请收起后重新打开。')
    }
  }
  list.ontoggle=()=>{log.open=list.open;if(list.open)load()}
  if(list.open)load()
}

function reportPlan(d,locationOf){
  const p=d.policy, documentOnly=['pdf','notice'].includes(d.mode)
  const tasks=[]
  let key="coverage"
  function task(rank,title,reason,action,ref='',quotes=[]){
    const topic=key==='coverage'?'政策覆盖':key.startsWith('row:')?d.comparison.rows[Number(key.split(':')[1])].topic:d.overview[Number(key.split(':')[1])].topic
    const row=taskRow(d,key)
    const excerpt=key.startsWith('excerpt:')?d.overview[Number(key.split(':')[1])]:null
    const evidenceIds=row?[
      ...(row.event_requests||[]).map(i=>'R'+(i+1)),
      ...(row.requests||[]).map(i=>'R'+(i+1)),
      ...(row.cookies||[]).map(i=>'C'+(i+1)),
      ...row.citations.flatMap(c=>[c,c.exception].filter(Boolean).map(q=>'L'+q.line))
    ]:excerpt?[excerpt.line,excerpt.exception_line].filter(Boolean).map(n=>'L'+n):[]
    tasks.push({key,rank,title,reason,action,ref,quotes,topic,evidenceIds,assessment:gradeTask(d,row,excerpt)})
  }
  if(!p.text||p.truncated||p.empty_pages?.length){
    const gap=!p.text?t('No policy text available','未取得政策正文'):
      p.truncated?t('Policy text was truncated','政策正文被截断'):t('Pages without text','部分页面无文字')
    task(2,t('Source coverage','原文覆盖范围'),gap,documentOnly?
      t('Check the original pages and review missing sections manually.','对照原始文件，人工补查未能提取的部分。'):
      t('Confirm the official policy URL and review the complete text.','核实官方政策地址，补查完整正文。'),
      p.empty_pages?.length?t('Pages ','页码 ')+p.empty_pages.join(', '):gap)
  }
  if(!documentOnly){
    for(const [index,row] of d.comparison.rows.entries()){
      key='row:'+index
      const kind=priority(row)
      const qualified=(row.coverage&&row.coverage!=='extracted')||row.citations.some(c=>c.scope==='category'||c.partial||['conditional','mixed','scoped','possible','denial'].includes(c.wording))
      const rank=kind==='alert'?1:kind==='related'&&!qualified?3:2
      const ref=row.requests?[row.observed,...row.requests.map(i=>{
        const req=d.third_party_attempts?.[i]
        return 'R'+(i+1)+(req?.role?' · '+attemptLabel(req):'')
      })].join(' · '):
        row.cookies?row.cookies.map(i=>'C'+(i+1)+' '+d.cookies[i].name).join(', '):''
      task(rank,label(row.topic),qualified&&kind==='related'?t('Check scope or conditions','核对范围或条件'):label(row.status),
        guidance(row),[ref,evidenceBasis(row),!row.citations.length&&t('No matching clause in the reviewed text','本次所读正文未匹配到条款')].filter(Boolean).join(" · "),row.citations.flatMap(c=>[c,c.exception].filter(Boolean).map(part=>
          locationOf(part.line)+'  '+part.quote+(part.partial?' …':''))))
    }
  }
  const flags={
    duration:t('Confirm the retention period, its starting point and deletion schedule.','确认保存时长、起算点和删除计划。'),
    recipient:t('Identify each recipient and the fields they receive.','列明接收方并核实每一方收到的字段。'),
    purpose:t('Match each stated purpose to a feature and the data it needs.','逐项核对处理目的、对应功能和必要字段。')
  }
  for(const [index,c] of (d.overview||[]).entries()){
    key='excerpt:'+index
    const issues=(c.flags||[]).filter(f=>flags[f])
    if(!documentOnly&&!issues.length)continue
    const action=issues.length?issues.map(f=>flags[f]).join(' '):nextCheck(focusByTopic[c.topic])
    task(issues.length||c.truncated?2:3,label(c.topic),c.truncated?t('Partial excerpt','摘录不完整'):
      issues.length?t('Wording needs clarification','措辞待澄清'):t('Policy wording','政策表述'),
      c.truncated?t('Read the complete source clause.','请核对完整条款。'):action||t('Verify the scope.','请核实适用范围。'),
      locationOf(c.line),[c.quote,...(c.exception_line?[locationOf(c.exception_line)+'  '+p.text.split(/\r?\n/)[c.exception_line-1].slice(0,240)]:[])])
  }
  return tasks.sort((a,b)=>a.rank-b.rank)
}

function sitePlan(d,locationOf){
  const pages=[{path:t('Main page','主页面'),report:d},...(d.pages||[])]
  const tasks=[], hosts=new Set(), cookies=new Set(), services=new Set()
  let completed=0, covered=0, different=0
  for(const [i,item] of pages.entries()){
    const page=item.report
    if(!page)continue
    completed++
    if(page.comparison.coverage==='extracted')covered++
    for(const h of page.services?.hosts||[]){
      hosts.add(h.host)
      if(h.service)services.add(h.service)
    }
    for(const c of page.cookies||[])cookies.add(JSON.stringify([c.name,c.domain]))
    const local=reportPlan(page,locationOf)
    if(item.consistency?.wording==='different'){
      different++
      local.push({key:'wording',rank:2,assessment:{level:'investigate',reason:t('Check whether the same notice should apply to both pages.','请核实两个页面是否应适用同一政策。')},title:t('Notice text differs','政策正文有差异'),
        reason:t('Compare with the main page','请对照主页面'),ref:'',
        quotes:item.consistency.samples.map((q,n)=>(n?item.path:pages[0].path)+' · '+q),
        action:t('Check locale, effective date and scope before reconciling the notices.','先核对语言、生效时间和适用范围，再决定是否统一政策。')})
    }
    for(const x of local){
      if(i)x.key='page:'+(i-1)+':'+x.key
      if(d.pages)x.title='E0'+(i+1)+' · '+item.path+' / '+x.title
      tasks.push(x)
    }
  }
  const summary=t(completed+'/'+pages.length+' pages visited · '+hosts.size+' cross-site hosts · '+services.size+' recognized services · '+cookies.size+' cookies',
    '访问 '+completed+'/'+pages.length+' 页 · '+hosts.size+' 个跨站主机 · '+services.size+' 项已识别服务 · '+cookies.size+' 项 Cookie')
  const coverage=t(covered+'/'+pages.length+' extracted text samples · '+different+' different · '+tasks.length+' page tasks',
    '正文提取充分 '+covered+'/'+pages.length+' 页 · '+different+' 页正文不同 · '+tasks.length+' 项逐页任务')
  return {tasks:tasks.sort((a,b)=>a.rank-b.rank),pages,summary,coverage}
}

function pageAppendix(paper,pages,include){
  const index=add(paper,'div',null,'appendix')
  add(index,'h2',t('Page evidence register','逐页证据索引'))
  add(index,'p',t('Identifiers apply within each page. Request attempts do not establish delivery.','证据编号按页区分。请求尝试不能证明数据送达。'))
  pages.forEach((item,i)=>{
    const page=item.report, id='E0'+(i+1)+' · '+item.path
    const box=add(index,'div',null,'sourceRecord')
    add(box,'strong',id)
    if(!page){add(box,'p',accessMessage(item.error)||t('Visit unavailable · review manually','访问失败 · 请人工复核'));return}
    add(box,'p',page.started_utc+' · '+page.services.hosts.length+t(' hosts',' 个跨站主机')+' · '+page.cookies.length+' Cookie')
    const status=({same:t('Same text','正文相同'),different:t('Text differs','正文不同'),unknown:t('Insufficient text','证据不足')})[item.consistency?.wording]
    add(box,'p',(status?status+' · ':'')+(page.policy.source||t('No policy source','未取得政策来源')))
    if(page.policy.sha256)add(box,'p','SHA-256 · '+page.policy.sha256)
    if(page.services.hosts.length)add(box,'p',page.services.hosts.map(h=>h.host+(h.service?' ('+h.service+')':'')).join(' · '))
    if(page.screenshot?.status==='unavailable')add(box,'p',t('Screenshot unavailable','截图不可用'))
  })
  if(!include)return
  const gallery=pages.length===1?index:add(paper,'div',null,'appendix')
  add(gallery,'h2',t('Viewport evidence','首屏截图证据'))
  for(const [i,item] of pages.entries()){
    const hash=item.report?.screenshot?.sha256
    if(!evidenceImages[hash])continue
    const figure=add(gallery,'figure',null,'shot')
    const id='E0'+(i+1)+' · '+item.path
    add(figure,'strong',id)
    const img=add(figure,'img')
    img.alt=id
    img.src='data:image/jpeg;base64,'+evidenceImages[hash]
    add(figure,'figcaption','JPEG SHA-256 · '+hash)
  }
}

// Summarise the original visit, independently of later remediation status.
function reviewOrder(d,tasks){
  // Keep the original task indices for links and saved remediation records.
  return tasks.map((x,i)=>{
    const row=taskRow(d,x.key)
    const order=x.key.endsWith('coverage')?0:x.key.endsWith('wording')?1:
      row?.status==='服务未识别'?2:row?.status==='无法验证'?3:4
    const group=row?JSON.stringify([x.rank,row.topic,row.status,row.requests?row.observed:'']):x.key
    return {i,x,order,group}
  }).sort((a,b)=>a.x.rank-b.x.rank||a.order-b.order||a.i-b.i)
}
function plainTaskTitle(d,x){
  return taskRow(d,x.key)?.status==='服务未识别'?x.title.replace(/未识别$|Unknown$/,t('Unknown provider','服务商待确认')):x.title
}
// A deadline changes work order within a priority, never the evidence grade.
function workOrder(d,tasks,records={},reviews={},now=new Date()){
  const today=new Date(now.getTime()-now.getTimezoneOffset()*60000).toISOString().slice(0,10)
  return reviewOrder(d,tasks).map(item=>{
    const key=item.x.key, record=records[key], outcome=reviews[key]?.outcome
    const due=record?.due||record?.due_date
    return {...item,confirmed:outcome==='confirmed',waiting:outcome==='needs_evidence',
      overdue:!!due&&due<today,due}
  }).sort((a,b)=>Number(b.confirmed)-Number(a.confirmed)||a.x.rank-b.x.rank||
    Number(b.overdue)-Number(a.overdue)||(a.overdue&&b.overdue?a.due.localeCompare(b.due):0)||
    Number(b.waiting)-Number(a.waiting))
}
function decisionHighlights(d,tasks,records={},reviews={}){
  const candidates=workOrder(d,tasks,records,reviews)
  const seen=new Set(), selected=[]
  for(const {i,x,group} of candidates){
    if(!stillOpen(x,{tasks:records,reviews})||seen.has(group))continue
    selected.push([i,x])
    seen.add(group)
    if(selected.length===3)break
  }
  return selected
}
// Only use structured evidence. Keep raw hosts and client notes out of the takeaway.
function reviewTakeaway(d,decision,lead){
  if(decision.caution)return decision.caution
  if(!lead)return t('Check the policy date and the pages covered. An empty list cannot establish compliance.',
    '请核对政策日期和检查范围。没有待办事项也不能证明网站合规。')
  const row=taskRow(d,lead.key)
  if(lead.key.endsWith('wording'))return t('The pages show different policy wording. Confirm which version applies to each page.',
    '不同页面的政策表述有差异，请确认每个页面适用的版本。')
  if(d.mode==='notice'||d.mode==='pdf')return t('Only the policy was reviewed. Ask the responsible team how the stated practices work in real use.',
    '本次只读了政策，实际做法还需向负责人核实。')
  if(lead.rank===1)return t('What the page did may differ from the policy. Check the same feature and consent choice before requesting a change.',
    '页面行为与政策表述可能有差异。请先核对是否使用了相同功能、作出了相同的同意选择。')
  if(row?.status==='服务未识别')return t('The browser tried to reach an external address. This alone does not show that visitors were tracked.',
    '浏览器尝试连接外部地址。仅凭这条记录无法判断网站是否追踪了访客。')
  if(row?.topic==='数据保留')return t('The policy describes retention. A visit cannot confirm whether data and backups are deleted on time.',
    '政策提到了保存期限，但访问网页无法确认数据和备份是否按时删除。')
  if(row?.cookies)return t('Cookies are small records stored in the browser. One visit cannot show what changes after accepting or refusing.',
    'Cookie 是网站保存在浏览器里的信息。一次访问无法确认同意或拒绝后会有什么变化。')
  if(row?.requests)return t('The page tried to contact an external address. Confirm what the service does and which policy wording covers it.',
    '页面尝试连接外部地址。请核对相关服务的用途，以及政策如何说明这项用途。')
  return t('Check the source and confirm the actual practice before deciding on changes.','请对照原文核实实际做法，再决定是否需要整改。')
}
function decisionPlan(d,site){
  const {tasks,pages}=site
  const counts=[1,2,3].map(rank=>tasks.filter(x=>x.rank===rank).length)
  const documents=d.mode==='notice'||d.mode==='pdf'
  const gaps=[]
  const failed=pages.filter(x=>!x.report).length
  const limited=pages.filter(({report:p})=>p&&(!p.policy.text||p.policy.truncated||
    p.policy.empty_pages?.length||p.comparison.coverage!=='extracted')).length
  const missingPolicy=!d.policy.text?.trim()
  const pdfLink=d.policy.error==='pdf_link'
  if(d.supplement&&!d.supplement.verified)gaps.push(t('Confirm that this policy applied on the visit date.','请确认补充的政策在访问当天适用。'))
  if(failed)gaps.push(t(`Pages unavailable: ${failed}. Check the approved links with the site owner.`,`${failed} 页未能访问，请网站负责人确认获授权的页面链接。`))
  if(limited){
    if(documents)gaps.push(t('Check the original for missing pages or text. Website activity was not tested.','请对照原件核对缺页和缺失文字。本次未检查网站行为。'))
    else if(d.pages?.length)gaps.push(t(`Policy text is missing or incomplete on ${limited} page(s). Confirm which notice applies to each.`,`${limited} 页的政策文字缺失或不完整，请逐页核对适用版本。`))
    else if(pdfLink)gaps.push(t('The policy link opens a PDF. We could not compare its text with the visit.','政策链接指向 PDF，本次未能将文件内容与访问记录对照。'))
    else if(d.policy.error==='inline_notice')gaps.push(accessMessage('inline_notice'))
    else if(missingPolicy&&!d.policy.error&&d.policy.status==='未发现候选链接')gaps.push(t('We found no policy link on this page. Ask the site owner for the current link or PDF. The policy may be published elsewhere.','这页没有找到政策链接，政策可能发布在其他位置。请向网站负责人索取现行政策的网址或 PDF。'))
    else if(missingPolicy)gaps.push(t('This visit is recorded. We could not read the policy, so we cannot compare the two.','已取得页面访问记录，但未读到政策正文，暂时无法对照两者。'))
    else gaps.push(t('The text may be only an excerpt. Missing sections could change the assessment.','读到的可能只是摘要。缺失的条款可能影响判断。'))
  }else if(d.partial&&!documents&&!failed&&!d.supplement)gaps.push(t('Some visit evidence is missing. Check the scope before deciding.','部分访问记录缺失，请核对已检查的范围。'))
  const caution=gaps.join(' ')
  const mode=counts[0]?'conflict':caution?'limited':counts[1]?'clarify':counts[2]?'routine':'empty'
  const lead=site.highlights[0]?.[1]
  const provider=lead&&taskRow(d,lead.key)?.status==='服务未识别'
  const heading={
    conflict:t('Check possible conflicts with the policy','优先核实政策与页面行为是否冲突'),
    limited:failed?t('Some pages could not be checked','部分页面未能检查'):
      limited&&missingPolicy?t('Policy text unavailable','未取得隐私政策正文'):
      limited?t('Check the complete policy','请核对完整隐私政策'):
      t('Confirm the review scope','请确认检查范围'),
    clarify:provider?t('Identify the unknown provider and confirm its purpose','先确认未知服务商的身份和用途'):
      lead?.key.endsWith('wording')?t('Check why the policy differs across pages','先核对各页面的政策为何不同'):
      t('Clarify the scope and gather supporting records','先核对适用范围，补充佐证材料'),
    routine:t('Confirm the remaining details','按常规流程核对细节'),
    empty:t('Check the scope before closing this review','未生成核查任务，请先确认检查范围')
  }[mode]
  const extent=d.mode==='pdf'?t(`Policy PDF · ${d.policy.pages} pages · No website visit`,`政策 PDF · ${d.policy.pages} 页 · 未访问网站`):
    documents?t('Policy text only · No website activity observed','仅复核政策文字 · 未观测网站行为'):
    d.pages?site.summary:t(`The page tried to reach ${d.services.hosts.length} external ${d.services.hosts.length===1?'address':'addresses'} · Cookies observed: ${d.cookies.length}`,`尝试连接的外部地址 ${d.services.hosts.length} 个 · 观察到 Cookie ${d.cookies.length} 项`)
  return {mode,heading,extent,caution,counts}
}

// The screen and printable summary use the same open tasks and aggregate
// material counts. Never copy internal notes or assigned names into the brief.
function managementBrief(d,site,progress={}){
  const records=progress.tasks||{}
  const remaining=site.tasks.filter(x=>stillOpen(x,progress))
  const highlights=decisionHighlights(d,site.tasks,records,progress.reviews)
  const decision=decisionPlan(d,{...site,tasks:remaining,highlights})
  const [urgent,unclear,routine]=decision.counts
  const pending=progress.topics?.some(({counts:c})=>c.pending||c.missing||c.more)
  const finished=site.tasks.length>0&&!remaining.length
  const lead=highlights[0]?.[1]
  let {heading,mode}=decision
  let advice
  if(urgent){
    advice=t(`Investigate now · ${urgent} possible policy ${urgent===1?'mismatch':'mismatches'}`,`建议优先调查 · ${urgent} 项行为可能与政策不一致`)
  }else if(decision.caution){
    advice=t('More evidence is needed before deciding whether to investigate.','暂时无法判断是否需要深入调查。')
  }else if(unclear){
    const other=routine?t(`, ${routine} ${routine===1?'needs':'need'} routine review`,`，${routine} 项常规核对`):''
    advice=t(`${unclear} ${unclear===1?'needs':'need'} evidence${other}. Investigate if questions remain after checking the records.`,
      `${unclear} 项需补充证据${other}。若补证后仍有疑点，再深入调查。`)
    if(lead?.topic==='数据保留')heading=t('Check when data and backups are deleted','先核对数据和备份是否按期删除')
  }else if(pending){
    mode='limited'
    heading=t('Review outstanding evidence','先核对尚未确认的材料')
    advice=t('Decide whether to investigate after checking the outstanding records.','材料尚未核实，补齐并核对后再决定是否调查。')
  }else if(finished){
    mode='closed'
    heading=t('All recorded tasks are marked resolved','已登记任务均已标记解决')
    advice=t('Check closure evidence before ending the review.','结案前请核对处理依据和复测结果。')
  }else if(remaining.length){
    advice=t('Routine review only. Investigate if the facts differ from the policy.','建议常规核对。若实际做法与政策不符，再深入调查。')
  }else{
    advice=t('No specific issue flagged. Confirm the scope before ruling out further investigation.','未发现明确的调查线索，请先确认检查范围。')
  }
  const confirmed=remaining.filter(x=>progress.reviews?.[x.key]?.outcome==='confirmed').length
  const waiting=remaining.filter(x=>progress.reviews?.[x.key]?.outcome==='needs_evidence').length
  if(confirmed){
    heading=t('Plan corrective action','安排整改')
    advice=t(confirmed+(confirmed===1?' confirmed issue needs action.':' confirmed issues need action.'),confirmed+' 项已确认问题仍需跟进。')
  }else if(waiting&&!urgent){
    heading=t('Collect supporting evidence','补充核查证据')
    advice=t(waiting+(waiting===1?' finding needs more evidence.':' findings need more evidence.'),waiting+' 项待补充证据。')
  }else if(finished&&!decision.caution&&!pending&&site.tasks.some(x=>dismissed(progress.reviews?.[x.key]))){
    heading=t('No findings awaiting action','暂无需要跟进的发现')
    advice=t('Review the recorded explanations and evidence before closing.','结案前请核对人工结论和相关证据。')
  }
  const meaning=confirmed&&!decision.caution?
    t('Agree on an owner, a deadline and a way to verify each fix.','请为每项整改明确责任人、截止日期和验收方法。'):
    finished&&!decision.caution?
    t('Task status alone does not confirm that fixes worked.','任务状态本身不能证明整改有效。'):
    reviewTakeaway(d,decision,lead)
  return {...decision,mode,heading,advice,meaning,highlights,remaining}
}

function resetTaskFilters(list,d){
  if(list.classList.contains('oneFinding'))list.showFinding(-1,false)
  const log=workLogs.get(d)
  if(log)log.filter=log.rank=log.page=''
  for(const select of list.querySelectorAll('.taskBar select')){
    select.value=''
    select.onchange()
  }
}
function revisionLabel(d,external=false){
  const s=d.supplement
  const state=s.verified?t('Applicability confirmed manually','已人工确认政策适用范围'):t('Applicability pending','政策适用范围待核实')
  let source=s.source_type==='pdf'?'PDF · '+d.policy.file_sha256.slice(0,12):d.policy.source
  if(external&&s.source_type==='notice'){
    try{source=new URL(source).hostname}catch{source=t('Policy URL','政策网址')}
  }
  return [state,source,t('Original visit #','原访问 #')+s.original.slice(0,10),
    t('Updated ','更新于 ')+new Date(s.updated).toLocaleString()].join(' · ')
}
function supplementPanel(card,d){
  if(d.demo||d.mode||!d.final_host||!/^[45]\./.test(d.version))return
  const link=d.supplement,root=link?.original||storedId
  const box=add(card,'div',null,'supplementBox')
  const action=(text,id,go)=>{
    const b=add(box,'button',text)
    b.type='button'
    b.id=id
    b.onclick=go
    return b
  }
  if(link){
    add(box,'strong',revisionLabel(d))
    add(box,'p',t('Only the main policy was updated. The visit, replies and remediation history remain in the original report. This is not a retest or a legal conclusion.','本版仅更新主页面政策。原报告保留访问记录、回复与整改历史。本次未复测，核实范围不代表合规结论。'))
    action(t('Open original','查看原报告'),'openOriginal',()=>openVisit({id:root}))
    if(!link.verified)action(t('Check applicability','核实适用范围'),'verifyPolicy',()=>policyDialog(d,root,true))
  }
  action(t('Supplement policy','补充政策'),'supplementPolicy',async()=>{
    if(!storedId){
      if(loadingHistory||busy)return
      const saved=await saveCurrent(true)
      if(!storedId||current!==d){
        if(current===d&&saved!==false&&el('notice').textContent){
          const foot=card.querySelector('.decisionFoot')
          const note=foot.querySelector('.saveError')||add(foot,'small',null,'saveError')
          note.setAttribute('role','alert')
          note.textContent=t('Could not save the original. Keep this tab open. ','原报告未保存，请先保留当前页面。')+el('notice').textContent
          note.tabIndex=-1
          note.focus()
        }
        return
      }
    }
    policyDialog(d,root||storedId,false)
  })
  if(root){
    const versions=add(box,'details')
    add(versions,'summary',t('Related versions','关联版本'))
    versions.ontoggle=async()=>{
      if(!versions.open)return
      versions.querySelector('div')?.remove()
      const rows=add(versions,'div')
      try{
        const list=await (await archiveRequest('/'+root+'/versions')).json()
        if(!list.length)add(rows,'small',t('No supplements yet.','暂无补充版本。'))
        for(const item of list){
          const b=add(rows,'button',new Date(item.updated).toLocaleString()+' · '+(item.verified?t('Confirmed','已核实'):t('Pending','待核实'))+' #'+item.id.slice(0,7))
          b.disabled=item.id===storedId
          b.onclick=()=>openVisit(item)
        }
      }catch{add(rows,'p',t('Could not read local history.','无法读取本机记录。'))}
    }
  }
}
function policyDialog(d,root,verify){
  const id=storedId
  const modal=add(document.body,'dialog')
  modal.id='policyDialog'
  modal.setAttribute('aria-labelledby','policyTitle')
  modal.onclose=()=>modal.remove()
  const head=add(modal,'div',null,'walkHead')
  add(head,'h2',verify?t('Check applicability','核实适用范围'):t('Supplement policy','补充政策')).id='policyTitle'
  const close=add(head,'button',t('Close','关闭'))
  close.onclick=()=>modal.close()
  add(modal,'p',d.final_host+' · '+new Date(d.started_utc).toLocaleString())
  add(modal,'p',t('This creates a new local version using the original visit. Replies and task progress stay with the original report.','将沿用原访问创建本地新版本。已有回复与整改进度保留在原报告中。'))
  const source=add(modal,'div'),preview=add(modal,'div'),message=add(modal,'p')
  message.setAttribute('role','status')
  const lock=value=>{
    close.disabled=source.inert=preview.inert=value
    modal.oncancel=e=>{if(value)e.preventDefault()}
  }
  function show(policy,raw,signature){
    preview.replaceChildren()
    add(preview,'strong',policy.source||'PDF · SHA-256 '+policy.file_sha256)
    if(policy.truncated||policy.empty_pages?.length||policy.status==='正文较短，可能仅为简介')
      add(preview,'p',t('Text may be incomplete. Compare with the original document.','正文可能不完整，请与原件核对。'),'alert')
    const text=add(preview,'pre',policy.text)
    text.tabIndex=0
    const label=add(preview,'label')
    const check=add(label,'input')
    check.type='checkbox'
    check.id='policyChecked'
    label.append(t('I checked the publisher, scope and effective date for this page at the time of the visit.','我已核对发布方、适用范围和生效日期，确认该政策适用于访问当时的页面。'))
    add(preview,'small',t('Extracted text is saved locally. The PDF file is not copied. Findings still need review.','提取的正文将保存在本机，不复制 PDF 原件。审计发现仍需人工复核。'))
    const save=add(preview,'button')
    save.id='applyPolicy'
    check.onchange=()=>{
      save.disabled=verify&&!check.checked
      save.textContent=verify?t('Save confirmed version','保存已核实版本'):check.checked?t('Reanalyse and save','重新分析并保存'):t('Reanalyse · Save as pending','重新分析 · 保存为待核实')
    }
    check.onchange()
    save.onclick=async()=>{
      if(current!==d||storedId!==id||loadingHistory||busy)return
      lock(true)
      message.textContent=t('Reanalysing locally…','正在本机重新分析…')
      let saved
      try{
        const r=await archiveRequest(verify?'/'+id+'/verify-policy':'/'+root+'/supplement',
          {method:'POST',headers:{'Content-Type':'application/json'},body:verify?undefined:JSON.stringify({raw,signature,verified:check.checked})})
        saved=await r.json()
        const next=await archiveRequest('/'+saved.id)
        installReport(await next.text(),next.headers.get('X-Review'),saved.id,evidenceImages)
        modal.close()
        switchMode(false)
        goTop()
        refreshHistory().then(archiveView).catch(()=>{})
      }catch{
        message.textContent=saved?t('Version saved. Open Saved reports.','新版本已保存，请从历史报告打开。'):t('Could not save. Reopen the original and check the source again.','保存失败。请重新打开原报告并重新核对来源。')
      }finally{lock(false)}
    }
  }
  function choose(pdf){
    source.replaceChildren()
    preview.replaceChildren()
    message.textContent=''
    const tabs=add(source,'div',null,'walkTabs')
    for(const [file,name] of [[false,t('Policy URL','政策网址')],[true,t('Local PDF','本地 PDF')]]){
      const tab=add(tabs,'button',name)
      tab.setAttribute('aria-pressed',String(file===pdf))
      tab.onclick=()=>{if(file!==pdf)choose(file)}
    }
    const label=add(source,'label',pdf?t('Searchable PDF · up to 10 MiB','可搜索的 PDF · 最大 10 MiB'):t('Authorized public policy URL','获授权的公开政策网址'))
    const input=add(label,'input')
    input.id='policySource'
    input.type=pdf?'file':'url'
    if(pdf)input.accept='application/pdf,.pdf'
    else input.placeholder='https://example.org/privacy'
    input.oninput=()=>{preview.replaceChildren();message.textContent='';read.disabled=false}
    if(!pdf)add(source,'small',t('Only open an authorized link. The policy site and its providers can see your network address.','仅使用获授权的链接。政策网站和资源提供方可见你的网络地址。'))
    const read=add(source,'button',t('Preview text','预览正文'))
    read.id='readPolicy'
    read.onclick=async()=>{
      preview.replaceChildren()
      const file=input.files?.[0]
      let url
      if(pdf){
        if(!file?.size||file.size>10485760){message.textContent=t('Choose a PDF up to 10 MiB.','请选择不超过 10 MiB 的 PDF。');return}
      }else{
        try{
          const value=input.value.trim()
          url=new URL(value.includes('://')?value:'https://'+value)
          if(!/^https?:$/.test(url.protocol)||!url.hostname.includes('.')||/[\\\s?#@]/.test(value)||url.username||url.password||url.href.length>2048)throw Error()
        }catch{message.textContent=t('Check the public URL. Omit credentials, ? and #.','请核对公开网址，去掉登录信息、问号和井号。');return}
      }
      lock(true)
      message.textContent=t('Reading policy…','正在读取政策…')
      try{
        const r=await fetch(pdf?'/pdf':'/audit',{method:'POST',headers:{'Content-Type':pdf?'application/pdf':'application/json'},
          body:pdf?file:JSON.stringify({url:url.href,policy_only:true,jurisdictions:[]})})
        if(!r.ok){
          const code=(await r.json().catch(()=>({}))).detail
          message.textContent=accessMessage(code)||(pdf?t('Use a searchable, unencrypted PDF of up to 100 pages.','请使用可搜索、未加密且不超过 100 页的 PDF。'):t('Check the link or use a local PDF.','请检查链接或改用本地 PDF。'))
          if(code==='http_429')read.disabled=true
          return
        }
        const raw=await r.text()
        show(JSON.parse(raw).policy,raw,r.headers.get('X-Review'))
        message.textContent=''
      }catch{message.textContent=t('Could not read the source. Original unchanged.','未能读取材料，原报告保持不变。')}
      finally{lock(false)}
    }
  }
  if(verify)show(d.policy)
  else choose(preferLocalPolicy(d.policy.error))
  modal.showModal()
}

// The four phases describe work, not an assessment of compliance.
function auditSteps(container,phase,documentOnly=false){
  container.replaceChildren()
  container.className='auditSteps transient'
  container.setAttribute('role','list')
  container.setAttribute('aria-label',t('Review steps','审计流程'))
  const names=[documentOnly?t('Choose policy','选择政策'):t('Enter site','输入网站'),
    documentOnly?t('Read text','读取正文'):t('Check site','自动检查'),t('Review findings','核实发现'),t('Prepare report','准备报告')]
  names.forEach((name,i)=>{
    const item=add(container,'span')
    item.setAttribute('role','listitem')
    if(i+1===phase)item.setAttribute('aria-current','step')
    const passed=i+1<phase
    if(passed)item.classList.add('passed')
    const marker=add(item,'b',passed?'✓':i+1)
    if(passed)marker.setAttribute('aria-label',t('Previous step','已进行的步骤'))
    item.append(name)
  })
}

// Read only aggregate counts for this saved version. Never infer manual sign-off.
const reviewedExports=new WeakMap()
function workChecklist(d,tasks,card,openTask){
  const key=storedId, link=d.supplement
  const questions=card.questions
  const panel=add(card,'details',null,'workChecklist transient')
  panel.id='workChecklist'
  const title=add(panel,'summary')
  const body=add(panel,'div')
  const documentOnly=['notice','pdf'].includes(d.mode)
  const focus=id=>{
    const node=el(id)
    if(!node)return
    node.tabIndex=-1
    node.focus({preventScroll:true})
    node.scrollIntoView({block:'start'})
  }
  function draw(records,unavailable=false){
    if(!panel.isConnected||current!==d||storedId!==key)return
    body.replaceChildren()
    for(const badge of report.querySelectorAll('[data-review-key]')){
      badge.textContent=reviewLine(records?.reviews?.[badge.dataset.reviewKey])
      badge.hidden=!badge.textContent
    }
    card.updateMeaning(records,unavailable||!!key&&!records)
    card.updateActions?.(records,unavailable)
    const rows=[]
    const row=(name,state,done,action)=>rows.push({name,state,done,action})
    const missing=(d.pages||[]).filter(page=>!page.report).length
    if(!documentOnly)row(d.demo?t('Simulated visit','模拟访问'):t('Page observations','页面观测'),
      missing?t(missing+' unavailable',missing+' 页未取得'):t('Collected','已取得'),!missing,()=>focus('evidence'))
    const coverage=d.comparison.coverage
    const full=coverage==='extracted'&&!d.pages?.some(x=>x.report&&x.report.comparison.coverage!=='extracted')
    row(t('Policy text','政策正文'),full?t('Extracted','已提取'):coverage==='missing'?t('Missing','未取得'):t('Check completeness','需检查完整性'),full,
      ()=>{
        if(coverage!=='extracted'&&el('supplementPolicy'))el('supplementPolicy').click()
        else if(d.policy.text){showTechnical(true);focus('original')}
        else focus('evidence')
      })
    if(!documentOnly&&!d.demo)row(t('Policy applicability','政策适用范围'),
      link?.verified?t('Confirmed manually','人工已确认'):link?t('Check the source','核实来源'):t('Check scope and date','核对范围和日期'),
      !!link?.verified,async()=>{
        if(el('verifyPolicy'))el('verifyPolicy').click()
        else if(!link&&d.policy.text&&d.policy.source&&/^[45]\./.test(d.version)){
          if(!key)await saveCurrent(true)
          if(storedId&&current===d)policyDialog(d,storedId,true)
        }else if(!d.policy.text&&el('supplementPolicy'))el('supplementPolicy').click()
        else{showTechnical(true);focus(d.policy.text?'original':'evidence')}
      })
    const topics=records?.topics||[]
    const pending=topics.find(x=>x.counts.pending)||topics.find(x=>x.counts.missing+x.counts.more)
    const materials=topics.reduce((n,x)=>n+Object.values(x.counts).reduce((a,b)=>a+b,0),0)
    const verified=topics.reduce((n,x)=>n+x.counts.verified,0)
    const resolved=tasks.filter(x=>records?.tasks[x.key]?.state==='resolved').length
    const openCount=tasks.filter(x=>stillOpen(x,records)).length
    const hasDismissals=tasks.some(x=>dismissed(records?.reviews?.[x.key]))
    const unknown=unavailable?t('Refresh to retry','刷新重试'):!key?t('Save to track','保存后跟进'):!records?t('Loading…','正在读取…'):''
    if(el('clientQuestions'))row(t('Client materials','客户材料'),unknown||(materials?t(verified+' of '+materials+' verified','已核实 '+verified+' / '+materials):t('None recorded','暂无登记')),
      !!materials&&verified===materials,()=>openCorrespondence(pending?.topic||topics[0]?.topic||''))
    if(tasks.length)row(t('Review tasks','核查任务'),unknown||(hasDismissals?t(openCount+' open','待跟进 '+openCount):t(resolved+' of '+tasks.length+' resolved','已解决 '+resolved+' / '+tasks.length)),
      !openCount,()=>{const list=el('taskList');list.open=true;resetTaskFilters(list,d);focus('taskList')})
    const reviewed=reviewedExports.has(d)&&!unavailable&&(!key||records)&&
      reviewedExports.get(d)===JSON.stringify(records||{topics:[],tasks:{}})
    row(t('Client report','客户报告'),reviewed?t('Last export reviewed here','本次已复核导出稿'):t('Review before export','导出前复核'),reviewed,()=>el('clientPrint').click())
    title.textContent=t('Work checklist','审计工作清单')+' · '+t(rows.filter(x=>x.done).length+' of '+rows.length+' items complete','已完成 '+rows.filter(x=>x.done).length+' / '+rows.length+' 项')
    if(d.demo)title.textContent=t('Example · ','示例 · ')+title.textContent
    add(body,'small',t('Work progress only. Missing records do not establish risk. Approval applies to one export.','仅反映工作进度。未登记不代表存在风险，交付确认仅对当次导出有效。'))
    for(const entry of rows){
      const button=add(body,'button')
      button.dataset.done=String(entry.done)
      add(button,'span',(entry.done?'✓  ':'○  ')+entry.name)
      add(button,'strong',entry.state+'  ›')
      button.onclick=unavailable&&entry.state===unknown?refresh:entry.action
    }
    const firstOpen=workOrder(d,tasks,records?.tasks,records?.reviews).find(({x})=>stillOpen(x,records))
    const label=card.querySelector('.nextHint strong')
    label.textContent=t('Next step','下一步')
    delete label.dataset.finding
    function highlight(){
      const {x,i,confirmed,waiting,overdue,due}=firstOpen
      const reason=confirmed?t('Confirmed issue','已确认问题'):waiting?t('More evidence needed','待补充证据'):priorityName(x.rank)
      const group=reportAdvice(d,x,taskChecks(questions,i)[0])
      label.dataset.finding=followupId(i)
      label.textContent=[t('Start with ','优先处理 ')+followupId(i),plainTaskTitle(d,x),reason,overdue?t('Overdue · Due ','已逾期 · 截止 ')+due:''].filter(Boolean).join(' · ')
      if(group)hint.textContent=t('Ask the '+group.owner+' for '+group.proof.charAt(0).toLowerCase()+group.proof.slice(1),'建议请'+group.owner+'提供'+group.proof)
      else hint.textContent=x.action
    }
    const total=card.querySelector('.reviewCount')
    total.textContent=unavailable?t('Saved progress unavailable','未能读取已保存的进度'):key&&!records?t('Loading progress…','正在读取进度…'):
      tasks.length?t(openCount+(openCount===1?' open task':' open tasks'),openCount+' 项待核实'):t('No tasks generated','未生成核查任务')
    if(key&&!records&&!unavailable){
      originalPrimary.disabled=true
      hint.textContent=t('Checking saved decisions…','正在核对已保存的结论…')
      return
    }
    if(unavailable){
      hint.textContent=t('Reload saved progress before deciding what remains.','先重新读取已保存的进度，再确认还有哪些任务。')
      guide(t('Reload progress','重新读取进度'),refresh)
    }else if(pending&&full&&!missing&&(!link||link.verified)&&firstOpen?.x.rank!==1&&!firstOpen?.confirmed&&!firstOpen?.overdue){
      hint.textContent=pending.counts.pending?t('Materials received. Check them before requesting more.','已收到材料，先核实内容，避免重复索取。'):t('Check which documents are still missing.','请核对哪些材料仍需客户补充。')
      guide(t('Review materials','核对材料'),()=>openCorrespondence(pending.topic))
    }else if(link&&!link.verified){
      hint.textContent=t('Check who published this policy and when it applied.','请核对政策发布方和生效日期。')
      promote(el('verifyPolicy'))
    }else if(!documentOnly&&!d.demo&&coverage!=='extracted'&&el('supplementPolicy')){
      hint.textContent=preferLocalPolicy(d.policy.error)?
        t('Ask for a searchable PDF. Add it to a new version and keep the original visit.','请客户提供可搜索的 PDF。补充后另存新版本，原访问记录保留。'):
        t('Ask for the official link or a searchable PDF. A new version keeps the original visit.','请客户提供政策直达链接或可搜索的 PDF。补充后另存新版本，原访问记录保留。')
      promote(el('supplementPolicy'))
    }else if(documentOnly&&!full){
      hint.textContent=t('Compare the extracted text with the complete original. Request a searchable copy if sections are missing.','请对照原件检查提取内容。若文字缺失，请索取可搜索的完整版本。')
      guide(t('Check extracted text','查看已提取的文字'),()=>{showTechnical(true);focus(el('original')?'original':'quotes')})
    }else if(d.pages?.some(x=>!x.report||x.report.comparison.coverage!=='extracted')){
      hint.textContent=t('Check which pages were missed. Ask the site owner for approved links or the applicable policy.','查看缺少证据的页面，请网站负责人提供获授权的链接或适用政策。')
      guide(t('View affected pages','查看未查完的页面'),()=>{showTechnical(true);focus('firstGap')})
    }else if(!full||d.partial&&!link){
      hint.textContent=t('Some evidence is missing. Check what was covered before deciding.','部分证据未取得，请先确认哪些内容还没检查。')
      guide(t('Check coverage','查看检查范围'),()=>{panel.open=true;focus('workChecklist')})
    }else if(firstOpen&&(firstOpen.confirmed||firstOpen.overdue||firstOpen.x.rank===1)){
      highlight()
      const task=records?.tasks[firstOpen.x.key]
      if(task?.retest)hint.textContent=t('Compare the retest with the original evidence before closing.','请先比对复测结果与原始证据，再决定是否结案。')
      else if(firstOpen.confirmed)hint.textContent=t('Check the owner, deadline and retest plan.','核对整改责任人、截止日期和复测安排。')
      else if(firstOpen.overdue)hint.textContent=t('Check progress with the owner and agree on a new date.','请向责任人核实进度，并确认下一次跟进日期。')
      else hint.textContent=t('Check the policy wording against the same feature and consent choice.','请在相同功能和同意选择下，对照政策原文核实。')
      const action=firstOpen.confirmed?t('Follow up','跟进整改'):firstOpen.overdue?t('Check progress','核对进度'):t('Review evidence','复核证据')
      guide(action,()=>openTask(firstOpen.i,true))
    }else if(reviewed){
      if(firstOpen){
        highlight()
        hint.textContent=t('For your next follow-up, review '+followupId(firstOpen.i)+'.',
          '还有事项需要跟进，建议先核对 '+followupId(firstOpen.i)+'。')
        guide(t('Review open task','查看待办事项'),()=>openTask(firstOpen.i,true))
      }else{
        hint.textContent=t('Return to the workspace to continue with another review.','可返回工作台，继续其他审计。')
        guide(t('Back to workspace','返回工作台'),()=>el('edit').click())
      }
    }else if(records&&!pending&&tasks.length&&!openCount&&full&&!missing){
      hint.textContent=hasDismissals?t('No open findings. Review the conclusions before sharing.','暂无待跟进事项，请在交付前复核结论。'):
        t('All recorded tasks are resolved. Check the report before sharing.','已记录的任务均已解决，请在交付前复核报告。')
      guide(t('Prepare report','准备报告'),()=>el('clientPrint').click())
    }else if(firstOpen&&records?.tasks[firstOpen.x.key]?.state==='active'){
      highlight()
      const ref=followupId(firstOpen.i)
      hint.textContent=records.tasks[firstOpen.x.key].retest?
        t('Compare the linked retest with the original evidence before closing '+ref+'.','关闭 '+ref+' 前，请对照复测报告与原始证据。'):
        t('Check progress on '+ref+'. If the change is ready, arrange a retest.','请确认 '+ref+' 的处理进度，完成修改后再安排复测。')
      guide(t('Continue ','继续处理 ')+ref,()=>openTask(firstOpen.i,true))
    }else if(firstOpen&&(resolved||firstOpen.x.rank===3||originalPrimary.id==='checkFirst')){
      highlight()
      const ref=followupId(firstOpen.i)
      hint.textContent=t('Start with '+ref+'. Check the evidence before deciding on a fix.','请先核对 '+ref+' 的依据，再决定是否需要整改。')
      guide(t('Review ','核实 ')+ref,()=>openTask(firstOpen.i,true))
    }else if(firstOpen){
      highlight()
    }else if(!tasks.length&&full){
      hint.textContent=t('No tasks surfaced. Confirm the scope before exporting.','未生成核查任务。请确认检查范围，再准备报告。')
      guide(t('Prepare report','准备报告'),()=>el('clientPrint').click())
    }
  }
  function promote(button){
    originalPrimary.classList.remove('nextPrimary')
    if(originalPrimary.id==='clientQuestions')originalPrimary.textContent=t('Client questions','客户核查清单')
    if(originalPrimary.id==='checkFirst'||!tasks.length)originalPrimary.hidden=true
    button.classList.add('nextPrimary')
    originalPrimary.before(button)
  }
  function guide(label,action){
    const button=add(originalPrimary.parentNode,'button',label,'nextPrimary')
    button.id='workNext'
    button.onclick=action
    promote(button)
  }
  const hint=card.querySelector('.nextHint span'),originalHint=hint.textContent
  const originalPrimary=card.querySelector('.nextPrimary')
  let sequence=0
  async function refresh(){
    const request=++sequence
    let records=null,failed=false
    if(key)try{records=await (await archiveRequest('/'+key+'/delivery')).json()}catch{failed=true}
    if(request!==sequence||!panel.isConnected)return
    card.querySelector('#workNext')?.remove()
    originalPrimary.hidden=false
    originalPrimary.disabled=false
    originalPrimary.classList.add('nextPrimary')
    hint.textContent=originalHint
    draw(records,failed)
  }
  panel.refresh=refresh
  panel.ontoggle=()=>{if(panel.open)refresh()}
  if(key)draw(null)
  refresh()
}

function decisionCard(d,site,anchor,ranks,openTask){
  const {tasks}=site
  const decision=decisionPlan(d,site)
  const {mode,heading,extent,caution}=decision
  const card=add(report,'section',null,'decision transient')
  el('reviewSteps').after(card)
  anchor(card,'decision',t('Decision brief','决策摘要'))
  card.dataset.mode=mode
  const top=add(card,'div',null,'decisionTop')
  add(top,'strong',t('EXECUTIVE SUMMARY','管理层摘要'))
  add(top,'span',(d.demo?t('Simulated · ','模拟数据 · '):'')+new Date(d.started_utc).toLocaleDateString(document.documentElement.lang))
  const headline=add(card,'h2',heading)
  const extentLine=add(card,'p',null,'decisionExtent')
  const count=add(extentLine,tasks.length?'button':'strong',null,'reviewCount')
  if(tasks.length){
    count.setAttribute('aria-controls','taskList')
    count.title=t('View all review tasks','查看全部核查任务')
  }
  add(extentLine,'span',extent)
  const advice=add(card,'p',null,'investigationAdvice')
  const verdicts=add(card,'p',null,'humanVerdict')
  const takeaway=add(card,'p',null,caution?'decisionCaution':'decisionMeaning')
  card.updateMeaning=(records,waiting)=>{
    const brief=managementBrief(d,site,records||{})
    verdicts.textContent=verdictSummary(records?.reviews)
    verdicts.hidden=!verdicts.textContent
    card.dataset.mode=brief.mode
    card.focusTitle=brief.heading
    const launch=el('clientQuestions')
    if(launch){
      const lead=brief.highlights[0]
      const check=lead&&!waiting?taskChecks(questions,lead[0])[0]:null
      launch.dataset.question=check?.key||''
      launch.textContent=check&&launch.classList.contains('nextPrimary')?
        t('Review first question','查看首项核查问题'):t('Client questions','客户核查清单')
    }
    headline.textContent=brief.heading
    advice.hidden=waiting
    advice.textContent=waiting?'':brief.advice
    takeaway.textContent=brief.meaning
  }
  supplementPanel(card,d)
  if(!d.supplement&&!d.demo&&!d.mode&&d.final_host&&d.comparison.coverage!=='extracted'){
    const gap=add(card,'div',null,'evidenceRecovery')
    add(gap,'p',t('Need to read the policy on its own? Save this visit first. A separate review will not update these findings.','只想单独阅读政策？请先保存访问记录。单独复核不会更新本次发现。'))
    const cause=accessMessage(d.policy.error)
    if(cause)add(gap,'small',cause)
    if(!storedId)add(gap,'button',t('Save this report','保存本次报告')).onclick=async()=>{
      if(loadingHistory||busy)return
      await saveCurrent(true)
      if(storedId)document.querySelector('.evidenceRecovery button')?.focus()
      else if(el('notice').textContent)el('notice').scrollIntoView({block:'center'})
    }
    else add(gap,'button',t('Review policy separately','单独复核政策')).onclick=()=>guidedReview.alternative(preferLocalPolicy(d.policy.error)?'pdf':'notice')
  }
  const chartPanel=add(card,'details',null,'chartPanel')
  add(chartPanel,'summary',t('View priority breakdown','查看优先级分布'))
  const breakdown=add(chartPanel,'div',null,'priorityChart')
  function drawChart(counts){
    breakdown.replaceChildren()
    const total=counts.reduce((a,b)=>a+b,0)
    const ring=add(breakdown,'div',null,'priorityRing')
    ring.setAttribute('aria-hidden','true')
    if(total){
      ring.style.setProperty('--first',100*counts[0]/total+'%')
      ring.style.setProperty('--second',100*(counts[0]+counts[1])/total+'%')
    }else ring.classList.add('empty')
    add(ring,'b',total)
    add(ring,'small',t(total===1?'task':'tasks','项任务'))
    const countsBox=add(breakdown,'div',null,'rankCounts')
    ranks.forEach((name,i)=>{
      const cell=add(countsBox,'div')
      cell.dataset.rank=i+1
      add(cell,'strong',counts[i])
      add(cell,'span','P'+(i+1)+' · '+name)
    })
  }
  const questions=followupGroups(d,tasks)
  card.questions=questions
  if(questions.length){
    const rows=add(card,'ol')
    actionViews(card,d,tasks,questions,rows,chartPanel,openTask)
    card.append(rows)
    if(!tasks.length)add(rows,'li',t('Some pages were unavailable. Confirm the approved entry points with the client.','部分页面未能访问，请向客户确认获授权的入口。'))
    let lastResolved
    card.refreshPriorities=records=>{
      const closed=new Set(tasks.filter(x=>!stillOpen(x,records)).map(x=>x.key))
      const key=JSON.stringify([[...closed],records?.reviews,records?.tasks])
      if(key===lastResolved)return
      lastResolved=key
      const open=tasks.filter(x=>!closed.has(x.key))
      drawChart([1,2,3].map(rank=>open.filter(x=>x.rank===rank).length))
      if(!tasks.length)return
      rows.replaceChildren()
      if(!open.length)add(rows,'li',t('See Priorities for reviewed tasks and evidence.','可在“整改顺序”中查看已复核的任务和证据。'))
      for(const [i,x] of decisionHighlights(d,tasks,records?.tasks,records?.reviews))drawHighlight(i,x,records?.reviews?.[x.key])
    }
    function drawHighlight(i,x,review){
      const row=taskRow(d,x.key)
      const checks=taskChecks(questions,i).map(group=>reportAdvice(d,x,group))
      const item=add(rows,'li')
      const desc=add(item,'div')
      const title=plainTaskTitle(d,x)
      const first=rows.children.length===1
      add(desc,'strong',title+(!first&&row?.requests?' · '+row.observed:''))
      add(desc,'small','A'+String(i+1).padStart(2,'0')+' · P'+x.rank,'decisionID')
      if(reviewLine(review))add(desc,'p',reviewLine(review),'humanVerdict')
      const rank=add(desc,'span',priorityName(x.rank),'plainRank')
      rank.dataset.rank=x.rank
      const explanation=first?desc:add(desc,'details',null,'findingDetails')
      if(!first)add(explanation,'summary',t('See why, who to ask and how to verify','查看原因、建议负责人和复核方法'))
      const impact=x.key.endsWith('coverage')?t('Missing sections may contain relevant terms.','缺失的部分可能包含关键条款。'):
          x.key.endsWith('wording')?t('Different pages may apply different terms.','不同页面可能适用不同条款。'):
          t('The wording alone cannot confirm what happens in practice. ','仅凭政策表述，无法确认实际执行情况。')+x.action
      const policyFact=x.key.endsWith('wording')?t('This page and the main page show different policy text.','本页与主页面的政策文字不同。'):x.reason
      const fact=row?findingSummary(row)[0]:policyFact
      const facts=add(explanation,'dl',null,'findingSummary')
      add(facts,'dt',t('What we found','发现了什么'))
      const observation=add(facts,'dd')
      if(row)evidenceMark(observation,'fact')
      observation.append(fact)
      add(facts,'dt',t('Why check','为什么要核实'))
      const reading=add(facts,'dd')
      if(x.assessment)evidenceMark(reading,x.assessment.level)
      reading.append(x.assessment?.reason||impact)
      for(const [index,group] of checks.entries()){
        const section=index?add(explanation,'details',null,'findingDetails'):explanation
        if(index)add(section,'summary',t('Also check · ','还需核实 · ')+group.title)
        const handoff=add(section,'dl',null,'handoff')
        add(handoff,'dt',t('Suggested lead','建议负责人'))
        add(handoff,'dd',group.owner,'leadTeam')
        add(handoff,'dt',t('Ask for','需要的材料'))
        add(handoff,'dd',group.proof,'proofHint')
        add(handoff,'dt',t('How to verify','如何确认解决'))
        add(handoff,'dd',group.retest,'verifyFix')
        const ask=add(section,'button',t('View client question','查看客户问题'),'askFinding')
        ask.onclick=()=>focusQuestion(group.key)
      }
      const jump=add(item,'button',t('Review evidence ↗','复核证据 ↗'))
      jump.setAttribute('aria-label',t('Open evidence for ','查看依据 · ')+title+' · A'+String(i+1).padStart(2,'0'))
      jump.onclick=()=>openTask(i,true)
    }
    card.append(chartPanel)
  }else chartPanel.remove()
  const foot=add(card,'div',null,'decisionFoot')
  if(caution)takeaway.after(foot)
  else{
    advice.after(foot)
    const context=add(card,'details',null,'briefContext')
    add(context,'summary',t('Why this matters','判断依据与局限'))
    context.append(takeaway)
    foot.after(context)
  }
  add(card,'small',t('Priority sets the order of review. Closing a task preserves the original evidence.','优先级只表示核查顺序。任务解决后仍保留原始证据。'))
  const hint=add(foot,'div',null,'nextHint')
  add(hint,'strong',t('Next step','下一步'))
  add(hint,'span',!tasks.length?t('Check source coverage before closing this review.','核对原文和覆盖范围后再结束审计。'):
    mode==='conflict'?t('Compare the first finding with the policy before asking the client.','先核对首项发现与政策原文，再向客户确认。'):
    mode==='limited'?t('Request the missing evidence before drawing conclusions.','先向客户索取缺失的材料，再判断。'):
    d.mode==='pdf'||d.mode==='notice'?t('Confirm how the policy works in practice with the policy owner.','请政策负责人确认条款在实际工作中如何执行。'):
    t('Check questions here. PDF is in step 4.','先核对客户问题。第 4 步准备 PDF。'))
  if(mode==='conflict'&&site.highlights.length){
    const first=add(foot,'button',t('Check first finding','核对首项发现'))
    first.id='checkFirst'
    first.className='nextPrimary'
    first.onclick=()=>openTask(site.highlights[0][0],true)
  }
  const more=tasks.length?count:add(foot,'button',t('Review sources','核对来源'))
  more.onclick=()=>{
    if(!tasks.length)showTechnical(true)
    const target=tasks.length?report.querySelector('.executive details'):el('quotes')
    if(tasks.length){
      resetTaskFilters(target,d)
      target.open=true
    }
    target.tabIndex=-1
    target.focus({preventScroll:true})
    target.scrollIntoView({block:'start'})
  }
}

// Keep source references and observed attempts separate from the reviewer’s decision.
function clientObservation(d,x,row){
  if(!row)return [x.reason,x.ref].filter((v,i,a)=>v&&a.indexOf(v)===i).join(' · ')
  const page=taskPage(d,x.key)
  if(row.cookies){
    const names=row.cookies.map(i=>['C'+(i+1),page?.cookies?.[i]?.name].filter(Boolean).join(' '))
    return t('Cookies saved in the browser · ','浏览器保存的 Cookie · ')+names.join(', ')
  }
  if(!row.requests)return x.ref
  const attempts=row.requests.map(i=>{
    const req=page?.third_party_attempts?.[i]
    const role={asset:t('load a file','加载文件'),init:t('get settings','读取设置'),
      events:t('send an activity record','发送行为记录'),sdk_api:t('purpose unknown','用途待核实')}[req?.role]
    const count=req?.count>1?' × '+req.count:''
    return ['R'+(i+1)+count,role,req?.blocked_by_guard&&t('blocked by the audit tool','审计工具已拦截')].filter(Boolean).join(' · ')
  })
  const basis=row.match_type==='domain'?t('Identified by the domain alone','仅依据域名推测'):
    row.citations.some(c=>c.scope==='named')?t('Named in the policy','政策提及服务名'):
    row.citations.some(c=>c.scope==='category')?t('Policy mentions the category only','政策仅提及服务类别'):''
  const provider=row.provider?t('Possible service · ','可能关联的服务 · ')+row.provider:''
  const source=!row.citations.length&&(row.coverage||page?.comparison?.coverage)==='extracted'?t('No matching clause found in the text reviewed.','在已读正文中未找到对应条款。'):''
  return [t('Connection attempted · ','尝试连接 · ')+row.observed,attempts.join(' / '),provider,basis,source].filter(Boolean).join(' · ')
}

// A reviewer selects a workflow to test. It is never inferred from a URL or treated as a visit.
function reportScenarios(){
  return {
    checkout:{name:t('Checkout','购物结账'),steps:t('cart review and order confirmation','查看购物车和确认订单'),data:t('order references and delivery details','订单编号和配送信息'),feature:t('cart or payment','购物车或支付')},
    account:{name:t('Account access','注册与登录'),steps:t('opening the sign-in form and completing sign-in','打开登录页和登录成功'),data:t('account identifiers and sign-in status','账号标识和登录状态'),feature:t('sign-in or account security','登录或账号安全')},
    enquiry:{name:t('Contact form','咨询表单'),steps:t('opening and submitting the contact form','打开和提交咨询表单'),data:t('contact details and message text','联系方式和留言内容'),feature:t('form validation or message delivery','表单校验或留言发送')},
    booking:{name:t('Appointment booking','预约服务'),steps:t('choosing a time and confirming a booking','选择时段和确认预约'),data:t('booking references and appointment times','预约编号和预约时间'),feature:t('availability or booking confirmation','时段查询或预约确认')},
    content:{name:t('Content browsing','内容浏览'),steps:t('opening an article and playing embedded media','打开文章和播放嵌入媒体'),data:t('article URLs and viewing history','文章网址和浏览记录'),feature:t('content delivery or media playback','内容加载或媒体播放')}
  }
}

// Use only this page’s evidence IDs. The executive summary never receives raw URLs or cookie values.
function reportAdvice(d,x,group,scenario){
  const row=taskRow(d,x.key)
  if(!group||!row||['source','conflict','versions'].includes(group.key))return group
  const page=taskPage(d,x.key)
  if(page?.comparison?.coverage!=='extracted'||(row.coverage&&row.coverage!=='extracted')||page.policy?.truncated||page.policy?.empty_pages?.length||
    ((page.policy?.selection==='manual'||page.supplement)&&!page.supplement?.verified))return group
  const advice={...group}
  const ids=(x.evidenceIds||[]).filter(id=>/^[RCL]\d+$/.test(id))
  const refs=[...new Set(ids)].slice(0,3).join(', ')
  const step=scenario?.steps
  const data=scenario?.data
  if(row.requests?.length){
    const requests=row.requests.map(i=>page.third_party_attempts?.[i])
    const blocked=requests.every(r=>r?.blocked_by_guard)
    const events=requests.some(r=>r?.role==='events'&&!r.blocked_by_guard)
    const resources=requests.every(r=>['init','asset'].includes(r?.role))
    if(blocked){
      advice.proof=t('A test record showing what the site itself blocks under the same consent choice.','相同同意选择下，网站自身拦截行为的测试记录。')
      advice.question=t('Which control on the site would stop this attempt without the audit tool?','没有审计工具介入时，网站依靠什么措施阻止这类尝试？')
      advice.retest=t('The audit tool blocked the attempt. Check the site’s own controls in an authorized test environment and record the result separately.','本次由审计工具拦截。请在获授权的测试环境中单独验证网站自身的控制措施，记录结果。')
      advice.fix=t('Check the site’s own controls and correct any confirmed gaps. The audit tool’s block cannot verify the fix.','检查网站自身的控制措施并修正已确认的缺口。审计工具的拦截记录不能用来验收整改。')
    }else if(group.key==='provider'){
      advice.proof=step?t('A supplier list showing whether this address supports '+scenario.feature+'.','供应商清单，注明该地址是否用于'+scenario.feature+'。'):
        t('The supplier record for this address and the feature that triggers the connection.','该地址对应的供应商记录及触发连接的网站功能。')
      if(step)advice.fix=t('Document who operates the address and whether it supports '+scenario.feature+'. Disable unnecessary connections in testing and verify the feature still works.','补全地址运营方及其是否用于'+scenario.feature+'的记录。在测试环境中停用不必要的连接，确认相关功能仍可使用。')
      advice.question=t('Which feature initiates this connection, and who operates the destination?','哪个功能触发了这次连接？目标地址由谁运营？')
      advice.retest=step?t('Compare '+step+'. Record when the address first appears and confirm its operator against the supplier list.','对比'+step+'两个环节，记录该地址首次出现的时点，并对照供应商清单确认运营方。'):
        t('Match the address to the supplier list. Repeat the visit with the suspected feature disabled in a test environment and compare connections.','对照供应商清单确认地址归属。在测试环境中暂时关闭相关功能，复测该连接是否仍出现。')
    }else if(resources){
      advice.fix=t('Correct when the tool loads under the agreed settings. Check loading and data transmission separately.','按确认的设置调整工具加载时机，分别检查工具加载和数据发送。')
      advice.proof=t('Separate records for loading the tool and sending activity data.','工具加载记录和行为数据发送记录，分开列示。')
      advice.question=t('After loading the tool, did the page try to send any activity records?','加载工具后，页面是否尝试发送行为记录？')
      advice.retest=t('Check for a later attempt to send activity data. Loading files or settings alone does not show that activity was sent.','检查后续是否尝试发送行为数据。仅加载文件或读取设置，无法证明已发送行为数据。')
    }else if(events||group.key==='tracking'){
      advice.proof=t('A redacted list of fields and consent settings for the recorded attempts.','相关请求的字段清单和同意设置，请移除个人信息。')
      advice.question=step?t('Could these requests include '+data+'?','这些请求是否可能包含'+data+'？'):group.question
      advice.retest=step?t('Compare '+step+' with test data. Check whether requests include '+data+' and whether consent settings permit those fields.','使用测试数据对比'+step+'两个环节。核对请求是否包含'+data+'，并检查同意设置是否允许发送这些字段。'):
        events?t('Compare the attempted activity fields before a choice and after rejection. Verify receipt separately using a redacted service record.','对比选择前和拒绝后尝试发送的行为字段，另用脱敏的服务端记录核实是否送达。'):group.retest
      if(step)advice.fix=t('Remove any unapproved '+data+' from analytics and verify the revised field list using test data.','若分析请求中包含未经批准的'+data+'，请移除相关字段，并用测试数据复核。')
    }else if(step){
      advice.fix=t('Correct the documented purpose or settings for '+scenario.feature+' and verify the change with test data.','修正'+scenario.feature+'相关的用途说明或设置，并用测试数据验收。')
      advice.question=t('Is this service needed for '+scenario.feature+'?','这项服务是否用于'+scenario.feature+'？')
      advice.retest=t('Compare connections during '+step+'. Match each use to a documented purpose and the applicable policy clause.','对比'+step+'时的连接记录，逐项核对登记用途和适用条款。')
    }
  }else if(row.cookies?.length&&(!step||row.cookies.every(i=>page.cookies?.[i]?.purpose_hint==='security'))){
    const cookies=row.cookies.map(i=>page.cookies?.[i])
    const hints=new Set(cookies.map(c=>c?.purpose_hint||'unknown'))
    if(hints.size===1&&hints.has('preferences')){
      advice.question=t('Does the saved choice still apply after a new visit?','重新访问时，网站是否仍遵循已保存的选择？')
      advice.proof=t('A record of the selected preference and the behavior after reopening the page. Omit cookie values.','用户选择与重新打开页面后的行为对照，请勿提供 Cookie 值。')
      advice.retest=t('The name suggests a saved choice. Refuse optional cookies, reopen the page and check both the displayed preference and actual requests.','名称提示可能用于保存偏好。拒绝可选 Cookie 后重新打开页面，分别核对显示的选择和实际连接。')
    }else if(hints.size===1&&hints.has('security')){
      advice.question=t('Which protection depends on this cookie?','哪项安全措施需要这个 Cookie？')
      advice.proof=t('The security feature description, expiry setting and any secondary uses. Omit values.','安全功能说明、到期设置及其他用途，请省略 Cookie 值。')
      advice.retest=t('The name suggests a security function. Confirm the purpose and expiry with the security team before changing settings.','名称提示可能用于安全防护。调整设置前，请安全团队核实具体用途和有效期。')
      advice.fix=t('Correct any confirmed secondary use while preserving the security function. Verify both in a test environment.','修正已确认的不当附加用途，保留必要的安全功能，并在测试环境中分别验收。')
    }else if([...hints].every(h=>['analytics','marketing'].includes(h))){
      advice.question=t('Are these cookies actually used for measurement or advertising? When are they first set?','这些 Cookie 是否实际用于统计或广告？首次写入发生在什么时候？')
      advice.proof=t('A redacted timeline of consent choices, cookie creation and related connections.','脱敏时间记录，包括用户选择、Cookie 写入和相关连接。')
      advice.retest=t('The names suggest analytics or advertising. Check actual use, then compare first appearance before a choice, after refusal and on return.','名称提示可能与统计或广告有关。请先核实用途，再对比选择前、拒绝后和再次访问时的写入情况。')
    }else if(cookies.some(c=>c?.cross_site)){
      advice.question=t('Who controls each external cookie domain, and what feature needs it?','外部 Cookie 所属域名由谁管理？哪个功能需要它？')
      advice.proof=t('A mapping of cookie domains to providers, features and expiry settings. Omit values.','Cookie 域名、服务商、功能和有效期对照表，无需提供值。')
      advice.retest=t('Match each external domain to its operator. Repeat the visit with optional cookies refused and compare which domains remain.','核对各外部域名的运营方。拒绝可选 Cookie 后复测，比较仍出现的域名。')
    }else if(hints.has('unknown')){
      advice.retest=t('Identify which feature writes each cookie. Repeat the same action in a fresh browser session and compare names and lifetimes without recording values.','请确认各 Cookie 由哪个功能写入。使用新的浏览器会话重复同一操作，比较名称和有效期，无需记录值。')
    }
  }else if(row.topic==='数据保留'&&!step&&row.citations?.length){
    const multiple=new Set(row.citations.map(c=>c.line)).size>1
    advice.question=multiple?t('Which data does each quoted retention rule cover? Do any exceptions apply?','各处引用的保存条款分别适用于哪些数据？有哪些例外？'):
      t('When does the stated period start, and does it include backups?','引文中的保存期限从何时起算？是否也适用于备份？')
    advice.retest=multiple?t('Map each clause to a data type before comparing deletion records. Check exceptions and backup expiry separately.','请先将各条款对应到具体数据类型，再核对删除记录。分别检查例外条件和备份到期时间。'):
      t('Compare the quoted rule with deletion records for one sample. Check the start date and confirm when backups expire.','抽查一条记录，对照引文核实起算日期、实际删除日期和备份到期时间。')
  }else if(row.cookies?.length&&step){
    advice.fix=t('Adjust the timing and lifetime of optional cookies used for '+scenario.feature+'. Verify the feature still works after refusal.','调整'+scenario.feature+'涉及的可选 Cookie 的写入时间和有效期，复测拒绝后相关功能能否使用。')
    advice.proof=t('Cookie names and lifetimes at each step, without values.','各环节的 Cookie 名称和有效期，无需提供值。')
    advice.question=t('Which cookies are needed for '+scenario.feature+'?','哪些 Cookie 是'+scenario.feature+'所必需的？')
    advice.retest=t('Compare cookie names and lifetimes during '+step+' before and after refusing optional cookies. Confirm necessity with the feature owner.','分别在拒绝可选 Cookie 前后，对比'+step+'时的 Cookie 名称和有效期，请功能负责人确认必要性。')
  }else if(row.topic==='数据保留'&&step){
    advice.fix=t('Align deletion and backup expiry for '+data+' with the approved schedule. Verify one completed cycle.','按批准的期限表调整'+data+'的删除计划和备份到期设置，并核实一次完整删除记录。')
    advice.question=t('Does the retention clause cover '+data+'? When does the period start?','这项保存期限是否适用于'+data+'？从何时起算？')
    advice.proof=t('A retention schedule covering '+data+' and a redacted deletion record.','涉及'+data+'的保存期限表及脱敏删除记录。')
    advice.retest=t('Check whether the quoted period applies to '+data+'. If so, verify the start date and deletion of a sample record and its backups.','先确认引文中的期限是否适用于'+data+'。如适用，抽查一条记录的起算日期及其在主系统和备份中的删除情况。')
  }
  if(refs){
    advice.retest=refs+' · '+advice.retest
    advice.fix=refs+' · '+advice.fix
  }
  return advice
}

function clientReport(d,locationOf,actions,anchor){
  const pdf=d.mode==='pdf', site=sitePlan(d,locationOf), tasks=site.tasks
  site.highlights=decisionHighlights(d,tasks)
  const fields=clientFields.get(d)||{}
  clientFields.set(d,fields)
  const names={client:t('Client','客户名称'),project:t('Project','项目名称'),author:t('Prepared by','编制人或机构'),reference:t('Reference','报告编号')}
  const panel=add(report,'details',null,'clientPanel')
  actions.after(panel)
  panel.open=!!fields.open
  panel.ontoggle=()=>{fields.open=panel.open}
  add(panel,'summary',t('Client details & PDF options','客户信息与 PDF 设置'))
  const form=add(panel,'div',null,'clientGrid')
  const inputs=[]
  for(const [key,name] of Object.entries(names)){
    const labelNode=add(form,'label',name)
    const input=add(labelNode,'input')
    input.id='client-'+key
    input.maxLength=key==='client'?100:key==='project'?80:64
    input.autocomplete='off'
    input.spellcheck=false
    input.value=fields[key]||''
    input.oninput=()=>{fields[key]=input.value}
    inputs.push(input)
  }
  const profile=storedId&&d.engagement?projectData.clients?.find(c=>c.id===d.engagement.client):null
  const visit=profile?.archive.find(a=>a.id===storedId&&a.project===d.engagement.project)
  if(visit){
    const fill=add(panel,'button',t('Use client and site names','填入客户和网站名称'),'fillProfile')
    fill.onclick=()=>{
      for(const [key,value] of [['client',profile.name],['project',visit.name]]){
        const input=el('client-'+key)
        if(!input.value.trim()&&value.length<=input.maxLength){input.value=value;input.oninput()}
      }
      inputs.find(input=>!input.value.trim())?.focus()
    }
  }
  let include
  if(Object.keys(evidenceImages).length){
    const option=add(panel,'label')
    include=add(option,'input')
    include.type='checkbox'
    include.id='includeShots'
    option.append(t('Include all previewed screenshots in this full PDF once. Check for personal data first.','仅本次完整 PDF 加入全部预览截图。请先检查个人信息。'))
  }
  const mode=add(panel,'label')
  const short=add(mode,'input')
  short.type='checkbox'
  short.id='summaryOnly'
  short.checked=!!fields.short
  short.onchange=()=>{fields.short=short.checked;if(include){include.checked=false;include.disabled=short.checked}}
  if(include)include.disabled=short.checked
  mode.append(t('Executive summary only · omit evidence appendix','仅管理层摘要，省略证据附录'))
  add(panel,'p',t('Optional details appear only in the client report. Check excerpts and identifiers before downloading. The local app creates the PDF without saving a copy to history.','选填信息仅用于本份客户报告，不写入历史或 JSON。请先核对摘录和标识信息，再在本机下载 PDF。'))
  add(panel,'button',t('Clear client details','清空客户信息')).onclick=()=>inputs.forEach(input=>{input.value='';input.oninput()})
  const ranks=[1,2,3].map(priorityName)
  const legend=t('P1 · Apparent contradiction   /   P2 · Missing evidence or unclear scope   /   P3 · Routine validation',
    'P1 · 表述与观测可能冲突　/　P2 · 证据不足或范围待核实　/　P3 · 常规验证')
  const scope=scopeText(d)||(d.pages?t('Unique counts across visited pages. Tasks retain page context.','各项观测跨页去重，任务按页面分别核查。'):pdf?t('Text review only. No website visit or browser observations.','仅复核文档文字，未访问网站或观测浏览器行为。'):
    t('This report covers one visit. A connection attempt does not prove the recipient received or used data.','本报告仅涵盖一次访问。尝试连接不能证明对方已收到或使用数据。'))
  const limit=t('Priorities guide follow-up. This report does not determine legal compliance.','优先级仅用于安排核查顺序，本报告不作法律合规认定。')
  const coverageLabel=({extracted:d.supplement?.verified?t('Applicability confirmed','适用范围已核实'):t('Text extracted. Confirm which pages it covers.','已提取，请核对适用范围。'),
    partial:t('Incomplete text','正文不完整'),short:t('Short text · check source','正文较短 · 核对来源'),
    missing:t('No text available','无可用正文')})[d.comparison.coverage]||t('Check source manually','人工核对来源')
  const taskId=i=>'A'+String(i+1).padStart(2,'0')
  function executive(root,print,progress={},scenario){
    const decision=print?managementBrief(d,site,progress):null
    const highlights=print?decision.highlights:site.highlights
    if(print){
      add(root,'h2',d.pages?t('Site review priorities','所选页面核查优先级'):t('Executive summary','管理层摘要'))
      const {remaining}=decision
      const reviewed=verdictSummary(progress.reviews)
      if(reviewed)add(root,'p',t('Human review · ','人工复核 · ')+reviewed,'humanVerdict')
      add(root,'p',decision.extent,'reviewExtent')
      if(scenario)add(root,'p',t('Reviewer-selected scenario for follow-up · '+scenario.name+'. Suggested checks do not establish that these steps occurred.','复核人指定的后续核查场景 · '+scenario.name+'。以下建议不代表本次访问已执行这些操作。'),'coverageLabel')
      add(root,'p',d.pages?site.coverage:t('Source coverage · ','政策正文 · ')+coverageLabel,'coverageLabel')
      const lead=add(root,'div',null,'leadAction')
      lead.dataset.mode=decision.mode
      add(lead,'strong',decision.heading)
      add(lead,'div',decision.advice,'investigationAdvice')
      add(lead,'div',decision.meaning)
      if(remaining.length){
        const distribution=add(root,'div',null,'riskReadout')
        printBar(distribution,decision.counts,remaining.length)
        const counts=add(distribution,'div',null,'rankCounts')
        ranks.forEach((name,i)=>{
          const cell=add(counts,'div')
          add(cell,'strong',String(decision.counts[i]))
          add(cell,'span','P'+(i+1)+' · '+name)
        })
        add(distribution,'p',t('Open items by priority','待跟进事项按优先级统计'),'rankLegend')
      }
    }else{
      add(root,'h2',t('What to request and who to ask','向谁核实、索取什么材料'))
      add(root,'p',d.pages?site.coverage:t('Source coverage · ','政策正文 · ')+coverageLabel,'coverageLabel')
      add(root,'p',legend,'rankLegend')
    }
    if(!tasks.length&&!print)add(root,'p',t('No tasks generated. Check source coverage manually.','未生成任务，请人工核实原文覆盖范围。'))
    if(highlights.length){
      const groups=print?followupGroups(d,tasks):[]
      if(print)add(root,'h3',t('Who should act next','建议分工'))
      for(const [i,x] of highlights){
        const line=add(root,'div',null,'firstTask')
        const promptRow=taskRow(d,x.key)
        let heading=x.title+' · '+x.reason
        if(promptRow?.status==='服务未识别') heading=plainTaskTitle(d,x)+' · '+t('Identify the operator','确认地址由谁运营')
        if(promptRow?.status==='所分析文本未匹配') heading=x.title+' · '+t('Find the relevant clause','查找对应的政策条款')
        if(print){
          const review=progress.reviews?.[x.key]
          const confirmed=review?.outcome==='confirmed'
          const status=reviewLine(review)||(x.assessment&&evidenceLabel(x.assessment.level))
          add(line,'strong',[taskId(i),plainTaskTitle(d,x),status].filter(Boolean).join(' · '))
          const first=reportAdvice(d,x,taskChecks(groups,i)[0],scenario)
          const owner=first?.owner||t('Policy owner','政策负责人')
          const reading=add(line,'p')
          add(reading,'span',owner+' · ','taskRole')
          if(confirmed){
            reading.append(first?.retest||x.action)
          }else if(first&&i===highlights[0][0]){
            add(reading,'span',t('Suggested evidence · ','建议核对材料 · ')+first.proof,'firstEvidence')
          }else reading.append(first?.question||x.action)
        }else{
          add(line,'strong',taskId(i)+'   /   '+priorityName(x.rank)+'   /   '+heading)
        }
        if(!print&&promptRow){
          if(promptRow.requests)add(line,'div',promptRow.observed,'promptHost')
          showPrompt(line,promptRow)
        }else if(!print)add(line,'p',x.action)
        if(!print)add(line,'button',t('Evidence','查看依据'),'trace').onclick=()=>openTask(i)
      }
    }
    add(root,'p',print&&(pdf||d.mode==='notice')?limit:scope+' '+limit,'scopeNote')
  }
  function evidence(root,reviews={},records={},scenario){
    const client=root.classList.contains('appendix')
    const groups=client?followupGroups(d,tasks):[]
    tasks.forEach((x,i)=>{
      const review=reviews[x.key]
      const item=add(root,'div',null,'caseItem')
      add(item,'strong',taskId(i)+'   /   P'+x.rank+'   '+(client?plainTaskTitle(d,x):x.title+' · '+x.reason))
      if(client){
        const observation=clientObservation(d,x,taskRow(d,x.key))
        if(observation)add(item,'p',observation,'caseRef')
      }
      if(reviewLine(review))add(item,'p',reviewLine(review)+' · '+review.updated.slice(0,10)+' UTC','humanVerdict')
      if(x.assessment){
        const reading=add(item,'p')
        if(reviewLine(review)||records[x.key]?.state==='resolved')add(reading,'span',t('Original assessment · ','原始判断 · '))
        evidenceMark(reading,x.assessment.level)
        reading.append(x.assessment.reason)
      }
      if(!client&&x.ref)add(item,'p',x.ref,'caseRef')
      for(const q of x.quotes)add(item,'blockquote',q)
      if(client){
        const record=records[x.key]
        if(dismissed(review))add(item,'p',t('No corrective action recommended after review.','人工复核后，本项无需整改。'))
        else if(record?.state==='resolved')add(item,'p',record.retest?
          t('Marked resolved. A retest is linked. Check its result before closing the review.','已标记解决。已关联复测，请在结案前核对结果。'):
          t('Marked resolved. No retest is linked. Check the supporting evidence before closure.','已标记解决，尚未关联复测。请在结案前核对处理依据。'))
        else{
          const group=reportAdvice(d,x,taskChecks(groups,i)[0],scenario)
          const confirmed=review?.outcome==='confirmed'
          const action=confirmed?group?.fix:group?.retest
          const owner=group?.owner||t('Policy owner','政策负责人')
          add(item,'p',owner+' · '+(action||x.action),'taskRole')
        }
      }else if(!dismissed(review))add(item,'p',t('Next step · ','下一步 · ')+x.action)
      if(x.topic)add(item,'span',t('Review if applicable · ','适用时复核 · ')+control(x.topic).refs,'caseRef')
    })
  }
  const summary=add(report,'div',null,'executive')
  executive(summary,false)
  const list=add(summary,'details')
  list.hidden=!tasks.length
  add(list,'summary',t('Review findings, remediation & retests','人工复核、整改与复测')+' ('+tasks.length+')')
  evidence(list)
  remediation(list,d,tasks)
  function openTask(i,focus=false){
    const target=list.querySelectorAll('.caseItem')[i]
    if(focus||list.classList.contains('oneFinding')){
      list.open=true
      if(list.showFinding){list.showFinding(i);return}
      list.dataset.deskKey=tasks[i].key
    }else delete list.dataset.deskKey
    if(!storedId)list.dataset.focusTask=tasks[i].key
    if(target.hidden||!list.querySelector('#taskRank'))resetTaskFilters(list,d)
    list.open=true
    target.tabIndex=-1
    target.focus({preventScroll:true})
    target.scrollIntoView({block:'center'})
  }
  decisionCard(d,site,anchor,ranks,openTask)
  setupFollowup(d,tasks,openTask,summary)
  const foot=el('decision').querySelector('.decisionFoot')
  if(!foot.querySelector('button')){
    const review=add(foot,'button',t('Review tasks','查看核查任务'))
    review.onclick=()=>el('decision').querySelector('.reviewCount').click()
  }
  const primary=foot.querySelector('.nextPrimary')||el('clientQuestions')||foot.querySelector('button')
  primary.classList.add('nextPrimary')
  foot.querySelector('.nextHint').after(primary)
  function setClient(meta,value){
    let cell=meta.querySelector('.exportName')
    if(!value){cell?.remove();return}
    if(!cell){
      cell=add(meta,'div',null,'exportName')
      meta.prepend(cell)
      add(cell,'small',names.client)
      add(cell,'div')
    }
    cell.lastElementChild.textContent=value
  }
  function buildPaper(data,rows,includeProfile=false,summaryOnly=false,exportClient,scenario){
    const paper=document.createElement('div')
    paper.className='delivery'
    const kind=d.mode==='notice'?t('POLICY ONLY','仅复核政策'):d.assisted?t('ASSISTED','人工辅助'):d.partial?t('PARTIAL','部分报告'):d.demo?t('SIMULATED EXAMPLE','模拟示例'):pdf?t('DOCUMENT REVIEW','文档复核'):t('WEBSITE REVIEW','网站观测')
    const badge=d.demo&&d.partial?t('SIMULATED · PARTIAL','模拟示例 · 部分报告'):kind
    coverBand(paper,d.version,badge,t('Privacy review','隐私审计报告'),
      (pdf?t('Local PDF','本地 PDF'):d.final_host)+'   /   '+new Date(d.started_utc).toISOString().slice(0,19).replace('T',' ')+' UTC')
    if(d.supplement){
      add(paper,'p',revisionLabel(d,true),'scopeNote')
      add(paper,'p',t('Reanalysis of the original visit, not a retest. Confirmation covers policy applicability only.','本版基于原访问重新分析，未进行复测。人工核实仅涉及政策适用范围。'),'scopeNote')
    }
    const meta=add(paper,'div',null,'paperMeta')
    setClient(meta,includeProfile?profile.name:exportClient)
    for(const [key,name] of Object.entries(names)){
      if(key==='client')continue
      const value=fields[key]?.trim()
      if(value){
        const cell=add(meta,'div')
        add(cell,'small',name)
        add(cell,'div',value)
      }
    }
    executive(paper,true,data,scenario)
    deliverySection(paper,rows,tasks,data.tasks,summaryOnly,data.reviews)
    if(!summaryOnly){
      const appendix=add(paper,'div',null,'appendix')
      add(appendix,'h2',t('Action plan & evidence','整改核查计划与证据'))
      add(appendix,'p',d.mode==='notice'?t('Line numbers refer to the extracted notice.','行号对应提取的政策正文。'):pdf?'PDF SHA-256 · '+d.policy.file_sha256:
        t('R marks a connection attempt, C a browser cookie and L a line in the policy text.','R 表示尝试连接的记录，C 表示浏览器保存的 Cookie，L 表示政策正文行号。'))
      const record=add(appendix,'div',null,'sourceRecord')
      add(record,'strong',t('Evidence record','证据记录'))
      let source=''
      try{source=new URL(d.policy.source).hostname}catch{}
      if(source&&!pdf)add(record,'p',t('Policy website · ','政策来源网站 · ')+source)
      if(d.mode==='notice')add(record,'p',d.policy.source)
      else add(record,'p',t('Comparison rules · ','对照规则 · ')+d.comparison.version+'   /   '+t('Service catalog · ','服务目录 · ')+d.services.version)
      if(d.supplement){
        add(record,'p',t('Original report SHA-256 · ','原报告 SHA-256 · ')+d.supplement.original)
        add(record,'p',t('Policy acquired · ','政策取得时间 · ')+d.supplement.acquired)
        if(d.policy.file_sha256)add(record,'p','PDF SHA-256 · '+d.policy.file_sha256)
      }
      if(d.policy.sha256)add(record,'p',t('Extracted text SHA-256 · ','提取正文 SHA-256 · ')+d.policy.sha256)
      if(d.policy.sha256)add(record,'p',t('Compare this code with the saved record to check whether the extracted text has changed.','将此校验码与留存记录对照，可检查提取的正文是否变化。'))
      evidence(appendix,data.reviews,data.tasks,scenario)
      followUpSheet(appendix,tasks.map(x=>({...x,...data.tasks[x.key],review:data.reviews?.[x.key]})),d)
      if(d.pages||include?.checked)pageAppendix(paper,site.pages,include?.checked)
    }
    return paper
  }
  function printClient(){
    el('printReturn')?.remove()
    const id=storedId
    const log=workLogs.get(d)
    if(log?.saving||log?.running)return
    if(log?.focusKey&&log.drafts.size){
      const index=tasks.findIndex(x=>log.drafts.has(x.key)||log.drafts.has('review/'+x.key))
      openTask(index,true)
      return
    }
    if([...(log?.drafts.keys()||[])].some(k=>k.startsWith('review/'))){
      const item=el('taskList')
      item.open=true
      resetTaskFilters(item,d)
      const button=item.querySelector('.saveReview:not(:disabled)')
      const hint=button?.closest('.reviewEditor')?.querySelector('small')||el('notice')
      hint.textContent=t('Save your review before preparing the client PDF.','请先保存复核结论，再准备客户 PDF。')
      button?.focus()
      return
    }
    reviewDelivery({
      groups:followupGroups(d,tasks),tasks,short:!!fields.short,reviewer:fields.author||'',
      drafts:!!workLogs.get(d)?.drafts.size,
      load:async()=>id?(await archiveRequest('/'+id+'/delivery')).json():{topics:[],tasks:{}},
      clientName:visit&&!fields.client?.trim()?profile.name:'',clientDraft:fields.client||'',
      scenarios:!d.mode&&tasks.some(x=>taskRow(d,x.key))?reportScenarios():null,
      build:buildPaper,
      updateClient:(paper,value)=>setClient(paper.querySelector('.paperMeta'),value),
      send:(paper,_window,records,filename)=>{
        reviewedExports.set(d,JSON.stringify(records))
        el('workChecklist')?.refresh()
        if(include)include.checked=false
        function returnToResults(){
          if(current!==d||editing||!btn.isConnected)return
          const notice=el('printReturn')||add(el('decision'),'div',null,'transient')
          notice.id='printReturn'
          notice.setAttribute('role','status')
          notice.tabIndex=-1
          notice.textContent=filename?t('Download requested. Check your browser downloads for '+filename,
            '已请求下载，请在浏览器的下载列表中查看 '+filename):
            t('Check that the PDF is in your chosen folder. If you cancelled, choose Client PDF to try again.',
            '请到所选文件夹确认 PDF 是否已保存。如果取消了打印，可点「客户 PDF」重试。')
          el('reviewSteps').after(notice)
          notice.focus({preventScroll:true})
          el('reviewSteps').scrollIntoView({block:'start'})
        }
        if(filename){returnToResults();return}
        paper.id='clientPaper'
        document.body.append(paper)
        window.addEventListener('afterprint',()=>{
          paper.remove()
          returnToResults()
        },{once:true})
        window.print()
      }
    })
  }
  const last=el('reviewSteps').lastElementChild
  last.replaceChildren()
  const btn=add(last,'button')
  btn.id='clientPrint'
  btn.setAttribute('aria-haspopup','dialog')
  btn.setAttribute('aria-label',t('Step 4 of 4 · Prepare client PDF','第 4 步，共 4 步 · 准备客户 PDF'))
  add(btn,'b','4')
  btn.append(t('Client PDF','客户 PDF'))
  workChecklist(d,tasks,el('decision'),openTask)
  const progress=add(el('decision'),'div',null,'reviewProgress transient')
  foot.after(progress)
  progress.append(el('workChecklist'))
  if(!storedId){
    const pause=add(progress,'button',t('Save for later','保存并稍后继续'))
    pause.id='saveForLater'
    pause.onclick=async()=>{
      if(loadingHistory||busy)return
      pause.disabled=true
      const saved=await saveCurrent(true)
      pause.disabled=false
      if(current!==d||editing||saved===false)return
      if(storedId){
        el('archive').open=false
        pausedReview=storedId
        el('edit').click()
        el('edit').focus({preventScroll:true})
      }else{
        const failure=progress.querySelector('[role=alert]')||add(progress,'small')
        failure.setAttribute('role','alert')
        failure.textContent=el('notice').textContent
      }
    }
  }else add(progress,'small',t('Saved locally','已保存到本机'))
  btn.onclick=printClient
  add(panel,'button',t('Review client report','复核客户报告')).onclick=printClient
  if(tasks.length)anchor(list,'taskList',t('Tasks and retests','任务与复测'))
  const indices=new Map(tasks.map((x,i)=>[x.key,i]))
  function linkTask(box,key){
    const i=indices.get(key)
    if(i===undefined)return
    const badge=add(box,'p',null,'humanVerdict')
    badge.dataset.reviewKey=key
    badge.hidden=true
    const button=add(box,'button',t('Open task ','查看任务 ')+taskId(i)+' ↗','taskJump')
    button.onclick=()=>openTask(i,true)
  }
  return {plan:summary,linkTask,buildPaper}
}

// Build only from fixed choices. Never pass a report or user-entered text here.
function feedbackPanel(visible) {
  const panel = el('reportFeedback')
  panel.hidden = !visible
  panel.replaceChildren()
  if (!visible) return
  const repo = 'https://github.com/WJY0319/ai-privacy-auditor'
  function external(parent, label, url) {
    const link = add(parent,'a',label)
    link.href = url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    return link
  }
  add(panel,'h2',t('Was this report helpful?','这份报告有帮助吗？'))
  add(panel,'small',t('Choose a rating to preview a local draft. Nothing is submitted automatically.',
    '选择评价后在本机预览草稿，不会自动提交。'))
  const row = add(panel,'div',null,'feedbackRow')
  const draft = add(panel,'div',null,'feedbackDraft')
  draft.hidden = true
  const field = add(draft,'label',t('Which part? ','涉及哪个环节？ '))
  const topic = add(field,'select')
  const areas = [t('Overall experience','整体体验'),t('Getting started','首次使用'),
    t('Policy evidence','政策证据'),t('Cookie comparison','Cookie 对比'),
    t('Remediation and retests','整改与复测'),t('PDF export','PDF 导出'),t('Local AI','本地 AI')]
  areas.forEach(name => add(topic,'option',name))
  const preview = add(draft,'p')
  preview.setAttribute('aria-live','polite')
  add(draft,'small',t('Opening GitHub sends the preview in the URL. Issues are public. Add a fictional example there and review before submitting. Omit URLs, cookies and reports.',
    '打开 GitHub 时会通过网址传递预览内容。Issue 公开可见，请在 GitHub 补充虚构示例并核对后再提交，勿提供网址、Cookie 或报告。'))
  const controls = add(draft,'div',null,'feedbackRow')
  const open = external(controls,t('Review on GitHub ↗','在 GitHub 核对 ↗'),repo)
  const cancel = add(controls,'button',t('Discard','放弃草稿'))
  let rating
  function update() {
    const area = areas[topic.selectedIndex]
    const title = '[Feedback] '+area
    const problem = t('Report usefulness — ','报告帮助程度 · ')+rating
    preview.textContent = title+'\n'+problem
    open.href = repo+'/issues/new?'+new URLSearchParams({template:'feedback.yml',title,problem})
  }
  const buttons = [t('Yes','有帮助'),t('Partly','部分有帮助'),t('No','没有帮助')].map(value => {
    const button = add(row,'button',value)
    button.setAttribute('aria-pressed','false')
    button.onclick = () => {
      buttons.forEach(item => item.setAttribute('aria-pressed',String(item===button)))
      rating = value
      draft.hidden = false
      update()
    }
    return button
  })
  topic.onchange = update
  cancel.onclick = () => {
    feedbackPanel(true)
    panel.querySelector('button').focus()
  }
  const links = add(panel,'div',null,'feedbackRow')
  const copy = add(links,'button',t('Copy project link','复制项目链接'))
  external(links,t('Star on GitHub ↗','前往 GitHub 加星 ↗'),repo)
  const message = add(links,'small')
  message.setAttribute('role','status')
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(repo)
      message.textContent = t('Project link copied','已复制项目链接')
    } catch {
      message.textContent = t('Copy manually · ','请手动复制 · ')+repo
    }
  }
}

// A single document keeps citations, drafts and filters alive while moving between roles.
let readingStops=[]
function markReadingPosition(){
  if(!readingStops.length)return
  const bottom=scrollY>0&&scrollY+innerHeight>=document.documentElement.scrollHeight-2
  const current=bottom?readingStops.at(-1):readingStops.filter(({target})=>target.getBoundingClientRect().top<=96).at(-1)||readingStops[0]
  for(const stop of readingStops){
    stop.link.classList.toggle('active',stop===current)
    if(stop===current)stop.link.setAttribute('aria-current','location')
    else stop.link.removeAttribute('aria-current')
  }
}
window.addEventListener('scroll',markReadingPosition,{passive:true})
window.addEventListener('resize',markReadingPosition)

function recordBlock(title,lines){
  const panel=block(title,lines.length?null:'')
  if(lines.length){
    const pre=add(panel,'pre')
    lines.forEach((text,i)=>{
      if(i)pre.append('\n')
      add(pre,'span',text).tabIndex=-1
    })
  }
  return panel
}
let evidenceOpen=false
function showTechnical(open){
  const button=el('toggleTechnical')
  if(!button)return
  evidenceOpen=open
  el('technicalBody').classList.toggle('folded',!open)
  button.setAttribute('aria-expanded',String(open))
  button.textContent=open?t('Hide technical evidence','收起技术证据'):t('Show technical evidence','展开技术证据')
}
function readingGuide(nav,entries,d,metrics,plan){
  const textOnly=d.mode==='notice'||d.mode==='pdf'
  const levels=[
    ['decision',t('Decision brief','决策摘要')],
    ['findings',t('Key findings','重点发现'),
      textOnly?t('Check the wording and any gaps in the source.','核对政策表述，找出原文缺失或需要澄清的地方。'):
      d.pages?t('Compare the main page with its policy. The brief and action plan cover all selected pages.','这里对照主页面与政策。决策摘要和整改计划覆盖全部所选页面。'):
      t('Compare what the browser observed with the policy and identify what still needs checking.','对照浏览器观测和政策原文，找出还需核实的事项。')],
    ['actionPlan',t('Action plan','整改计划'),
      t('Identify the owner, request evidence and track a retest. Priorities reflect the original review.','确认负责人、索取材料并安排复测。优先级以本次审计的证据为准。')],
    ['technical',t('Technical evidence','技术证据'),
      textOnly?t('Check the extracted text, references and review limits.','核对提取的原文、引用位置和复核限制。'):
      t('Inspect the underlying records and check the source before sharing conclusions.','核对原始记录和政策出处，再对外说明结果。')]
  ]
  nav.setAttribute('aria-label',t('Report sections','报告目录'))
  nav.tabIndex=-1
  for(const [i,[id,name,description]] of levels.entries()){
    const number='0'+(i+1)
    const target=i?add(report,'div',null,'layerTitle transient'):el('decision')
    target.id=id
    target.tabIndex=-1
    if(i){
      if(i===1)metrics.before(target)
      if(i===2)plan.before(target)
      if(i===3)plan.after(target)
      add(target,'span',number)
      add(target,'h2',name)
      add(target,'p',description)
      const back=add(target,'a',t('Contents ↑','目录 ↑'),'toContents')
      back.href='#jump'
      const shortcuts=add(target,'div',null,'layerLinks')
      const links=i===1?['evidence','brief','siteBrief']:i===2?['taskList']:
        ['pageEvidence','services','requests','cookieSnapshot','quotes','digest','manualReview','legal','original']
      for(const key of links){
        if(!entries.has(key))continue
        const dest=el(key)
        dest.tabIndex=-1
        const shortcut=add(shortcuts,'a',entries.get(key))
        shortcut.href='#'+key
        if(key==='taskList')shortcut.onclick=()=>{dest.open=true}
        if(i===3)shortcut.onclick=()=>showTechnical(true)
      }
    }
    const link=add(nav,'a',name,'levelLink')
    link.dataset.number=number
    link.href='#'+id
    readingStops.push({target,link})
  }
  // Keep all source sections printable even when collapsed on screen.
  const technical=el('technical')
  const content=document.createElement('div')
  content.id='technicalBody'
  while(technical.nextElementSibling)content.append(technical.nextElementSibling)
  technical.after(content)
  const toggle=add(technical,'button')
  toggle.id='toggleTechnical'
  toggle.setAttribute('aria-controls',content.id)
  toggle.onclick=()=>showTechnical(!evidenceOpen)
  showTechnical(evidenceOpen)
  markReadingPosition()
}

function render() {
  el('printReturn')?.remove()
  archiveView()
  settings()
  el('web').setAttribute('aria-pressed',String(!pdfMode))
  el('doc').setAttribute('aria-pressed',String(pdfMode))
  document.documentElement.lang = t('en','zh-CN')
  document.querySelectorAll('#lang button').forEach(button=>
    button.setAttribute('aria-pressed',String(button.dataset.language===t('en','zh'))))
  const resultMode = current && !editing
  feedbackPanel(!!resultMode)
  onboarding(busy || !!resultMode)
  el('form').hidden = !!resultMode
  document.body.classList.toggle('reviewBusy',busy)
  auditSteps(el('reviewSteps'),busy?2:resultMode?3:1,resultMode?!!current.mode:pdfMode||busy&&noticeInProgress)

  el('sideTitle').hidden = !resultMode
  el('edit').disabled = busy
  readingStops=[]
  el('jump').replaceChildren()
  el('jump').removeAttribute('aria-label')
  el('jump').removeAttribute('tabindex')
  const labels = {
    edit:resultMode?t('← Workspace','← 返回工作台'):current?t('← Back to report','← 返回报告'):t('+  New review','＋  新建审计'),
    where:resultMode?t('Workspace  /  Report','工作台  /  审计报告'):t('Workspace  /  Home','工作台  /  首页'),
    sideTitle:t('Report sections','报告目录'),
    local:t('Running locally','本机运行'),
    advancedTitle:t('Advanced options','高级选项'),
    settingsTitle:t('Local settings · AI, storage and backup','本机设置 · AI、存储与备份'),
    web:t('Quick website check','快速检查网站'), doc:t('Local PDF','本地 PDF'),
    feedback:t('Report a problem on GitHub · Remove private data first ↗','在 GitHub 反馈问题 · 请先移除个人信息 ↗'),
    fileLabel:t('Choose a trusted PDF','选择可信的 PDF 政策文件'),
    fileHint:t('Text PDFs only · 10 MiB · 100 pages · No OCR. Processed in memory on this device.','仅限文字型 PDF，最多 10 MiB、100 页。仅在本机内存中处理，不含扫描识别。'),
    title:busy?(pdfMode?t('Reading the policy','正在读取政策'):noticeInProgress?t('Reviewing the policy','正在复核政策'):t('Checking the website','正在检查网站')):pdfMode?t('Privacy policy review','隐私政策文档复核'):t('Review a website','检查网站隐私'),
    intro:pdfMode?t('Local document · No website visit','本地文档 · 不访问网站'):t('Enter an authorized address to review findings and prepare a PDF, or ','输入获授权的网址，核对发现后即可准备 PDF。也可以'),
    discoverPages:t('Suggest pages from this URL','从此网址发现页面'),
    assistLabel:t('Assisted visit · one public page in a visible browser','人工辅助 · 在可见浏览器中检查一个公开页面'),
    assistHint:t('Desktop only. No forms or automated verification. Some challenges require blocked requests. This replaces multi-page mode.','仅桌面环境，单页模式。不提交表单或自动验证。部分验证依赖被阻止的请求，可能无法完成。'),
    noticeTitle:t('Review only an official privacy notice','仅复核官方隐私政策'),
    noticeHint:t('Enter the authorized notice URL. No homepage visit, screenshots or behavior assessment. You can also use the PDF tab.','填写获授权的政策地址，不访问首页、不截图、不评估网站行为。也可切换到 PDF 模式。'),
    noticeRun:t('Review notice only','仅复核政策'),
    batchTitle:t('Multiple pages & screenshots','多页面与截图'),
    multiLabel:t('Compare additional pages','对比附加页面'),
    batchHint:t('One public path per line, up to 3 on the same origin. Omit parameters. Use the final main URL. Demo uses three fixtures.','每行一个同源公开路径，最多 3 个，不含参数。主页面请填跳转后的地址。示例使用三个预设页面。'),
    captureLabel:t('Capture viewports for this run only','仅本次截取各页首屏'),
    captureHint:t('Images may show personal data despite form masking. Download separately before replacing this report. Only hashes enter history and JSON.','即使遮挡表单，图片仍可能含个人信息。请在切换报告前单独下载。历史和 JSON 仅保留图片摘要。'),
    consentTitle:t('Compare Cookie choices','Cookie 同意前后对比'),
    consentHint:t('Requires a graphical desktop. Each run opens a fresh window. Wait for the prompt here, then choose on the site. Do not sign in. For policy references, first audit this URL in this tab and finish rejection within 30 minutes.','需要本机桌面环境。每轮打开独立窗口，请等待此处提示后再操作网站，不要登录。如需关联政策，请先在本标签页审计同一网址，并在 30 分钟内完成拒绝核查。'),
    followLabel:t('Another authorized page after rejection (optional)','拒绝后检查另一获授权页面（选填）'),
    followHint:t('Use a public path such as /about, without private details. After rejection the app watches for 10 seconds after reload and revisits the start page in a new tab. Leave the browser open.','只填同源公开路径，例如 /about，勿含私人信息。拒绝后会观测至重载就绪后 10 秒，再用新标签页回访原页。请保持浏览器开启。'),
    beginChoice:t('Open fresh window','打开独立窗口'),cancelChoice:t('Cancel comparison','取消对比'),
    acceptChoice:t('I accepted on the site','我已在网站同意'),rejectChoice:t('I rejected on the site','我已在网站拒绝'),
    manual:t('Specify a policy URL (optional)','指定隐私政策网址（可选）'),
    policyHint:t('Only use an authorised official page. This replaces automatic discovery.','仅填写获授权的官方页面，将替代自动查找。'),
    address:t('Website address','网站地址'),
    legend:t('Review checklists (optional)','复核法域（可选）'),
    AU:t('Australia · APPs','澳大利亚 APPs'), EU:t('EU · GDPR','欧盟 GDPR'),
    CN:t('China · PIPL','中国个人信息保护法'), start:pdfMode?t('Review PDF','分析 PDF'):t('Review website','开始审计'), revision:t('Run changed demo','运行变更版示例')
  }
  for (const [key,value] of Object.entries(labels)) el(key).textContent = value
  el('parameterHint').textContent=t('The part after ? or # may contain private details. Removing it may change the page.','问号或 # 后可能含个人信息，移除后打开的页面可能不同。')
  el('stripExtras').textContent=t('Remove ? and # details','移除附加信息')
  el('clearAddress').setAttribute('aria-label',t('Clear address','清空网址'))
  el('clearAddress').hidden=!el('url').value
  el('addressIssue').hidden=pdfMode||!el('addressIssue').textContent
  if(!pdfMode&&el('url').validity.customError)normalizeAddress(true)
  showAddressExtras()
  if(busy)el('intro').textContent=''
  if(!busy&&!resultMode&&!pdfMode){
    const client=add(el('intro'),'button',t('start a client review','开始客户审计'))
    client.id='startClient'
    client.disabled=busy||!!choiceToken||batchActive
    client.onclick=()=>{guidedReview.start();el('tryClient')?.click()}
  }
  projectView()
  drawChoice()
  quickActions()
  el('decision')?.remove()
  report.replaceChildren()
  const status = el('status')
  status.className=busy?'busy':error?'error':''
  status.textContent = t('Real visits expose your network address to the site and its resource providers.','真实访问会向目标站及其资源提供方暴露你的网络地址。')
  if (pdfMode) status.textContent=t('The JSON export contains the extracted text. Review it before sharing.','导出的 JSON 包含提取正文，分享前请先检查。')
  if (busy) status.textContent = ''
  if (error) status.textContent = (!pdfMode&&accessMessage(error))||({
    invalid:t('Cannot read this PDF. Check the file format.','无法读取，请检查 PDF 文件格式。'),
    pages:t('Limit: 100 pages.','文件超过 100 页。'),
    encrypted:t('Encrypted PDFs are unsupported.','暂不支持加密 PDF。'),
    no_text:t('No readable text found. Choose a PDF in which you can select and copy words.','没有读到文字。请选择可以选中并复制文字的 PDF。'),
    timeout:t('PDF processing timed out.','PDF 处理超时。'),
    413:t('Limit: 10 MiB.','文件超过 10 MiB。'),
    502:t('Your entries are still here. Check the address with the site owner before trying again.','已保留输入。请先向网站负责人核对网址，再试一次。'),
    500:t('Local connection interrupted. Check the launcher and retry.','本机连接中断，请检查启动程序后重试。'),
    400:t('Ask for a direct public link that opens without signing in.','请向网站负责人索取无需登录即可打开的公开链接。'),
    429:t('Another review is running. Try again shortly.','请等当前观测结束。'),
    422:t('Check the URL and selected checklists.','请检查网址和所选法域。')
  })[error] || t('Review failed. Check the local server, browser and network.','观测失败，请检查本地服务、浏览器和网络。')
  const recovery=el('recovery')
  recovery.replaceChildren()
  recovery.hidden=!error||busy||resultMode||pdfMode||error===429
  if(!recovery.hidden){
    const title=noticeInProgress?t('Could not read this policy','未能读取政策'):t('Could not check the website','未能完成网站检查')
    const reason=status.textContent
    status.replaceChildren()
    add(status,'strong',title+' ')
    add(status,'span',reason,'failureReason')
    const assist=error==='challenge'&&!noticeInProgress&&browserReady!==false
    const local=preferLocalPolicy(error)||error==='challenge'&&!assist
    const primary=add(recovery,'button',local?t('Use a local PDF','改用本地 PDF'):assist?
      t('Show assisted review settings','查看人工辅助设置'):t('Edit address','修改网址'),'recoveryPrimary')
    if(local){
      primary.id='useLocalPolicy'
      primary.onclick=()=>guidedReview.alternative('pdf')
    }else if(assist){
      primary.id='showAssisted'
      primary.onclick=()=>{
        el('advanced').open=true
        el('assisted').focus()
        el('accessModes').scrollIntoView({block:'center'})
      }
    }else{
      primary.id='editAddress'
      primary.onclick=()=>{
        if(noticeInProgress)el('advanced').open=el('noticeMode').open=true
        const field=el(noticeInProgress?'noticeUrl':'url')
        field.focus()
        field.select()
        field.scrollIntoView({block:'center'})
      }
    }
    add(recovery,'small',policyOnlyHint())
    if(!noticeInProgress&&error!=='http_429')add(recovery,'button',t('Use a policy URL','改用政策网址')).onclick=()=>guidedReview.alternative('notice')
    if(!local)add(recovery,'button',t('Use a local PDF','改用本地 PDF')).onclick=()=>guidedReview.alternative('pdf')
  }
  if (!resultMode) return
  el('title').textContent=pdfMode?t('Document review','文档复核报告'):current.final_host
  el('intro').textContent=pdfMode?t('Policy text only · No website visit','仅分析政策文字 · 未访问网站'):current.pages?t('Site summary · Detailed metrics below refer to the main page','网站概览 · 下方指标卡仅统计主页面'):t('One visit · Findings require manual review','单次访问 · 结果需人工复核')
  const d = current, p = d.policy
  status.textContent = (d.demo ? t('Simulated visit · ','模拟数据 · ') : '') + (pdfMode?t('Local PDF','本地 PDF'):d.final_host) + ' · ' +
    new Date(d.started_utc).toLocaleString(document.documentElement.lang)
  if(d.engagement){
    const g=d.engagement
    add(report,'small',[t('Authorization at visit','观测时授权'),g.url,g.reference,g.start+' – '+g.end,
      t('Included in JSON. Check before sharing.','JSON 含授权信息，分享前请核对。')].join(' · '),'export')
  }
  const actions = add(report,'div',null,'export')
  const save=add(actions,'button',storedId?t('Saved locally','已保存到本机'):t('Save locally','保存到本机'))
  save.id='saveLocal'
  save.disabled=busy||loadingHistory||!!storedId
  save.onclick=saveCurrent
  const a = add(actions,'a',t('Download JSON','下载 JSON 报告'))
  a.download = 'privacy-report.json'
  a.href = download
  add(actions,'button',t('Print audit view','打印审计视图')).onclick = () => window.print()
  function locationOf(n) {
    const page = p.page_starts?.findLast(([start])=>start<=n)?.[1]
    return (page?t('Page '+page+' · ','第 '+page+' 页 · '):'')+t('Line '+n,'第 '+n+' 行')
  }
  const metrics = add(report,'div',null,'metrics')
  const order=['alert','review','unknown','related']
  const rows = [...d.comparison.rows].sort((a,b)=>order.indexOf(priority(a))-order.indexOf(priority(b)))
  const count = key => rows.filter(x=>priority(x)===key).length
  const notice=d.mode==='notice'
  if(scopeText(d))el('intro').textContent=scopeText(d)
  const stats = notice?[[p.text.length,t('Characters','提取字符')],[p.excerpts.length,t('Excerpts','证据摘录')]]:pdfMode ? [[p.pages,t('Pages','总页数')],[p.text.length,t('Characters','提取字符')],[p.excerpts.length,t('Excerpts','证据摘录')]] : [
    [count('alert'),t('Potential discrepancies','潜在差异')],[count('review'),t('Needs review','待核实')],
    [d.services.hosts.length,t('Cross-site hosts','跨站主机')],[d.cookies.length,t('Cookies','Cookie 数量')]]
  for (const [n,name] of stats) {
    const target=['alert','review','services','cookieSnapshot'][metrics.children.length]
    const cell = add(metrics,'div')
    if(n&&!notice&&!pdfMode)cell.dataset.metric=target
    if(!notice&&!pdfMode && n){
      const jump=add(cell,'button','↗','metricJump')
      jump.dataset.target=target
      jump.setAttribute('aria-label',t('Show evidence: ','查看证据：')+name)
      jump.onclick=()=>{
        const filter=['alert','review'].includes(target)
        if(filter)applyFilter(target)
        else showTechnical(true)
        const section=el(filter?'evidence':target)
        section.tabIndex=-1
        section.focus({preventScroll:true})
        section.scrollIntoView({block:'start'})
      }
    }
    add(cell,'strong',n)
    cell.append(name)
  }
  reportGuide(!notice&&!pdfMode)
  const nav = el('jump')
  const entries=new Map()
  function anchor(section,id,name){
    section.id=id
    entries.set(id,name)
  }
  const {plan,linkTask,buildPaper}=clientReport(d,locationOf,actions,anchor)
  const detail = block(pdfMode?t('Document coverage','文档覆盖范围'):t('Evidence comparison','证据对照'),
    pdfMode?t('Text only. Page numbers refer to the source PDF. Reading order can vary.','仅分析文字，页码指原始 PDF 的物理页序。排版可能影响阅读顺序。') :
    t('Topic matches do not establish a service relationship. Review scope and consent conditions. Up to three quotes per topic. If the first three are direct denials, a later alternative takes precedence. Labels describe wording only.',d.comparison.limits) +
    (p.truncated ? t(' Only the first 50,000 characters were analysed.',' 仅分析前 5 万字符。') : ''),'detail')
  if(!pdfMode){
    const method=add(detail,'details',null,'comparisonMethod')
    add(method,'summary',t('How the comparison works','对照方法与限制'))
    method.append(detail.querySelector('pre'))
    if(p.truncated)add(detail,'strong',t('Only the first 50,000 characters were analysed.','仅分析前 5 万字符。'),'alert')
  }
  explain(detail,pdfMode?t(`Extracted ${p.text.length} characters from a ${p.pages}-page PDF. Check for missing text and tables against the original.`,`从 ${p.pages} 页 PDF 中提取了 ${p.text.length} 个字符。请对照原件检查缺失的文字和表格。`):comparisonSummary(d))
  if(!pdfMode&&!notice)termGuide(detail,'comparison',t('What do the evidence labels mean?','证据标签是什么意思？'),[
    [t('Related wording','相关表述'),t('A clause mentions this topic. It may describe a different service or only apply after consent.','条款提到了这一主题，但可能说的是其他服务，或仅适用于用户同意之后。')],
    [t('Category only','仅通用类别'),t('For example, the policy mentions analytics but does not name the particular provider in this passage.','例如，这段政策只写了「访问分析」，没有点明具体的服务商。')],
    [t('Cannot verify','无法验证'),t('Some facts require internal records. A browser cannot show whether a company deleted old backups.','有些事实要靠内部记录核实。例如浏览器无法显示企业是否删除了过期备份。')],
    [t('R1 and C1','R1 与 C1'),t('R1 refers to the first group of requests. C1 refers to the first cookie in the snapshot. Numbers are references, not scores.','R1 指第一组请求，C1 指快照里的第一项 Cookie。编号用于查找记录，不表示严重程度。')]
  ])
  anchor(detail,'evidence',pdfMode?t('Document coverage','文档覆盖范围'):t('Compare evidence','证据对照'))
  if (!pdfMode && !p.text) add(detail,'p',t('Check the policy URL before interpreting these counts.','请先核对政策网址再解读统计。'),'alert')
  if (pdfMode||d.supplement?.source_type==='pdf') {
    if (p.truncated) add(detail,'strong',t('Only the first 50,000 characters are analysed.','仅分析前 5 万字符。'),'alert')
    if (p.empty_pages.length) add(detail,'p',t('Pages without text: ','未读取到文字的页码：')+p.empty_pages.join(', '),'alert')
    add(detail,'pre','PDF SHA-256 · '+p.file_sha256)
  }
  if (p.collapsed_sections) add(detail,'p',t(
    'Collapsed sections: '+p.collapsed_sections+'. Appended from line '+p.collapsed_start_line+' before truncation. Verify each heading on the source page.',
    '已读取 '+p.collapsed_sections+' 个折叠区域，截断前从第 '+p.collapsed_start_line+' 行追加。请回原页核实章节归属。'))
  if (p.error)add(detail,'p',accessMessage(p.error)||t('Notice unavailable','政策不可用'),'alert')
  if (p.selection === 'manual'&&!d.supplement?.verified) add(detail,'p',t('Manually selected policy. Check its scope and region.','使用手动指定的政策，请核实适用范围和地区。'))
  if (p.status === '正文较短，可能仅为简介') add(detail,'strong',label(p.status),'alert')
  if (!notice&&!pdfMode && !rows.length) add(detail,'p',t('No comparable observations or retention statements.','没有可对照的观测或保留声明。'))
  const filters=add(detail,'div',null,'filters')
  filters.hidden=pdfMode || !rows.length
  function applyFilter(key) {
    activeFilter=key
    for (const button of filters.children) button.setAttribute('aria-pressed',String(button.dataset.key===key))
    for (const box of detail.querySelectorAll('.finding')) box.hidden=key!=='all' && !box.classList.contains(key)
  }
  const names=[t('All','全部'),t('Discrepancies','潜在差异'),t('Needs review','待核实'),t('Cannot verify','无法验证'),t('Related wording','相关表述')]
  ;['all',...order].forEach((key,i)=>{
    const size=i?count(key):rows.length
    if (!size) return
    const button=add(filters,'button',names[i]+'  '+size)
    button.dataset.key=key
    button.onclick=()=>applyFilter(key)
  })
  rows.forEach((item,index)=>{
    const box = add(detail,'div',null,'finding '+priority(item))
    box.dataset.row=d.comparison.rows.indexOf(item)
    const heading = add(box,'div',null,'caption')
    add(heading,'strong',label(item.topic))
    add(heading,'span',item.status==='所分析文本未匹配'?t('No matching clause found','未找到对应条款'):label(item.status),'badge')
    showSummary(box,findingSummary(item),assessment(item,d))
    const toggle=add(box,'button',null,'toggle')
    linkTask(box,'row:'+box.dataset.row)
    const extra=add(box,'div',null,'extra')
    const basis=evidenceBasis(item)
    if(basis)add(extra,'small',basis,'basis')
    add(extra,'p',guidance(item))
    add(extra,'p',t('Evidence to request · ','建议索取 · ')+reviewPrompt(item)[2])
    extra.id='proof-'+index
    toggle.setAttribute('aria-controls',extra.id)
    function setOpen(open) {
      extra.hidden=!open
      toggle.setAttribute('aria-expanded',String(open))
      toggle.textContent=open?t('− Hide evidence','− 收起证据'):t('+ View evidence','＋ 查看证据')
      if (open) expanded.add(index)
      else expanded.delete(index)
    }
    setOpen(expanded.has(index))
    toggle.onclick=()=>setOpen(extra.hidden)
    for (const i of item.requests||[]) {
      const req=d.third_party_attempts[i]
      add(extra,'p','R'+(i+1)+' · '+req.host+' · '+attemptLabel(req))
    }
    for (const i of item.cookies||[]) add(extra,'p','C'+(i+1)+' · '+d.cookies[i].name+' @ '+d.cookies[i].domain)
    if(item.requests?.length||item.cookies?.length){
      const cookies=!!item.cookies?.length
      const records=cookies?item.cookies:item.requests
      const locate=add(extra,'button',cookies?t('Show cookie settings ↗','查看 Cookie 设置 ↗'):t('Locate request records ↗','定位请求记录 ↗'),'recordJump')
      locate.onclick=()=>{
        showTechnical(true)
        const panel=el(cookies?'cookieSnapshot':'requests')
        report.querySelectorAll('.recordMatch').forEach(node=>node.classList.remove('recordMatch'))
        const lines=panel.querySelectorAll('pre span')
        for(const i of records)lines[i]?.classList.add('recordMatch')
        const target=lines[records[0]]||panel
        target.focus({preventScroll:true})
        target.scrollIntoView({block:'center'})
      }
    }
    for (const c of item.citations) {
      const kind = {
        denial:t('Direct denial','直接否定'), conditional:t('Possible condition','可能有条件'),
        scoped:t('Check denial scope','否定范围待核实'), mixed:t('Contrast or exception','转折或例外'),
        possible:t('Possible use','可能使用'), mention:t('Topic mention','主题提及')
      }[c.wording]
      const scope=c.scope==='named'?t('Provider named','提及服务名'):c.scope==='category'?t('Category only','仅通用类别'):''
      add(extra,'p',[locationOf(c.line),scope,kind,c.quote].filter(Boolean).join(' · '))
      add(extra,'button',t('Locate original ↗','定位原文 ↗'),'trace').onclick=()=>revealLine(c.line)
      if(c.exception){
        const e=c.exception
        add(extra,'p',t('Adjacent qualification · ','相邻限定语 · ')+locationOf(e.line)+' · '+e.quote+(e.partial?' …':''))
        add(extra,'button',t('Locate qualification ↗','定位限定语 ↗'),'trace').onclick=()=>revealLine(e.line)
      }else if(c.partial)add(extra,'small',t('Excerpt clipped. Review the full sentence manually.','摘录已截短，请人工核对整句。'))
      else if (enabled) modelButton(extra,item.topic,c.quote)
    }
  })
  applyFilter(activeFilter)
  brief(d,locationOf,anchor)
  siteBrief(d,anchor)
  report.append(plan)
  renderPages(d,anchor)
  if (!pdfMode&&!notice) {
  const hosts = d.services.hosts
  const panel = block(t('Third-party services','第三方服务'),
    (d.demo?t('Simulated locally. ','模拟请求，均由本地响应。'):'') +
    t('Host and domain matches suggest typical uses. They do not establish delivery, tracking, data contents or destination country.',d.services.limits))
  const named=hosts.filter(h=>h.service).length
  explain(panel,hosts.length?t(`Provider clues were found for ${named} of ${hosts.length} cross-site hosts. Check each host against the site's vendor list.`,`本页尝试访问 ${hosts.length} 个跨站主机，其中 ${named} 个匹配到服务商线索。请对照网站供应商清单逐一核实。`):t('No cross-site hosts were observed on this visit. Other pages or choices may load different services.','本次访问未观测到跨站主机。其他页面或不同同意状态下可能加载不同服务。'))
  termGuide(panel,'services',t('What can an external service do?','外部服务可能做什么？'),[
    [t('Content delivery','内容分发'),t('A nearby server can supply images, fonts or code so a page opens faster. Loading a file alone does not prove tracking.','用离访客较近的服务器提供图片、字体或程序，让页面打开得更快。加载文件本身无法证明存在追踪。')],
    [t('Analytics','访问分析'),t('A tool may count visits or button clicks. Ask which events it records and when recording starts.','工具可能统计访问次数或按钮点击。请核实具体记录什么、何时开始记录。')],
    [t('SDK and API','SDK 与 API'),t('An SDK is a set of tools added to a website. An API is a way for programs to exchange information. Loading a tool and sending activity records are separate steps.','SDK 是网站接入的一套工具，API 是程序交换信息的通道。加载工具和发送访客行为记录是两个不同步骤。')]
  ])
  anchor(panel,'services',t('Services','第三方服务'))
  for (const h of hosts) {
    const row = add(panel,'div',null,'service')
    add(row,'strong',h.service ? label(h.service)+' · '+label(h.category) : t('Unknown · Check the provider','未识别 · 需人工核对'))
    add(row,'div',h.host+' · '+h.request_indices.map(i=>{
      const req=d.third_party_attempts[i]
      return attemptLabel(req)
    }).join(', '))
    if(h.match_type==='domain'){
      add(row,'small',t('Domain clue only. Verify the provider and purpose.','仅匹配到服务域名，请核对服务商和实际用途。')+' '+h.matched_host)
      source(row,h.source,'third-party-web '+h.dataset)
    }else if(h.source)source(row,h.source,t('Source','来源'))
  }
  const requests=recordBlock(t('Cross-site request attempts','跨站请求尝试'),d.third_party_attempts.map((x,i)=>'R'+(i+1)+' · '+x.host+' · '+attemptLabel(x)))
  anchor(requests,'requests',t('Requests','跨站请求'))
  const attempts=d.third_party_attempts.reduce((sum,x)=>sum+x.count,0)
  explain(requests,t(`This page attempted ${attempts} cross-site requests, grouped below by host and resource type. An attempt does not prove data was received.`,`本页共尝试发起 ${attempts} 次跨站请求，下面按主机和资源类型合并显示。发起请求不代表对方已收到数据。`))
  termGuide(requests,'requests',t('How to read a request record','如何读懂一条请求记录'),[
    ['image / script',t('The page asked for an image or code. A line ending in × 3 groups three attempts of that type at the same address.','网页尝试获取图片或程序代码。行尾的 × 3 表示向同一地址发起了三次同类请求。')],
    ['fetch / xhr',t('The page tried to exchange information with a server. These labels alone do not reveal the contents or destination country.','网页尝试与服务器交换信息。仅凭这些标签无法确定内容或接收方所在国家。')]
  ])
  const cookiePanel=recordBlock(t('Cookie snapshot · name-based hints only','Cookie 快照 · 仅按名称推测用途'),d.cookies.map((x,i)=>'C'+(i+1)+' · '+x.name+' @ '+x.domain+' · '+
    purposeLabel(x.purpose_hint)+' · '+(x.cross_site?t('cross-site','跨站'):t('same-site','同站'))+' · Secure='+x.secure+' · HttpOnly='+x.httpOnly+' · SameSite='+x.sameSite))
  const cross=d.cookies.filter(c=>c.cross_site).length
  explain(cookiePanel,d.cookies.length?t(`The browser held ${d.cookies.length} cookies at capture time, including ${cross} cross-site. Verify their purpose with the site owner.`,`采集时浏览器中有 ${d.cookies.length} 项 Cookie，其中 ${cross} 项属于跨站域名。请向网站负责人核实实际用途。`):t('The snapshot was empty. Cookies may appear after interaction or expire before capture.','采集时未发现 Cookie。它们可能在交互后才写入，也可能在采集前已过期。'))
  termGuide(cookiePanel,'cookies',t('What do the cookie settings mean?','Cookie 后面的设置是什么意思？'),[
    ['true / false',t('Enabled or disabled for this setting. Neither is a verdict on the cookie.','分别表示这项设置已开启或关闭，不能单凭开关判断 Cookie 是否合规。')],
    ['Secure',t('When enabled, the browser normally sends the cookie only over an encrypted connection.','开启后，浏览器通常只通过加密连接发送这项 Cookie。')],
    ['HttpOnly',t('When enabled, page scripts cannot read the cookie directly. The browser can still send it with requests.','开启后，网页程序无法直接读取这项 Cookie，浏览器仍可能随请求发送它。')],
    ['SameSite',t('Controls when a cookie can accompany requests from another site. Strict is most restrictive, Lax allows some visits via links, and None allows cross-site use subject to browser rules.','控制从其他网站发起请求时是否携带 Cookie。Strict 最严格，Lax 允许部分链接跳转，None 允许跨站使用，但仍受浏览器规则限制。')]
  ])
  anchor(cookiePanel,'cookieSnapshot',t('Cookies','Cookie 快照'))
  }
  if (p.text && p.matched_lines) {
    const counts = Object.entries(p.matched_lines).map(([k,n])=>label(k)+' · '+n)
    const matches=block(t('Matching lines · Rules ','命中行数 · 规则 ')+p.rules_version,counts.join('\n')+'\n\n'+
      t('Up to five excerpts per topic. No match does not prove omission. Negative statements may match.','每项最多展示 5 条。未匹配不代表政策未披露。命中可能包含否定句。'))
    const topics=Object.values(p.matched_lines).filter(n=>n>0).length
    explain(matches,t(`Of ${counts.length} keyword rules, ${topics} matched. Counts refer to lines of text, not separate findings.`,`本组 ${counts.length} 条关键词规则中有 ${topics} 条命中。下方数字是命中的原文行数，不代表问题数量。`))
    if (p.matched_lines['数据保留']) {
      const retention=block(t('Retention review','数据保留 · 待核实'),t('Check the data type, retention period and start date. Browser evidence cannot verify server storage.','请确认数据类型、期限和起算点。浏览器无法验证服务器实际保存了多久。'))
      explain(retention,t('The policy mentions retention. Check whether it specifies when each type of data will be deleted.', '原文提到了数据保留。请核对政策是否说明各类数据何时删除。'))
    }
  }
  block(t('Policy excerpts · ','政策摘录 · ')+label(p.status),[p.source,...(p.excerpts||[]).map(x=>
    locationOf(x.line)+' ['+label(x.topic)+'] '+x.quote)].filter(Boolean).join('\n')||t('No source available','没有可用来源'))
  const quotes=p.excerpts?.length||0
  explain(report.lastElementChild,quotes?t(`Selected excerpts: ${quotes}. Follow the line references to check conditions and exceptions in context.`,`共选取 ${quotes} 条摘录。可按行号回到原文，核对适用条件和例外情况。`):t('No excerpts were selected. Check the original source manually.','本次未选出摘录，请人工查阅原始政策。'))
  anchor(report.lastElementChild,'quotes',t('Excerpts','政策摘录'))
  if (p.sha256) block(t('Text digest · SHA-256','证据索引 · SHA-256'),p.sha256+'\n'+
    t('Rules / Services / Comparison: ','规则 / 服务目录 / 对照：')+[p.rules_version,d.services.version,d.comparison.version].join(' / '))
  if(p.sha256) anchor(report.lastElementChild,'digest',t('Text fingerprint','正文指纹'))
  if(p.sha256) explain(report.lastElementChild,t('SHA-256 gives the extracted text a fingerprint. If it changes, compare the wording and formatting. It cannot verify who published the policy.','SHA-256 是为提取的文字生成的指纹。指纹变化时，请对比原文和排版。它无法证明政策由谁发布。'))
  block(t('Manual review','人工复核'),notice?scopeText(d):pdfMode?t('Document text only. No website activity was observed.',d.limits):t('Check the provider and purpose against the original wording. One visit cannot establish absence. Requests may fail or be blocked. No legal conclusion is drawn.',[...d.review,d.limits].join('\n')))
  anchor(report.lastElementChild,'manualReview',t('Review limits','复核限制'))
  explain(report.lastElementChild,t('Use these limits to decide which evidence to collect before closing the review.','结案前，请根据以下观测限制确认还需要补充哪些证据。'))
  const legal = d.legal_review
  if (legal.groups.length) block(t('Jurisdiction review · ','法域复核 · ')+legal.version,
    t('Confirm applicability first. Cross-site requests do not establish international transfers. Keywords do not establish compliance or violations.',legal.scope),'law')
  if (legal.groups.length) explain(report.lastElementChild,t(`Review checklists: ${legal.groups.length}. Use the questions below to guide a manual assessment.`,`下方有 ${legal.groups.length} 份法域清单，供人工复核适用条款时参考。`))
  if (legal.groups.length) anchor(report.lastElementChild,'legal',t('Checklists','法域清单'))
  for (const g of legal.groups) {
    const lines = g.checks.map(c=>{
      const nums = [...new Set(c.excerpt_indices.map(i=>p.excerpts[i].line))]
      const article = en ? c.article.replace(/^第 /,'Arts. ').replace(/ 条$/,'').replaceAll('、',', ') : c.article
      return [label(c.topic),article,label(c.status)].join(' · ')+(nums.length && pdfMode?' ('+nums.map(locationOf).join(', ')+')':nums.length?t(' (lines '+nums.join(', ')+')','（第 '+nums.join('、')+' 行）'):'')+
        '\n'+t(questions[g.code][c.topic],c.question)
    })
    const checklist=block(labels[g.code],lines.join('\n\n'))
    const cited=g.checks.filter(c=>c.excerpt_indices.length).length
    explain(checklist,t(`${cited} of ${g.checks.length} checks link to excerpts. A reference alone cannot confirm compliance.`,`共 ${g.checks.length} 项核查，其中 ${cited} 项有关联摘录。仅凭摘录无法判断是否合规。`))
    source(checklist,g.source,t('Official text','查阅官方原文'))
  }
  if (p.text) {
    const raw=block(t('Original policy text','候选正文')+(p.truncated?t(' (truncated)','（已截断）'):''),null,'raw')
    explain(raw,t('Search the extracted text by keyword and check the cited lines. The original language is preserved when you switch the interface.','可按关键词查找提取的正文，并按行号核对证据。切换界面语言时，原文保留原始语言。'))
    anchor(raw,'original',t('Source text','政策原文'))
    const search=add(raw,'input')
    search.type='search'
    search.placeholder=t('Find wording in the policy','搜索政策原文')
    search.setAttribute('aria-label',search.placeholder)
    const counter=add(raw,'small')
    counter.setAttribute('role','status')
    const body=add(raw,'pre')
    const lines=p.text.split(/\r\n|[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/).map((line,i)=>{
      const span=add(body,'span',line)
      span.dataset.n=i+1
      span.id='line-'+(i+1)
      span.tabIndex=-1
      return span
    })
    search.oninput=()=>{
      const term=search.value.trim().toLowerCase()
      let hits=0
      for (const line of lines) {
        const match=!!term && line.textContent.toLowerCase().includes(term)
        line.classList.toggle('focus',match)
        if (match && ++hits===1) body.scrollTop=line.offsetTop-body.offsetTop
      }
      counter.textContent=term?t(hits+' matching lines','匹配 '+hits+' 行'):''
    }
    add(raw,'button',t('Back to findings','返回证据对照'),'back').onclick=()=>detail.scrollIntoView()
  }
  readingGuide(nav,entries,d,metrics,plan)
  return buildPaper
}

// The local skill has no reviewer, saved engagement or client correspondence.
function agentDraft(data,short){
  installReport(JSON.stringify(data),'')
  const build=render()
  const paper=build({tasks:{}},[],false,short)
  add(paper.querySelector('.coverBand'),'div',t('DRAFT · Human review required','草稿 · 待人工复核'),'reviewStamp')
  return {language:document.documentElement.lang,content:clientCopy(paper)}
}
function modelButton(box,topic,quote) {
  const button = add(box,'button',t('Review only this quote with the local model','仅将本句交给本机模型复核'))
  const note = add(box,'p','','transient')
  button.onclick = async () => {
    button.disabled = true
    note.textContent = t('Reviewing locally…','正在本机复核…')
    try {
      const r = await fetch(interpretUrl(),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topic,quote})})
      const result = await r.json()
      if (r.status === 422) {
        note.textContent = t('Check this passage manually. It may contain instructions or exceed input limits.','请人工复核，摘录可能含指令或超出输入限制。')
        return
      }
      if (r.ok && result.decision !== 'suggest') {
        note.textContent = t('Manual review needed · ','转人工复核 · ') + reviewReason(result)
        return
      }
      note.textContent = r.ok ? [t('AI suggestion (excluded from report)','AI 建议（不计入报告）'),result.model,label(result.stance),result.evidence].join(' · ')+cueText(result) :
        t('Model unavailable or citation could not be verified.','模型不可用或引用无法核对')
    } catch { note.textContent = t('Local model request failed.','模型调用失败') }
    finally { button.disabled = false }
  }
}
function policyOnlyHint(){
  return t('A policy review covers the wording only. It cannot show what the website does.','只复核政策可以了解条款，无法确认网站的实际行为。')
}

function preferLocalPolicy(code){
  return ['http_429','http_401','http_403','pdf_link','tls','empty_policy','browser','network','unavailable','timeout'].includes(code)||/^http_5\d{2}$/.test(code)
}

function accessMessage(code){
  const messages={
    client_conflict:t('Choose a unique client name.','请使用不同的客户名称。'),
    invalid_grant:t('Check the reference and date range.','请检查授权凭据编号和起止日期。'),
    grant_inactive:t('Check the authorization dates and enable this project.','请核实授权日期并启用项目。'),
    authorization_changed:t('Authorization changed during the visit. No report saved.','观测期间授权已变更，报告未保存。'),
    client_locked:t('Existing evidence cannot be reassigned.','已有证据无法转移客户。'),
    pdf_link:t('This link opens a PDF. Choose a searchable local copy.','这个链接指向 PDF，请选择本机上可搜索的 PDF 副本。'),
    not_document:t('This link does not open a readable page. Check the address.','链接未指向可阅读的网页，请核对网址。'),
    not_found:t('Page not found. Ask the client for the current address.','页面不存在，请向客户确认最新网址。'),
    unavailable:t('The site is temporarily unavailable. Wait for service to resume.','网站暂时不可用，请等待服务恢复。'),
    redirect_loop:t('The site keeps redirecting. Ask for a direct link.','网站反复跳转，请向客户索取直达链接。'),
    address:t('Use a public page that opens without signing in. Ask the site owner for the direct link.','请使用无需登录即可访问的公开网页，向网站负责人索取直达链接。'),
    inline_notice:t('The link stays on the original page. We kept the visit evidence. Ask the site owner for a direct policy link or PDF.','政策链接仍指向原页面。访问证据已保留，请向网站负责人索取政策直达链接或 PDF。'),
    no_notice:t('No suitable notice found. Ask for a direct policy link.','未找到合适的政策，请向客户索取政策直达链接。'),
    network:t('The page did not respond. Check your connection or use a copy of the policy.','网页没有响应。请检查网络，或先使用客户提供的政策文件。'),
    http_429:t('The site asked us to pause. Wait before visiting again. You can review a local PDF now. (HTTP 429)','网站要求暂停访问，请稍后再试。现在可以先阅读本地 PDF。（HTTP 429）'),
    http_403:t('Access refused (HTTP 403). Check permissions with the site owner.','网站拒绝访问（HTTP 403）。请与客户核实访问权限。'),
    http_401:t('Authentication required. Ask the client for a public notice or PDF.','需要身份认证，请客户提供公开政策或 PDF。'),
    challenge:t('Verification page detected. Use assisted review if the site allows it, or request a PDF.','识别到验证页面。网站允许时可选择人工辅助，或请客户提供 PDF。'),
    tls:t('We could not confirm the site’s identity. Ask the site owner to check its security certificate.','无法确认网站身份。请网站负责人检查安全证书，确认修复后再访问。'),
    dns:t('We could not find this website. Check the spelling of the address and your connection.','找不到这个网站。请检查网址拼写和网络连接。'),
    timeout:t('The page took too long to load. Verify the URL or review the PDF.','页面加载超时，请核实网址或改用 PDF。'),
    manual_timeout:t('The three-minute confirmation window expired.','已超过三分钟人工确认时限。'),
    cancelled:t('Assisted review cancelled. No report saved.','已取消人工辅助，本次未保存报告。'),
    redirect:t('Navigation left the authorized scope. Verify the final URL.','跳转超出检查范围，请核实最终网址。'),
    empty_policy:t('No usable policy text. Request a searchable PDF.','未取得政策正文，请客户提供可搜索的 PDF。'),
    rate_skipped:t('Skipped after a rate limit.','因网站限流已跳过。'),
    browser:t('Browser unavailable or closed. Check the desktop session and restart the app.','浏览器不可用或已关闭。请检查桌面环境并重启应用。')
  }
  if(['http_404','http_410'].includes(code))return messages.not_found+' (HTTP '+code.slice(5)+')'
  if(/^http_5\d{2}$/.test(code))return messages.unavailable+' (HTTP '+code.slice(5)+')'
  if(Object.hasOwn(messages,code))return messages[code]
  if(/^http_\d{3}$/.test(code))return t('Site returned HTTP ','网站返回 HTTP ')+code.slice(5)
  return ''
}
function scopeText(d){
  if(d.mode==='notice')return t('Policy only · No site behavior was observed. Cookie and request counts are unavailable.','仅政策复核 · 未观测网站行为，Cookie 和请求数量未知。')
  return [d.assisted?t('Assisted visit · Verification traffic and cookies may be included.','人工辅助访问 · 可能包含验证过程的请求和 Cookie。'):'',
    d.partial?t('Partial evidence · Check missing pages and sources before drawing conclusions.','部分证据 · 请补查缺失页面及来源后再判断。'):'',
    accessMessage(d.policy.error)].filter(Boolean).join(' ')
}

el('multi').onchange=()=>{
  if(el('multi').checked){
    el('assisted').checked=false
    el('assistHint').hidden=true
  }
}
el('assisted').onchange=()=>{
  el('assistHint').hidden=!el('assisted').checked
  if(el('assisted').checked)el('multi').checked=false
}
el('noticeRun').onclick=()=>{
  const field=el('noticeUrl')
  if(field.value&&field.reportValidity())run(false,false,true)
  else field.focus()
}
function watchAudit(token,total){
  const panel=el('auditProgress')
  panel.hidden=false
  panel.replaceChildren()
  const message=add(panel,'strong')
  const meter=add(panel,'progress')
  meter.max=total*5
  meter.setAttribute('aria-label',t('Audit progress','审计进度'))
  const help=add(panel,'small',t('Keep this tab open. The report will appear here.','请保持页面打开，完成后会自动显示报告。'))
  const start=Date.now()
  let index=0, loading=false, active=true, stage='start'
  const manual=add(panel,'div')
  manual.hidden=true
  add(manual,'p',t('Complete any permitted verification yourself in the separate window. Do not sign in or change consent. Confirm here only when the requested page is visible. Three minutes maximum.',
    '请在独立窗口中自行完成网站允许的验证，不要登录或选择 Cookie 偏好。确认目标页面已显示后再继续，最长三分钟。'))
  for(const cancel of [false,true]){
    const btn=add(manual,'button',cancel?t('Cancel','取消'):t('Page visible · Continue','页面已显示，继续'))
    btn.onclick=async()=>{
      btn.disabled=true
      try{
        const r=await fetch('/audit/confirm?cancel='+cancel,{method:'POST',headers:{'X-Audit-Token':token}})
        if(r.ok)manual.hidden=true
      }finally{btn.disabled=false}
    }
  }
  const phases={manual:t('Waiting for you','等待人工确认'),start:t('Preparing browser','准备浏览器'),visit:t('Checking external connections','检查网站连接的外部服务'),links:t('Finding notice','查找政策'),policy:t('Opening notice','读取政策'),extract:t('Extracting text','提取正文')}
  async function tick(){
    if(!active)return
    message.textContent=(token?t('Checking page ','正在检查页面 ')+(index+1)+' / '+total+' · '+phases[stage]:t('Reading PDF','正在读取 PDF'))+' · '+Math.floor((Date.now()-start)/1000)+' s'
    help.hidden=stage==='manual'
    if(Date.now()-start>12000)help.textContent=!token?t('Long documents take more time to read.','较长的文档需要更多读取时间。'):
      ['links','policy','extract'].includes(stage)?t('Looking for readable policy text. Check the source in the report.','正在查找可读取的隐私政策正文，完成后请核对来源。'):
      t('Waiting for the website or its resources. No need to start again.','正在等待网站或页面内容加载，无需重复提交。')
    if(!token||loading)return
    loading=true
    try{
      const response=await fetch('/audit/progress',{headers:{'X-Audit-Token':token},cache:'no-store'})
      if(response.ok){
        const state=await response.json()
        if(!active)return
        index=state.index
        stage=state.stage
        manual.hidden=stage!=='manual'
        meter.value=index*5+Math.max(0,Object.keys(phases).indexOf(stage)-1)
      }
    }catch{}finally{loading=false}
  }
  const timer=setInterval(tick,1000)
  message.textContent=token?phases.start:t('Reading PDF','读取 PDF')
  return ()=>{active=false;clearInterval(timer);panel.hidden=true;panel.replaceChildren()}
}

let noticeInProgress=false
async function run(demo,revised=false,notice=false,guide=null) {
  if(batchActive){openProjects();return}
  if (busy || choiceToken) return
  editing=!!current
  noticeInProgress=notice
  busy = true
  error = 0
  const data = {demo,revised,demo_language:t('en','zh'),url:demo?'':el('url').value,policy_url:demo?'':el('policyUrl').value.trim(),
    jurisdictions:Array.from(document.querySelectorAll('#form fieldset input:checked'),x=>x.value)}
  data.policy_only=notice
  data.assisted=!demo&&!pdfMode&&!notice&&el('assisted').checked
  if(notice){data.url=el('noticeUrl').value.trim();data.policy_url=''}
  data.capture=!notice&&!pdfMode&&el('capture').checked
  data.paths=!notice&&!data.assisted&&!pdfMode&&el('multi').checked?(demo?['/about','/pricing','/support']:el('paths').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)):[]
  if(guide){
    Object.assign(data,{url:guide.url,policy_url:'',jurisdictions:guide.regions,
      paths:[],assisted:false,capture:false})
  }
  if(!guide&&!notice&&!data.assisted&&!pdfMode&&!demo&&el('multi').checked&&(!data.paths.length||data.paths.length>3||new Set(data.paths).size!==data.paths.length)){
    busy=false
    el('advanced').open=el('batchOptions').open=true
    el('paths').setCustomValidity(t('Enter 1–3 distinct paths.','请填写 1 至 3 个不同的路径。'))
    el('paths').reportValidity()
    el('paths').setCustomValidity('')
    return
  }
  if(!guide)el('capture').checked=false
  const controls = document.querySelectorAll('#form input,#form button,#paths')
  controls.forEach(x=>x.disabled=true)
  render()
  const token=pdfMode?'':Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('')
  const finishProgress=watchAudit(token,1+data.paths.length)
  try {
    const file = guide?.file || el('file').files[0]
    if (pdfMode && file.size > 10485760) {error=413;return}
    const r = pdfMode ? await fetch('/pdf?regions='+data.jurisdictions.join(','),{method:'POST',headers:{'Content-Type':'application/pdf'},body:file}) : await fetch('/audit',{method:'POST',headers:{'Content-Type':'application/json','X-Evidence':'1','X-Audit-Token':token},body:JSON.stringify(data)})
    if(!r.ok){
      const detail=(await r.json().catch(()=>({}))).detail
      error=(pdfMode&&r.status===422||accessMessage(detail))?detail:r.status
      if(!guide&&!pdfMode&&!demo&&!notice&&data.policy_url&&!el('noticeUrl').value)el('noticeUrl').value=data.policy_url
    }
    else {
      if(data.capture){
        const payload=await r.json()
        installReport(payload.report,r.headers.get('X-Review'),'',payload.images)
      }else installReport(await r.text(),r.headers.get('X-Review'))
      if(!pdfMode&&!demo&&!notice&&current.policy?.text)noticeToken=token
    }
  } catch { error = 500 }
  finally {
    finishProgress()
    busy = false
    controls.forEach(x=>x.disabled=false)
    el('url').disabled = el('policyUrl').disabled = pdfMode
    el('file').disabled = !pdfMode
    render()
    if(error&&!guide){
      el('status').tabIndex=-1
      el('status').focus()
      el('status').scrollIntoView({block:'start'})
    }else if (current) goTop()
  }
}
el('url').addEventListener('input',()=>{
  if(el('suggested').childElementCount){
    el('suggested').replaceChildren()
    el('paths').value=''
    el('multi').checked=false
    auditScope()
  }
})
el('discoverPages').onclick=async()=>{
  if(busy||choiceToken||!el('url').reportValidity())return
  const url=el('url').value.trim(), box=el('suggested')
  const btn=el('discoverPages')
  btn.disabled=true
  box.textContent=t('Checking public links…','正在读取公开链接…')
  try{
    const response=await fetch('/discover',{method:'POST',headers:{'Content-Type':'application/json','X-Discover':'1'},body:JSON.stringify({url})})
    if(!response.ok)throw Error()
    const choices=await response.json()
    if(url!==el('url').value.trim())return
    box.replaceChildren()
    if(choices.redirect){
      add(box,'p',t('The site redirected. Verify the address before discovering pages again.','页面已跳转，请核对地址后再次发现页面。'))
      const accept=add(box,'button',t('Use ','使用 ')+choices.redirect)
      accept.type='button'
      accept.onclick=()=>{
        el('url').value=choices.redirect
        el('url').dispatchEvent(new Event('input'))
      }
      return
    }
    add(box,'p',choices.length?t('Select up to three. Only checked paths and manually entered paths will be visited.','最多选择三项。仅访问勾选和手动添加的路径。'):t('No supported links. Add paths manually.','未发现匹配链接，可手动添加。'))
    for(const {path,kind} of choices){
      const label=add(box,'label'), check=add(label,'input')
      check.type='checkbox'
      const names={privacy:t('Privacy','隐私政策'),login:t('Login','登录'),register:t('Register','注册'),contact:t('Contact','联系'),support:t('Help','支持'),about:t('About','关于'),pricing:t('Pricing','价格')}
      label.append(names[kind]+' · '+path)
      check.value=path
      check.checked=el('paths').value.split('\n').includes(path)
      check.onchange=()=>{
        const paths=new Set(el('paths').value.split('\n').map(s=>s.trim()).filter(Boolean))
        if(check.checked)paths.add(path)
        else paths.delete(path)
        if(paths.size>3){check.checked=false;return}
        el('paths').value=[...paths].join('\n')
        el('multi').checked=!!paths.size
        el('multi').onchange()
      }
    }
  }catch{if(url===el('url').value.trim())box.textContent=t('Check the final URL or enter paths manually.','请检查跳转后的网址，或手动填写路径。')}
  finally{btn.disabled=false}
}
el('paths').oninput=()=>{
  el('multi').checked=!!el('paths').value.trim()
  el('multi').onchange()
  for(const c of el('suggested').querySelectorAll('input'))c.checked=el('paths').value.split('\n').map(x=>x.trim()).includes(c.value)
}
el('form').addEventListener('invalid',event=>{
  for(let node=event.target.parentElement;node!==el('form');node=node.parentElement)
    if(node.tagName==='DETAILS')node.open=true
},true)
el('form').onsubmit = event => { event.preventDefault(); run(false) }
el('demo').onclick = () => {if(pdfMode)switchMode(false);run(true)}
el('revision').onclick = () => run(true,true)
async function vaultView(){
  const root=el('vaultBox')
  let info
  try{
    const r=await fetch('/vault',{headers:historyHeaders,cache:'no-store'})
    if(!r.ok)throw Error()
    info=await r.json()
  }catch{
    root.replaceChildren()
    add(root,'summary',t('Storage status unavailable','无法确认存储状态'))
    return
  }
  root.replaceChildren()
  const state=info.locked?t('Locked','已锁定'):info.encrypted?t('Encrypted · unlocked','已加密 · 已解锁'):t('Unencrypted','未加密')
  add(root,'summary',t('Local storage & backup  /  ','本地存储与备份  /  ')+state)
  root.open=info.locked
  if(info.locked)el('localSettings').open=true
  add(root,'p',t('All clients and history share one vault. Unlocking applies to the local server until you lock it or stop the service. Close other tabs. Scheduled checks pause while locked.','所有客户和历史共用一个加密库。解锁对本地服务生效，直到锁定或停止服务。请关闭其他标签页，锁定期间暂停定时检查。'))
  const form=add(root,'form')
  const mode=add(form,'select')
  mode.setAttribute('aria-label',t('Storage action','存储操作'))
  const modes={unlock:t('Unlock','解锁'),enable:t('Encrypt local database','加密本机数据库'),backup:t('Download encrypted backup','下载加密备份'),restore:t('Restore to empty workspace','恢复到空工作区'),lock:t('Lock & reload','锁定并刷新')}
  for(const k of info.locked?['unlock']:info.encrypted?['lock','backup']:['backup','enable','restore'])mode.add(new Option(modes[k],k))
  const password=add(form,'input'),again=add(form,'input'),file=add(form,'input')
  password.type=again.type='password'
  password.minLength=again.minLength=12
  password.autocomplete=again.autocomplete='new-password'
  password.placeholder=t('Passphrase · 12+ characters','口令 · 至少 12 位')
  again.placeholder=t('Repeat passphrase','再次输入口令')
  file.type='file'
  file.accept='.apa'
  const go=add(form,'button',t('Continue','继续'))
  const note=add(root,'p')
  const status=add(root,'strong')
  status.setAttribute('role','status')
  mode.onchange=()=>{
    const k=mode.value
    password.value=again.value=''
    password.required=!(password.hidden=k==='lock')
    again.required=!(again.hidden=!['enable','backup'].includes(k))
    file.required=!(file.hidden=k!=='restore')
    status.textContent=''
    note.textContent=({
      enable:t('Back up first. Replaces the current database. Old copies and exports remain unencrypted. No password recovery.','请先备份。此操作将替换当前数据库，旧副本和导出文件不会被加密。口令丢失无法找回。'),
      backup:t('Choose a backup passphrase and keep it safe. Maximum 128 MiB. Excludes exported files and settings.','请设置并妥善保管备份口令。上限 128 MiB，不含已导出文件及浏览器设置。'),
      restore:t('Use a fresh workspace. The backup passphrase protects the restored database. Schedules and authorizations will be paused.','请使用全新工作区。恢复的数据库沿用备份口令，定时检查和授权均暂停。'),
      lock:t('Save your edits first. Close any other report tabs.','请先保存修改，并关闭其他报告标签页。'),
      unlock:t('Enter your database passphrase.','请输入数据库口令。')
    })[k]
  }
  mode.onchange()
  form.onsubmit=async e=>{
    e.preventDefault()
    const k=mode.value
    if(!again.hidden&&password.value!==again.value){status.textContent=t('Passphrases differ.','两次口令不一致。');return}
    if(['enable','restore','lock'].includes(k)&&!confirm(note.textContent))return
    const body=k==='restore'?new Blob([password.value,'\n',file.files[0]]):password.value
    password.value=again.value=''
    form.inert=true
    go.disabled=true
    status.textContent=t('Working…','处理中…')
    try{
      const r=await fetch('/vault/'+k,{method:'POST',headers:historyHeaders,body,cache:'no-store'})
      if(!r.ok){
        status.textContent=({409:t('Workspace in use or not empty. No replacement made.','工作区使用中或非空，未替换。'),413:t('Backup exceeds 128 MiB.','备份超过 128 MiB。'),422:t('Check the passphrase or file integrity.','请核对口令或文件完整性。'),423:t('Unlock the database first.','请先解锁数据库。')})[r.status]||t('Storage unavailable.','存储不可用。')
        return
      }
      if(k==='backup'){
        const a=document.createElement('a')
        a.href=URL.createObjectURL(await r.blob())
        a.download='privacy-'+new Date().toISOString().slice(0,10)+'.apa'
        a.click()
        setTimeout(()=>URL.revokeObjectURL(a.href),60000)
        status.textContent=t('Backup prepared. Verify the downloaded file.','备份已生成，请核对下载文件。')
      }else location.reload()
    }catch{status.textContent=t('Request failed. Check storage status.','操作失败，请检查存储状态。')}
    finally{form.inert=false;go.disabled=false}
  }
}

document.querySelectorAll('#lang button').forEach(button=>{
  button.onclick=()=>{
    const next=button.dataset.language
    if (next===t('en','zh')) return
    en = next==='en'
    try { localStorage.setItem('language',next) } catch {}
    vaultView()
    render()
  }
})
vaultView()
render()
let homeRefresh=0
async function refreshWorkspace(){
  const seq=++homeRefresh, previous=projectData
  try{
    const data=await projectAPI()
    if(seq===homeRefresh&&previous===projectData&&!projectLoading&&!el('projects').open){
      projectData=data
      dashboard()
    }
  }catch{
    if(seq===homeRefresh&&previous===projectData&&!projectLoading&&!el('projects').open&&!el('form').hidden){
      unavailableWorkspace=projectData
      homeView()
    }
  }
}
refreshWorkspace()
detect(true)

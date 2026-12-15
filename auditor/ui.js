'use strict'
const el = id => document.getElementById(id)
let en = (localStorage.getItem('language') || navigator.language).startsWith('en')
let current, download, enabled = false, busy = false, error = 0
const t = (english, chinese) => en ? english : chinese
const words = {
  '访问分析':'Analytics','共享':'Sharing','第三方':'Third parties','跨境传输':'International transfers',
  '删除请求':'Deletion requests','撤回同意':'Consent withdrawal','数据保留':'Retention',
  '支付组件':'Payment tools','支付页面':'Checkout','内容分发':'Content delivery',
  '广告与衡量':'Advertising and measurement','字体资源':'Fonts','访问验证':'Access verification',
  '标签加载':'Tag loading','Google 标签服务':'Google tags','未识别':'Unknown',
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
function render() {
  document.documentElement.lang = t('en','zh-CN')
  const labels = {
    lang:t('中文','English'), title:t('Website privacy review','网站隐私证据报告'),
    intro:t('One visit · No consent clicks · Local analysis','单次访问 · 不点击同意 · 本地分析') +
      (enabled ? t(' · AI on request',' · AI 按需启用') : t(' · AI off',' · AI 关闭')),
    manual:t('Specify a policy URL (optional)','指定隐私政策网址（可选）'),
    policyHint:t('Only use an authorised official page. This replaces automatic discovery.','仅填写获授权的官方页面，将替代自动查找。'),
    address:t('Public URL you have permission to review','获授权的公开网址'),
    legend:t('Review checklists (optional)','复核法域（可选）'),
    AU:t('Australia · APPs','澳大利亚 APPs'), EU:t('EU · GDPR','欧盟 GDPR'),
    CN:t('China · PIPL','中国个人信息保护法'), start:t('Review website','开始观测'), demo:t('Run demo','运行内置示例')
  }
  for (const [key,value] of Object.entries(labels)) el(key).textContent = value
  report.replaceChildren()
  const status = el('status')
  status.textContent = t('Real visits expose your network address to the site and its resource providers.','真实访问会向目标站及其资源提供方暴露你的网络地址。')
  if (busy) status.textContent = t('Collecting evidence…','正在提取证据…')
  if (error) status.textContent = ({
    400:t('Check the public URL and page availability. Use HTTP(S) on port 80 or 443.','请检查公开网址和页面是否可用，仅支持 HTTP(S) 端口 80 或 443。'),
    429:t('Another review is running. Try again shortly.','请等当前观测结束。'),
    422:t('Check the URL and selected checklists.','请检查网址和所选法域。')
  })[error] || t('Review failed. Check the local server, Chrome and network.','观测失败，请检查本地服务、Chrome 和网络。')
  if (!current) return
  const d = current, p = d.policy
  status.textContent = (d.demo ? t('Simulated visit · ','模拟数据 · ') : '') + d.final_host + ' · ' +
    new Date(d.started_utc).toLocaleString(document.documentElement.lang)
  const a = add(report,'a',t('Download JSON','下载 JSON 报告'))
  a.download = 'privacy-report.json'
  a.href = download
  add(report,'button',t('Print / Save PDF','打印 / 另存为 PDF')).onclick = () => window.print()
  const metrics = add(report,'div',null,'metrics')
  const rows = d.comparison.rows
  for (const [n,name] of [[d.services.hosts.length,t('Cross-site hosts','跨站主机')],
      [d.cookies.length,t('Cookies','Cookie 数量')],[rows.filter(x=>x.status.startsWith('潜在')).length,t('Potential discrepancies','潜在差异')]]) {
    const cell = add(metrics,'div')
    add(cell,'strong',n)
    cell.append(name)
  }
  const detail = block(t('Evidence comparison','证据对照'),
    t('Topic matches do not establish a service relationship. Review scope and consent conditions. Up to three quotes per topic. Only simple denials are detected.',d.comparison.limits) +
    (p.truncated ? t(' Only the first 50,000 characters were analysed.',' 仅分析前 5 万字符。') : ''),'detail')
  if (p.collapsed_sections) add(detail,'p',t(
    'Collapsed sections: '+p.collapsed_sections+'. Appended from line '+p.collapsed_start_line+' before truncation. Verify each heading on the source page.',
    '已读取 '+p.collapsed_sections+' 个折叠区域，截断前从第 '+p.collapsed_start_line+' 行追加。请回原页核实章节归属。'))
  if (p.selection === 'manual') add(detail,'p',t('Manually selected policy. Check its scope and region.','使用手动指定的政策，请核实适用范围和地区。'))
  if (p.status === '正文较短，可能仅为简介') add(detail,'strong',label(p.status),'alert')
  if (!rows.length) add(detail,'p',t('No comparable observations or retention statements.','没有可对照的观测或保留声明。'))
  for (const item of rows) {
    const box = add(detail,'div',null,'finding')
    const heading = add(box,'strong',label(item.topic),item.status.startsWith('潜在')?'alert':'')
    add(heading,'span',label(item.status),'badge')
    const observed = item.cookies ? t('Cookies recorded: '+item.cookies.length,item.observed) :
      item.requests ? item.observed+' · '+item.requests.map(i=>'R'+(i+1)).join(', ') :
      t('Browser evidence cannot verify server-side retention.',item.observed)
    add(box,'p',observed)
    for (const c of item.citations) {
      add(box,'p',t('Line '+c.line+' · ','第 '+c.line+' 行　')+c.quote)
      if (enabled) modelButton(box,item.topic,c.quote)
    }
  }
  const hosts = d.services.hosts
  const panel = block(t('Third-party services','第三方服务'),
    (d.demo?t('Simulated locally. ','模拟请求，均由本地响应。'):'') +
    t('Exact host matches suggest typical uses. They do not establish delivery, tracking, data contents or destination country.',d.services.limits))
  for (const h of hosts) {
    const row = add(panel,'div',null,'service')
    add(row,'strong',h.service ? label(h.service)+' · '+label(h.category) : t('Unknown · Check the provider','未识别 · 需人工核对'))
    add(row,'div',h.host+' · '+h.request_indices.map(i=>{
      const req=d.third_party_attempts[i]
      return req.type+' × '+req.count
    }).join(', '))
    if (h.source) source(row,h.source,t('Provider documentation','服务商文档'))
  }
  block(t('Cross-site request attempts','跨站请求尝试'),d.third_party_attempts.map((x,i)=>'R'+(i+1)+' · '+x.host+' · '+x.type+' × '+x.count).join('\n'))
  block(t('Cookie snapshot','Cookie 快照'),d.cookies.map(x=>x.name+' @ '+x.domain+' · '+
    (x.cross_site?t('cross-site','跨站'):t('same-site','同站'))+' · Secure='+x.secure+' · HttpOnly='+x.httpOnly+' · SameSite='+x.sameSite).join('\n'))
  if (p.text) {
    const counts = Object.entries(p.matched_lines).map(([k,n])=>label(k)+' · '+n)
    block(t('Matching lines · Rules ','命中行数 · 规则 ')+p.rules_version,counts.join('\n')+'\n\n'+
      t('Up to five excerpts per topic. No match does not prove omission. Negative statements may match.','每项最多展示 5 条。未匹配不代表政策未披露。命中可能包含否定句。'))
    if (p.matched_lines['数据保留']) block(t('Retention review','数据保留 · 待核实'),t('Check the data type, retention period and start date. Browser evidence cannot verify server storage.','请确认数据类型、期限和起算点。浏览器无法验证服务器实际保存了多久。'))
  }
  block(t('Policy excerpts · ','政策摘录 · ')+label(p.status),[p.source,...(p.excerpts||[]).map(x=>
    t('Line '+x.line,'第 '+x.line+' 行')+' ['+label(x.topic)+'] '+x.quote)].filter(Boolean).join('\n')||t('No source available','没有可用来源'))
  if (p.sha256) block(t('Text digest · SHA-256','证据索引 · SHA-256'),p.sha256+'\n'+
    t('Rules / Services / Comparison: ','规则 / 服务目录 / 对照：')+[p.rules_version,d.services.version,d.comparison.version].join(' / '))
  const legal = d.legal_review
  if (legal.groups.length) block(t('Jurisdiction review · ','法域复核 · ')+legal.version,
    t('Confirm applicability first. Cross-site requests do not establish international transfers. Keywords do not establish compliance or violations.',legal.scope),'law')
  for (const g of legal.groups) {
    const lines = g.checks.map(c=>{
      const nums = [...new Set(c.excerpt_indices.map(i=>p.excerpts[i].line))]
      const article = en ? c.article.replace(/^第 /,'Arts. ').replace(/ 条$/,'').replaceAll('、',', ') : c.article
      return [label(c.topic),article,label(c.status)].join(' · ')+(nums.length?t(' (lines '+nums.join(', ')+')','（第 '+nums.join('、')+' 行）'):'')+
        '\n'+t(questions[g.code][c.topic],c.question)
    })
    source(block(labels[g.code],lines.join('\n\n')),g.source,t('Official text','查阅官方原文'))
  }
  block(t('Manual review','人工复核'),t('Check the provider and purpose against the original wording. One visit cannot establish absence. Requests may fail or be blocked. No legal conclusion is drawn.',[...d.review,d.limits].join('\n')))
  if (p.text) block(t('Original policy text','候选正文')+(p.truncated?t(' (truncated)','（已截断）'):''),p.text,'raw')
}
function modelButton(box,topic,quote) {
  const button = add(box,'button',t('Review only this quote with the local model','仅将本句交给本机模型复核'))
  const note = add(box,'p','','transient')
  button.onclick = async () => {
    button.disabled = true
    note.textContent = t('Reviewing locally…','正在本机复核…')
    try {
      const r = await fetch('/interpret',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topic,quote})})
      const result = await r.json()
      if (r.status === 422) {
        note.textContent = t('Check this passage manually. It may contain instructions or exceed input limits.','请人工复核，摘录可能含指令或超出输入限制。')
        return
      }
      if (r.ok && result.decision !== 'suggest') {
        const reasons = {
          unclear:t('Model is uncertain','模型无法确定'),
          mixed:t('Mixed statements','存在转折或双重否定'),
          conflict:t('Model and wording rules disagree','模型与用词规则不一致'),
          topic:t('Topic not verified','主题关联不足')
        }
        note.textContent = t('Manual review needed · ','转人工复核 · ') + (reasons[result.decision] || t('Insufficient evidence','证据不足'))
        return
      }
      note.textContent = r.ok ? [t('AI suggestion (excluded from report)','AI 建议（不计入报告）'),result.model,label(result.stance),result.evidence].join(' · ') :
        t('Model unavailable or citation could not be verified.','模型不可用或引用无法核对')
    } catch { note.textContent = t('Local model request failed.','模型调用失败') }
    finally { button.disabled = false }
  }
}
async function run(demo) {
  if (busy) return
  busy = true
  error = 0
  current = null
  if (download) URL.revokeObjectURL(download)
  const data = {demo,demo_language:t('en','zh'),url:demo?'':el('url').value,policy_url:demo?'':el('policyUrl').value.trim(),
    jurisdictions:Array.from(document.querySelectorAll('fieldset input:checked'),x=>x.value)}
  const controls = document.querySelectorAll('form input,form button')
  controls.forEach(x=>x.disabled=true)
  render()
  try {
    const r = await fetch('/audit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
    if (!r.ok) error = r.status
    else {
      current = await r.json()
      download = URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}))
    }
  } catch { error = 500 }
  finally {
    busy = false
    controls.forEach(x=>x.disabled=false)
    render()
  }
}
el('form').onsubmit = event => { event.preventDefault(); run(false) }
el('demo').onclick = () => run(true)
el('lang').onclick = () => {
  en = !en
  localStorage.setItem('language',t('en','zh'))
  render()
}
render()
fetch('/model').then(r=>r.json()).then(x=>{enabled=x.enabled;render()}).catch(()=>{})

// Only structured status counts and text explicitly composed for the recipient reach the paper.
function deliveryTopic(row,refs){
  const counts=row.counts
  const stages={verified:t('verified','已核实'),pending:t('awaiting review','待核实'),
    more:t('more evidence requested','需补充'),missing:t('not received','未收到')}
  const material=Object.entries(stages).filter(([key])=>counts[key])
    .map(([key,name])=>name+' '+counts[key]).join(' · ')
  const title=followupLibrary()[row.topic]?.title||t('Follow-up','跟进事项')
  return {title:[row.name,row.started?.slice(0,10),title,refs].filter(Boolean).join(' · '),
    reply:row.answered?t('Response recorded','已记录回复'):row.sent?t('Awaiting reply','待客户回复'):t('No dispatch recorded','未登记发送'),
    material:material||t('No materials registered','未登记材料')}
}

function deliverySection(paper,rows,tasks,records,short,reviews={}){
  const statuses={pending:t('Pending','待处理'),active:t('In progress','处理中'),resolved:t('Resolved','已解决')}
  const saved=tasks.flatMap((task,i)=>records[task.key]&&!dismissed(reviews[task.key])?[{id:followupId(i),title:task.title,...records[task.key]}]:[])
  if(!saved.length&&!rows.length)return
  const section=add(paper,'div',null,'deliveryUpdate')
  const resolved=saved.filter(r=>r.state==='resolved').length
  const heading=add(section,'h2',t('Client responses and actions','客户回复与整改进度'))
  if(saved.length){
    add(section,'p',t('Resolved among saved tasks','已登记任务中已解决')+'   '+resolved+' / '+saved.length+
      t('   ·   Linked retests ','   ·   已关联复测 ')+saved.filter(r=>r.retest).length,'progressNote')
  }
  if(short){
    heading.remove()
    if(rows.length)add(section,'p',t('Follow-up topics · ','跟进主题 · ')+rows.length+t('   /   Replies recorded · ','   /   已记录回复 · ')+rows.filter(x=>x.answered).length)
    return
  }
  if(rows.length){
    add(section,'p',t('Client statements and material checks are separate from browser observations.','客户陈述和材料核实结果与浏览器观测分开记录。'))
    for(const row of rows){
      const box=add(section,'div',null,'deliveryItem')
      add(box,'strong',row.title)
      add(box,'p',row.reply+'   /   '+row.material,'deliveryFacts')
      if(row.summary)add(box,'p',t('Reviewed summary · ','复核摘要 · ')+row.summary,'publicSummary')
    }
  }
  if(saved.length){
    add(section,'h3',t('Remediation by finding','各项发现的整改进度'))
    add(section,'p',t('These are recorded updates. Check the retest result before accepting a fix.','以下为已登记的进度。验收整改前，请核对复测结果。'))
    for(const task of saved){
      const line=add(section,'div',null,'deliveryTask')
      add(line,'strong',task.id+'   '+task.title)
      add(line,'span',[statuses[task.state],task.due&&t('Due ','截止 ')+task.due,task.retest&&t('Retest linked','已关联复测')].filter(Boolean).join(' · '))
    }
  }
}

// Send just the recipient's copy. No working forms, raw HTML, URLs to load or private records.
function clientCopy(root){
  return Array.from(root.childNodes,node=>{
    if(node.nodeType===Node.TEXT_NODE)return node.textContent
    const attrs={}
    if(node.className)attrs.class=node.className
    if(node.dataset.rank)attrs.rank=node.dataset.rank
    if(node.dataset.mode)attrs.mode=node.dataset.mode
    if(node.scope)attrs.scope=node.scope
    if(node.style.width)attrs.width=node.style.width
    if(node.style.breakInside)attrs.keep=node.style.breakInside
    if(node.localName==='img')attrs.jpeg=node.src.replace(/^data:image\/jpeg;base64,/,'')
    return [node.localName,attrs,clientCopy(node)]
  })
}

async function localClientPdf(paper){
  const response=await fetch('/export/client-pdf',{
    method:'POST',headers:{'Content-Type':'application/json','X-Client-Export':'1'},
    body:JSON.stringify({language:document.documentElement.lang,content:clientCopy(paper)}),
    signal:AbortSignal.timeout(40000)
  })
  if(!response.ok||response.headers.get('Content-Type')!=='application/pdf')throw Error('pdf')
  const blob=await response.blob()
  if(await blob.slice(0,5).text()!=='%PDF-')throw Error('pdf')
  return blob
}

function downloadCopy(blob,short){
  const link=document.createElement('a')
  const stamp=new Date().toISOString().slice(0,19).replace(/:/g,'-')
  link.download='privacy-'+(short?'summary':'review')+'-'+stamp+'Z.pdf'
  link.href=URL.createObjectURL(blob)
  try{link.click()}finally{setTimeout(()=>URL.revokeObjectURL(link.href),60000)}
  return link.download
}

// The preview and the print target share the same nodes. Discard approval on every edit.
async function reviewDelivery({load,build,send,updateClient,scenarios,groups=[],tasks=[],reviewer='',clientName='',clientDraft='',short=false,portfolio=false,drafts=false}){
  if(el('deliveryReview'))return
  el('clientPaper')?.remove()
  const dialog=add(document.body,'dialog',null,'transient')
  dialog.id='deliveryReview'
  dialog.setAttribute('aria-labelledby','deliveryTitle')
  const top=add(dialog,'div',null,'deliveryTop')
  const title=add(top,'h2',t('Prepare client report','准备客户报告'))
  title.id='deliveryTitle'
  const close=add(top,'button',t('Cancel','取消'))
  const content=add(dialog,'div',null,'deliveryScroll')
  const steps=portfolio?null:add(content,'div')
  if(steps)auditSteps(steps,4,!!current?.mode)
  const editor=add(content,'div',null,'deliveryEditor')
  const foot=add(dialog,'div',null,'deliveryControls')
  const status=add(foot,'small',t('Loading saved records…','正在读取已保存的记录…'))
  status.setAttribute('role','status')
  let checking=false
  close.onclick=()=>dialog.close()
  dialog.oncancel=e=>{if(checking)e.preventDefault()}
  dialog.onclose=()=>dialog.remove()
  dialog.showModal()
  let data
  try{data=await load()}catch{
    status.textContent=t('Cannot read the report. Check local storage and reopen.','无法读取报告，请检查本机存储后重新打开。')
    return
  }
  if(!dialog.open)return
  const fingerprint=d=>JSON.stringify({...d,generated:null})
  const initial=fingerprint(data)
  // Replies need a separate selection step before their approved summaries can be previewed.
  const live=!portfolio&&!data.topics.length&&!drafts
  dialog.classList.toggle('liveReview',live)
  const formats=add(editor,'div',null,'reportFormats')
  formats.hidden=portfolio
  formats.setAttribute('role','group')
  formats.setAttribute('aria-label',t('PDF contents','PDF 内容'))
  const full=add(formats,'button',t('Full report','完整报告'))
  const brief=add(formats,'button',t('Executive summary','管理层摘要'))
  full.id='fullFormat'
  brief.id='briefFormat'
  const intro=add(editor,'p',null,'deliveryNotice')
  let topicHint
  function chooseFormat(compact){
    short=compact
    full.setAttribute('aria-pressed',String(!short))
    brief.setAttribute('aria-pressed',String(short))
    intro.textContent=short?t('For decision makers. Includes priorities and totals, without the evidence appendix or detailed replies.','适合管理层。保留核查重点和进度统计，省略证据附录与回复明细。'):
      t('For the review team. Check evidence, identifiers and any screenshots before sharing.','适合核查团队。交付前请检查证据、标识信息和截图。')
    if(live)intro.textContent=short?
      t('Priorities and progress only. The evidence appendix is omitted.','只保留核查重点和进度，不含证据附录。'):
      t('Check evidence and personal details before sharing.','交付前请核对证据和个人信息，包括截图。')
    if(topicHint)topicHint.textContent=short?t('Select topics for the totals.','选择纳入统计的主题。'):
      t('Select topics and write a shareable summary. Internal replies, file names and attachments stay private.','选择需要交付的主题，按需填写可对外的摘要。内部回复、材料名称和附件不会自动加入。')
    for(const node of editor.querySelectorAll('.deliveryTopic details,.deliveryTopic label:has(textarea)'))node.hidden=short
  }
  full.onclick=()=>chooseFormat(false)
  brief.onclick=()=>chooseFormat(true)
  if(drafts)add(editor,'p',t('Unsaved task changes are excluded. Cancel to save them first.','有尚未保存的整改修改，本次不会纳入。可取消并先保存修改。'),'deliveryWarning')
  const people=add(editor,'div',null,'exportPeople')
  const name=add(add(people,'label',t('Reviewed by (required)','复核人（必填）')),'input')
  name.required=true
  name.id='reviewerName'
  name.maxLength=64
  name.autocomplete='off'
  name.value=reviewer
  name.placeholder=t('Name or team shown on the report','报告上显示的姓名或团队')
  let includeProfile,exportClient
  if(clientName){
    const label=add(editor,'label',null,'includeProfile')
    includeProfile=add(label,'input')
    includeProfile.type='checkbox'
    includeProfile.id='includeProfile'
    label.append(t('Show client name on this export · ','仅在本次导出显示客户名称 · ')+clientName)
  }else if(!portfolio){
    exportClient=add(add(people,'label',t('Client on PDF (optional)','PDF 客户名称（选填）')),'input')
    exportClient.id='exportClient'
    exportClient.maxLength=100
    exportClient.autocomplete='off'
    exportClient.spellcheck=false
    exportClient.value=clientDraft
    exportClient.placeholder=t('Leave blank to omit','留空则不显示客户名称')
  }
  let scenario
  if(scenarios){
    scenario=add(add(people,'label',t('Follow-up scenario (optional)','核查场景（选填）')),'select')
    scenario.id='reportScenario'
    scenario.add(new Option(t('Use existing evidence only','仅依据已有证据'),''))
    for(const [key,entry] of Object.entries(scenarios))scenario.add(new Option(entry.name,key))
  }
  const refs=new Map(groups.map(g=>[g.key,g.indices.map(followupId).join(', ')]))
  const entries=[]
  if(!portfolio&&!live){
    const n=Object.keys(data.tasks).length
    add(editor,'p',t('Findings and review tasks · ','发现与核查任务 · ')+tasks.length+t('   /   Saved task updates · ','   /   已登记整改 · ')+n)
  }
  if(data.topics.length){
    add(editor,'h3',t('Client follow-up','客户跟进'))
    topicHint=add(editor,'p')
  }
  for(const row of data.topics){
    const item=deliveryTopic(row,portfolio?'#'+row.id.slice(0,16):refs.get(row.topic))
    const box=add(editor,'div',null,'deliveryTopic')
    const label=add(box,'label')
    const pick=add(label,'input')
    pick.type='checkbox'
    pick.checked=true
    label.append(item.title)
    add(box,'p',item.reply+'   /   '+item.material)
    let summary
    if(!portfolio||!short){
      const privateInfo=add(box,'details')
      add(privateInfo,'summary',t('Internal records · excluded from PDF','查看内部记录 · 不写入 PDF'))
      privateInfo.ontoggle=async()=>{
        if(!privateInfo.open||privateInfo.dataset.loaded)return
        privateInfo.dataset.loaded='1'
        const info=add(privateInfo,'div',t('Loading…','正在读取…'))
        try{
          const records=await (await archiveRequest('/'+row.id+'/followups')).json()
          const record=records[row.topic]
          if(record.revision!==row.revision)throw Error()
          info.replaceChildren()
          for(const reply of record.replies)add(info,'p',new Date(reply.recorded).toLocaleDateString()+' · '+reply.text)
          for(const m of record.materials){
            const state=!m.received?t('Not received','未收到'):m.review==='verified'?t('Verified','已核实'):
              m.review==='more'?t('Needs more evidence','需补充'):t('Awaiting review','待核实')
            add(info,'p',m.name+' · '+state)
          }
          if(!info.childElementCount)add(info,'p',t('No reply or materials recorded.','暂无回复和材料。'))
        }catch{info.textContent=t('Record unavailable or changed. Reopen the report.','记录已变更或不可用，请重新打开报告。')}
      }
      summary=add(add(box,'label',t('Client-facing summary (optional)','客户可见摘要（选填）')),'textarea')
      summary.maxLength=480
      summary.rows=2
      summary.placeholder=t('Describe the reply, remaining gaps and agreed next action.','简述客户回复、尚缺的证据和约定的下一步。')
      pick.onchange=()=>{summary.disabled=!pick.checked}
    }
    entries.push({pick,item,summary,answered:row.answered})
  }
  chooseFormat(short)
  const instructions=add(content,'p',t('Check the preview, then confirm to download the PDF.','核对预览后勾选确认，即可下载 PDF。'),'saveInstructions')
  const jumps=add(live?editor:content,'div',null,'previewJumps')
  const sections=[]
  function trackSection(){
    if(!sections.length)return
    const top=content.getBoundingClientRect().top+32
    const end=content.scrollTop>0&&content.scrollTop+content.clientHeight>=content.scrollHeight-2
    const active=end?sections.at(-1):sections.filter(item=>item.section.getBoundingClientRect().top<=top).at(-1)||sections[0]
    for(const item of sections){
      if(item===active)item.jump.setAttribute('aria-current','location')
      else item.jump.removeAttribute('aria-current')
    }
  }
  content.addEventListener('scroll',trackSection,{passive:true})
  jumps.setAttribute('role','group')
  jumps.setAttribute('aria-label',t('Review sections','快速核对报告'))
  const preview=add(foot,'button',t('Preview report →','预览报告 →'))
  preview.id='previewDelivery'
  const back=add(foot,'button',t('Edit','返回编辑'))
  back.id='editDelivery'
  const approval=add(foot,'label')
  const confirm=add(approval,'input')
  confirm.id='approveDelivery'
  confirm.type='checkbox'
  approval.append(t('I checked the content and privacy of this report.','我已核对报告内容和隐私信息。'))
  const submit=add(foot,'button',portfolio?t('Open client PDF view','打开客户报告'):t('Print','打印'))
  submit.id='printDelivery'
  const download=add(foot,'button',t('Download PDF','下载 PDF'))
  download.id='downloadDelivery'
  download.hidden=portfolio
  function enableExport(allowed){
    submit.disabled=download.disabled=!allowed
  }
  let paper
  function edit(){
    sections.length=0
    jumps.replaceChildren()
    jumps.hidden=instructions.hidden=true
    paper?.remove()
    title.textContent=t('Prepare client report','准备客户报告')
    editor.hidden=preview.hidden=false
    back.hidden=approval.hidden=submit.hidden=download.hidden=true
    confirm.checked=false
    status.hidden=false
    content.scrollTop=0
    name.oninput()
  }
  name.oninput=()=>{
    preview.disabled=!name.value.trim()
    status.textContent=preview.disabled?t('Enter a reviewer or team name to preview.','请填写复核人或团队名称后预览。'):
      t('These edits apply to this export only. Nothing is sent automatically.','仅用于本次导出，系统不会自动发送。')
  }
  back.onclick=()=>{edit();name.focus({preventScroll:true})}
  confirm.onchange=()=>{
    enableExport(confirm.checked&&!!name.value.trim())
    if(live){
      status.hidden=true
      instructions.hidden=!confirm.checked
    }
  }
  function updateStamp(){
    const by=name.value.trim()
    paper.querySelector('.reviewStamp').textContent=by?
      t('Reviewed by · ','复核人 · ')+by+'   /   '+new Date().toLocaleDateString(document.documentElement.lang):
      t('Reviewer required before export','导出前需填写复核人')
  }
  function renderPaper(){
    paper?.remove()
    sections.length=0
    jumps.replaceChildren()
    const rows=entries.filter(e=>e.pick.checked).map(e=>({...e.item,answered:e.answered,summary:short?'':e.summary?.value.trim()}))
    paper=build(data,rows,!!includeProfile?.checked,short,exportClient?.value.trim(),scenarios?.[scenario?.value])
    instructions.hidden=portfolio
    add(paper.querySelector('.coverBand'),'div',null,'reviewStamp')
    updateStamp()
    paper.classList.add('draftPaper')
    for(const link of paper.querySelectorAll('a'))link.inert=true
    content.append(paper)
    if(!portfolio){
      for(const [selector,label] of [['.coverBand',t('Cover','封面')],['.appendix',t('Evidence','核查证据')],['.followUp',t('Action list','整改清单')]]){
        const section=paper.querySelector(selector)
        if(!section)continue
        const jump=add(jumps,'button',label)
        sections.push({section,jump})
        jump.onclick=()=>{
          content.scrollTop+=section.getBoundingClientRect().top-content.getBoundingClientRect().top-10
          section.tabIndex=-1
          section.focus({preventScroll:true})
        }
      }
      jumps.hidden=jumps.childElementCount<2
      trackSection()
    }
  }
  preview.onclick=()=>{
    if(!name.value.trim())return
    renderPaper()
    title.textContent=portfolio?t('Review before sharing','交付前核对'):t('Review before saving','保存前核对报告')
    editor.hidden=preview.hidden=status.hidden=true
    back.hidden=approval.hidden=submit.hidden=false
    download.hidden=portfolio
    confirm.checked=false
    enableExport(false)
    content.scrollTop=0
    title.tabIndex=-1
    title.focus({preventScroll:true})
  }
  submit.onclick=()=>deliver(false)
  download.onclick=()=>deliver(true)
  async function deliver(asFile){
    if(!confirm.checked||!name.value.trim()||checking||!paper)return
    const w=portfolio?window.open('','_blank'):null
    if(portfolio&&!w){status.hidden=false;status.textContent=t('Allow a local report tab.','请允许打开本地报告标签页。');return}
    if(w)w.opener=null
    editor.inert=true
    checking=close.disabled=back.disabled=confirm.disabled=true
    enableExport(false)
    if(asFile){
      instructions.hidden=true
      status.hidden=false
      status.textContent=t('Preparing your PDF locally…','正在本机生成 PDF…')
    }
    async function checkRecords(){
      const records=await load()
      if(initial!==fingerprint(records))throw Error('changed')
      return records
    }
    try{
      const fresh=await checkRecords()
      if(asFile){
        const blob=await localClientPdf(paper).catch(()=>{throw Error('pdf')})
        // Rendering can take several seconds. Never deliver a stale snapshot.
        await checkRecords()
        const filename=downloadCopy(blob,short)
        dialog.close()
        send(paper,null,fresh,filename)
        return
      }
      await Promise.all([...paper.querySelectorAll('img')].map(img=>img.decode()))
      await checkRecords()
      paper.classList.remove('draftPaper')
      for(const link of paper.querySelectorAll('a'))link.inert=false
      dialog.close()
      send(paper,w,fresh)
    }catch(e){
      w?.close()
      if(live)instructions.hidden=true
      status.hidden=false
      if(e.message==='pdf'){
        enableExport(true)
        status.textContent=t('PDF generation failed. Retry or choose Print and select Save as PDF. Your entries are still here.',
          'PDF 未能生成，填写内容已保留。可重试，或点「打印」后选择「另存为 PDF」。')
        return
      }
      confirm.checked=false
      status.textContent=e.message==='changed'?t('Records changed. Cancel and reopen to review the latest version.','记录已变更，请取消后重新打开，核对最新版本。'):
        t('Unable to verify the report. Reopen and retry.','暂时无法复核报告，请重新打开后重试。')
    }finally{editor.inert=false;checking=close.disabled=back.disabled=confirm.disabled=false}
  }
  if(live){
    steps.remove()
    editor.prepend(people)
    title.textContent=t('Review client PDF','核对客户 PDF')
    title.setAttribute('aria-current','step')
    const marker=document.createElement('b')
    marker.textContent='4'
    marker.setAttribute('aria-label',t('Step 4 of 4','第 4 步，共 4 步'))
    title.prepend(marker)
    close.textContent=t('Back','返回发现')
    close.setAttribute('aria-label',t('Back to findings','返回发现'))
    preview.hidden=true
    back.textContent=t('Edit details ↑','修改信息 ↑')
    back.onclick=()=>{content.scrollTop=0;name.focus({preventScroll:true})}
    content.tabIndex=0
    content.setAttribute('role','region')
    content.setAttribute('aria-label',t('Report preview and details','报告预览与信息'))
    content.onscroll=()=>{back.hidden=content.scrollTop<editor.offsetHeight}
    back.hidden=true
    foot.prepend(instructions)
    instructions.setAttribute('role','status')
    instructions.textContent=t('Ready to download. The PDF is generated locally.','已确认，可下载 PDF。文件在本机生成。')
    let approvalCleared=false
    function invalidate(){
      if(confirm.checked)approvalCleared=true
      confirm.checked=false
      enableExport(false)
      confirm.disabled=!name.value.trim()
      instructions.hidden=true
      status.hidden=!confirm.disabled&&!approvalCleared
      status.textContent=confirm.disabled?t('Enter the reviewer or team above.','请先填写上方的复核人或团队。'):
        t('Report changed. Review it again before confirming.','报告已修改，请重新核对后确认。')
    }
    function refresh(){
      content.scrollTop=0
      renderPaper()
      invalidate()
    }
    name.oninput=()=>{updateStamp();invalidate()}
    if(exportClient)exportClient.oninput=()=>{updateClient(paper,exportClient.value.trim());invalidate()}
    if(includeProfile)includeProfile.onchange=refresh
    if(scenario)scenario.onchange=refresh
    full.onclick=()=>{if(short){chooseFormat(false);refresh()}}
    brief.onclick=()=>{if(!short){chooseFormat(true);refresh()}}
    refresh()
  }else edit()
  name.focus({preventScroll:true})
}

// Fixed bilingual wording only. Client text never uses report prose, model output or notes.
function followupLibrary(){
  const policy=t('Policy owner','政策负责人'),web=t('Web team','网站团队')
  const data=t('Data owner','数据负责人'),privacy=t('Privacy team','隐私团队')
  function item(title,question,proof,owner,fix,retest){return {title,question,proof,owner,fix,retest}}
  return {
    source:item(t('Policy coverage','政策完整性'),
      t('Which complete notice applied to these pages on the review date?','检查当天，这些页面适用哪一版完整隐私政策？'),
      t('The official notice, effective date and any missing pages or attachments.','正式政策、生效日期及缺失的页面或附件。'),policy,
      t('If a link or section is missing, restore it and make the applicable version easy to find.','如链接失效或内容缺失，请修复入口并补齐适用版本。'),
      t('Open the notice again and compare the extracted sections with the original.','重新打开政策，逐节核对提取结果与原件。')),
    access:item(t('Unavailable pages','未能访问的页面'),
      t('Which approved entry should we use to review the unavailable pages?','未能访问的页面应通过哪个获授权的入口核查？'),
      t('Approved public entry points and any access conditions. Do not provide credentials.','获授权的公开入口及访问条件，无需提供登录凭据。'),web,
      t('Confirm the scope and arrange a permitted review with the site owner.','与网站负责人核对授权范围，安排允许的检查方式。'),
      t('Repeat the visit and record which pages loaded successfully.','重新检查，记录成功访问的页面。')),
    versions:item(t('Different notices','不同页面的政策版本'),
      t('Which language, region and effective date apply to each version of the notice?','不同页面的政策分别适用哪种语言、地区和生效日期？'),
      t('A page-to-version list and the approved publication history.','页面与版本对照表、已批准的发布记录。'),policy,
      t('Correct outdated links after confirming which differences are intentional.','先区分正常的地区差异，再更新指向旧版本的链接。'),
      t('Revisit each page in the same language and verify its policy version.','在相同语言设置下复查每个页面及政策版本。')),
    conflict:item(t('Scope of a policy statement','政策承诺的适用范围'),
      t('When does the statement excluding this activity apply? Are any features or user choices exceptions?','政策中关于不开展某项活动的说明在什么情况下适用？哪些功能或用户选择属于例外？'),
      t('The full clause, applicable exceptions and a redacted record of the same scenario.','完整条款、例外条件及相同场景的脱敏操作记录。'),privacy,
      t('Check that the same purpose and conditions apply. If a mismatch is confirmed, align the configuration and the approved notice.','先核对用途和条件。若确认不一致，请协调修正配置与政策表述。'),
      t('Repeat the same choice. Check that the observed behavior matches the applicable clause, including any exceptions.','在相同选择下复测，确认实际行为与适用条款及例外条件一致。')),
    provider:item(t('External service provider','外部服务商'),
      t('For each external address listed in the report, who operates it and which feature needs it?','请逐一说明报告中相关外部地址由谁运营、用于哪项网站功能。'),
      t('A list matching each address to a supplier, feature and business purpose.','外部地址、供应商、网站功能和业务用途的对照表。'),t('Site owner','网站负责人'),
      t('Trace the component that makes the request. Record its owner and remove it only if confirmed unnecessary.','查明哪个组件发起请求，补全负责人信息，确认无用途后再移除。'),
      t('Revisit the page. Each remaining address should match a supplier and purpose on the supplier list, and the feature should still work.','再次访问页面。每个仍在使用的地址都应能对应到供应商和用途，相关功能也应正常运行。')),
    cookies:item(t('Cookie choices','Cookie 与用户选择'),
      t('Which cookies are essential, and which are set before a choice, after rejection or after acceptance?','哪些 Cookie 是必需的？选择前、拒绝后和同意后分别会写入哪些 Cookie？'),
      t('A table of names, purposes and lifetimes in all three states. Exclude cookie values.','三种状态下的名称、用途与有效期对照表，请勿提供 Cookie 值。'),web,
      t('If optional cookies start outside the approved conditions, correct their triggers and expiry settings.','如可选 Cookie 在约定条件之外写入，请调整启用条件及有效期。'),
      t('Start fresh for each choice. Check that only the expected cookies appear before a choice, after rejection and after acceptance, with the agreed lifetimes.','每次使用无历史记录和 Cookie 的独立浏览环境。选择前、拒绝后和同意后出现的 Cookie 及其有效期都应与约定一致。')),
    tracking:item(t('Analytics and advertising','访问分析与广告'),
      t('Which actions, if any, are recorded for analytics or advertising, and when does recording begin?','哪些操作会被用于访问分析或广告？若有记录，从何时开始？'),
      t('A list of recorded actions and the settings that enable them. Omit visitor identifiers.','记录的操作清单和启用条件设置，请移除访客标识。'),web,
      t('Distinguish loading a tool from sending events. If events start too early, adjust when recording begins.','区分加载工具和发送行为记录。若确认记录过早，请调整启用条件。'),
      t('Repeat the action before a choice, after rejection and after acceptance. Check that activity is sent only under the agreed conditions.','在选择前、拒绝后和同意后重复同一操作，确认只在约定条件下发送行为记录。')),
    retention:item(t('Retention and deletion','保存期限与删除'),
      t('For each data type, when does the retention period start and when are backups deleted?','各类数据的保存期限从何时起算？备份何时删除？'),
      t('The retention schedule and one redacted example of a completed deletion, including backup expiry.','保存期限表和一份已完成删除的脱敏记录，含备份到期情况。'),data,
      t('Resolve gaps between the approved schedule, deletion jobs and backup settings.','核对批准的期限表、删除任务与备份设置，修正已确认的差异。'),
      t('Check that a test record and its backups were deleted on schedule. Use deletion records, not the browser alone.','核对删除记录，确认一条测试数据及其备份均按各自期限删除。仅靠浏览器无法验证。')),
    recipients:item(t('Recipients and sharing','接收方与共享'),
      t('Which organizations receive which data fields, and for what purpose?','哪些机构接收哪些数据字段？分别用于什么目的？'),
      t('A recipient and field list with the relevant agreement excerpts.','接收方与字段清单、相关协议摘录。'),privacy,
      t('Remove unnecessary fields and correct any gaps in the approved recipient list.','删除不必要的共享字段，补齐经确认的接收方信息。'),
      t('Compare a redacted sample of the outgoing fields with the approved list.','抽取一份脱敏记录，核对实际发送字段与批准清单。')),
    collection:item(t('Collection and purpose','收集内容与用途'),
      t('What is each field used for, and which fields can a person leave blank?','每个字段用于什么目的？哪些可以不填写？'),
      t('A blank form and a list of required fields with their purposes.','空白表单、必填字段及其用途清单。'),data,
      t('Make unnecessary required fields optional or remove them. Clarify any ambiguous purpose.','取消不必要的必填项或移除字段，补充说明不明确的用途。'),
      t('Test the form with optional fields blank and check the recorded fields.','留空选填项完成测试，核对实际记录的字段。')),
    transfer:item(t('Processing locations','处理地点'),
      t('Where is information processed and stored, including by subcontractors?','信息在哪些地区处理和存储？下游服务商涉及哪些地区？'),
      t('A data flow diagram, hosting regions and a subcontractor list.','数据流向图、托管地区和下游服务商清单。'),privacy,
      t('Confirm actual destinations before updating records. A domain alone cannot establish a transfer.','核实实际处理地点后再更新记录，不能仅凭域名判断跨境传输。'),
      t('Compare hosting settings and supplier confirmations with the updated record.','对照托管配置和供应商确认函复核更新后的记录。')),
    deletion:item(t('Deletion requests','删除请求'),
      t('How can someone request deletion and how is completion confirmed?','用户如何提出删除请求？如何确认处理已完成？'),
      t('The request procedure and a redacted example showing completion dates.','处理流程和一份含完成日期的脱敏示例。'),privacy,
      t('Repair missing handoffs to downstream teams and clarify who confirms completion.','补齐下游团队的交接步骤，明确由谁确认完成。'),
      t('Use a test account and check each handoff through the final response.','用测试账号走完流程，核对各处理环节及最终回复。')),
    withdrawal:item(t('Withdrawing consent','撤回同意'),
      t('How can a person withdraw consent and when does the choice take effect?','用户如何撤回同意？撤回后何时生效？'),
      t('The withdrawal steps and a redacted before-and-after record.','撤回步骤和撤回前后的脱敏记录。'),web,
      t('If the choice does not reach dependent services, correct the update process.','如撤回选择未同步至相关服务，请修复同步流程。'),
      t('Withdraw consent in a test account, return and verify the saved choice and behavior.','使用测试账号撤回同意，再次访问并核对选择与实际行为。')),
    service:item(t('Website components','网站外部组件'),
      t('Which site features use these external services? What information, if any, do the services receive?','哪些网站功能会用到这些外部服务？如会接收信息，具体包括哪些内容？'),
      t('A component inventory, its settings and the relevant notice clauses.','组件清单、相关设置及对应政策条款。'),web,
      t('Check the feature and purpose before changing settings. Remove unused components if confirmed.','先核实功能与用途，确认不再使用后再清理组件。'),
      t('Match each external address to a website feature and the policy wording that covers its use.','逐一核对外部地址对应的网站功能，并找出说明该用途的政策条款。'))
  }
}

// Group equivalent requests without losing the report's original task references.
function followupGroups(d,tasks){
  const library=followupLibrary(), groups=new Map()
  function include(key,index){
    if(!groups.has(key))groups.set(key,{key,...library[key],indices:[]})
    groups.get(key).indices.push(index)
  }
  tasks.forEach((task,i)=>{
    const row=taskRow(d,task.key)
    if(task.key.endsWith('coverage'))return include('source',i)
    if(task.key.endsWith('wording'))return include('versions',i)
    if(row){
      if((row.coverage&&row.coverage!=='extracted')||['无可用正文','原文覆盖不足'].includes(row.status))include('source',i)
      if(priority(row)==='alert'||row.citations?.some(c=>c.exception))include('conflict',i)
      if(row.status==='服务未识别')return include('provider',i)
    }
    const topic=focusByTopic[task.topic]
    include(task.topic==='Cookie'?'cookies':Object.hasOwn(library,topic)?topic:'service',i)
  })
  const result=[...groups.values()]
  if(d.pages?.some(page=>!page.report))result.unshift({key:'access',...library.access,indices:[]})
  return result
}

// A group may have been created by an earlier task. Order by this task's
// evidence needs, independently of the order of the client questionnaire.
function taskChecks(groups,index){
  const order=['source','conflict','provider']
  const weight=g=>order.includes(g.key)?order.indexOf(g.key):order.length
  return groups.filter(g=>g.indices.includes(index)).sort((a,b)=>weight(a)-weight(b))
}

const followupSelections=new WeakMap()
const followupId=i=>'A'+String(i+1).padStart(2,'0')

function clientRequestText(d,groups){
  if(!groups.length)return ''
  const text=[t('Privacy review · Questions and supporting materials','隐私核查 · 问题与所需材料')]
  if(d.demo)text.push(t('Simulated example','模拟示例'))
  if(d.mode==='pdf'||d.mode==='notice')text.push(t('Policy text only. We have not tested the website.','本次仅复核政策文字，未检查网站实际行为。'))
  text.push(t('Please reply by item. The codes refer to the review report. If an item does not apply, please explain briefly.','请逐项回复，括号内编号对应核查报告。如不适用，请简要说明原因。'),
    t('Please redact personal information and secrets. Do not send passwords, cookie values or raw logs.','请先移除个人信息和机密内容，不要提供密码、Cookie 值或原始日志。'))
  groups.forEach((group,i)=>{
    const refs=group.indices.map(followupId)
    text.push('',(i+1)+'. '+group.title+(refs.length?'  ['+refs.join(', ')+']':''),
      group.question,t('Please provide · ','请提供 · ')+group.proof)
  })
  return text.join('\n')
}

function setupFollowup(d,tasks,openTask,summary){
  const groups=followupGroups(d,tasks)
  if(!groups.length)return
  const excluded=followupSelections.get(d)||new Set()
  followupSelections.set(d,excluded)
  const launch=add(el('decision').querySelector('.decisionFoot'),'button',t('Client questions','客户核查清单'))
  launch.id='clientQuestions'
  launch.setAttribute('aria-haspopup','dialog')
  const shortcut=add(summary,'button',t('Client questions & remediation','客户核查清单与整改建议'),'requestShortcut')
  summary.querySelector('h2').after(shortcut)
  shortcut.setAttribute('aria-haspopup','dialog')
  launch.onclick=()=>openChecklist(launch.classList.contains('nextPrimary')?launch.dataset.question:null)
  shortcut.onclick=()=>openChecklist()
  launch.openQuestion=openChecklist
  function openChecklist(key){
    // Only reorder the on-screen list. Keep the draft, selections and task IDs intact.
    const target=groups.find(g=>g.key===key)
    const display=target?[target,...groups.filter(g=>g!==target)]:groups
    const dialog=add(report,'dialog',null,'followup transient')
    dialog.id='followup'
    dialog.setAttribute('aria-labelledby','followupTitle')
    dialog.onclose=()=>dialog.remove()
    const header=add(dialog,'div',null,'followupHead')
    const top=add(header,'div',null,'followupRow')
    const title=add(top,'h2',t('Follow-up checklist','核查清单'))
    title.id='followupTitle'
    const close=add(top,'button','×','closeFollowup')
    close.setAttribute('aria-label',t('Close','关闭'))
    close.onclick=()=>dialog.close()
    const tabs=add(header,'div',null,'followupRow')
    const ask=add(tabs,'button',t('For the client','客户版'))
    const internal=add(tabs,'button',t('Internal action plan','内部整改建议'))
    ask.id='askClient'
    internal.id='internalPlan'
    const content=add(dialog,'div',null,'followupBody')
    const footer=add(dialog,'div',null,'followupFoot')
    const chosen=()=>groups.filter(g=>!excluded.has(g.key))
    const leaveTracker=trackQuestions(dialog,tabs,content,footer,groups,chosen,close)
    function view(inside){
      if(!leaveTracker())return
      ask.setAttribute('aria-pressed',String(!inside))
      internal.setAttribute('aria-pressed',String(inside))
      content.replaceChildren()
      footer.replaceChildren()
      footer.hidden=inside
      content.scrollTop=0
      if(inside){
        add(content,'p',t('For your team only. Confirm the facts before making changes. Open a task to assign an owner or record a retest.','仅供内部使用。先核实情况，再决定是否整改。打开任务可指定责任人或记录复测。'))
        for(const g of groups){
          const section=add(content,'article')
          const h=add(section,'h3',g.title)
          add(h,'small',g.owner)
          add(section,'p',g.fix)
          add(section,'strong',t('How to verify','如何复测'))
          add(section,'p',g.retest)
          const links=add(section,'div',null,'followupRow taskRefs')
          for(const i of g.indices){
            const link=add(links,'button',t('Open task ','查看任务 ')+followupId(i)+' ↗')
            link.onclick=()=>{dialog.close();openTask(i)}
          }
          if(!g.indices.length)add(links,'small',t('Review page coverage before creating a task.','请先补查未能访问的页面。'))
        }
        return
      }
      add(content,'p',t('Only checked items go into the draft.','仅勾选的问题会加入文稿。编号对应报告中的任务。'))
      const controls=add(content,'div',null,'followupRow')
      const count=add(controls,'strong')
      const all=add(controls,'button',null,'pickQuestions')
      const list=add(content,'div')
      const status=add(footer,'small')
      status.setAttribute('role','status')
      const buttons=add(footer,'div',null,'followupRow')
      const preview=add(buttons,'button',t('Preview text','预览文案'))
      const save=add(buttons,'button',t('Download TXT','下载 TXT'))
      const copy=add(buttons,'button',t('Copy for client','复制给客户'))
      preview.id='previewQuestions'
      copy.id='copyQuestions'
      save.id='downloadQuestions'
      const text=add(content,'textarea')
      text.readOnly=true
      text.id='clientDraft'
      text.hidden=true
      text.setAttribute('aria-label',t('Client text','客户版文案'))
      function togglePreview(on){
        text.hidden=!on
        list.hidden=controls.hidden=on
        preview.textContent=on?t('Edit selection','返回选择'):t('Preview text','预览文案')
        if(on){text.focus();text.select()}
        else content.scrollTop=0
      }
      function update(){
        const selected=chosen()
        count.textContent=t(`${selected.length} of ${groups.length} selected`,`已选 ${selected.length} / ${groups.length} 项`)
        copy.textContent=t(`Copy (${selected.length})`,`复制已选（${selected.length}）`)
        all.textContent=selected.length===groups.length?t('Clear all','清空选择'):t('Select all','全选')
        copy.disabled=save.disabled=preview.disabled=!selected.length
        text.value=clientRequestText(d,selected)
        status.textContent=t('Local only. No addresses, policy quotes, internal notes or action plans are included.','仅在本机生成。客户版不含网址、政策原文、内部备注和整改建议。')
      }
      display.forEach(g=>{
        const label=add(list,'label',null,'requestItem')
        if(g===target)label.classList.add('linkedQuestion')
        const check=add(label,'input')
        check.type='checkbox'
        check.checked=!excluded.has(g.key)
        check.value=g.key
        check.onchange=()=>{
          if(check.checked)excluded.delete(g.key)
          else excluded.add(g.key)
          update()
        }
        const block=add(label,'span')
        if(g===target)add(block,'small',t('Suggested lead · ','建议负责人 · ')+g.owner,'questionLead')
        add(block,'strong',g.title)
        add(block,'small',g.indices.map(followupId).join(' · '),'requestIds')
        add(block,'span',g.question)
        add(block,'span',t('Please provide · ','请提供 · ')+g.proof,'requestProof')
      })
      all.onclick=()=>{
        const next=chosen().length!==groups.length
        for(const box of list.querySelectorAll('input')){
          box.checked=next
          if(next)excluded.delete(box.value)
          else excluded.add(box.value)
        }
        update()
      }
      preview.onclick=()=>togglePreview(text.hidden)
      copy.onclick=async()=>{
        const draft=text.value
        try{
          await navigator.clipboard.writeText(draft)
          if(text.value===draft)status.textContent=t('Copied. Review before sending.','已复制，请核对后再发送。')
        }catch{
          togglePreview(true)
          status.textContent=t('Automatic copy unavailable. Use your device’s Copy command.','无法自动复制。已选中文案，请使用设备的复制功能。')
        }
      }
      save.onclick=()=>{
        const link=document.createElement('a')
        link.href=URL.createObjectURL(new Blob(['\uFEFF',text.value],{type:'text/plain;charset=utf-8'}))
        link.download='privacy-client-questions.txt'
        link.click()
        setTimeout(()=>URL.revokeObjectURL(link.href),30000)
      }
      update()
    }
    ask.onclick=()=>view(false)
    internal.onclick=()=>view(true)
    view(false)
    dialog.showModal()
    const linked=content.querySelector('.linkedQuestion')
    if(linked){
      linked.querySelector('input').focus({preventScroll:true})
      const box=content.getBoundingClientRect(),item=linked.getBoundingClientRect()
      content.scrollTop=Math.max(0,Math.min(item.top-box.top-6,item.bottom-box.bottom+8))
    }
  }
}

function reminderText(stage){
  return {draft:t('Not sent','待发送'),waiting:t('Awaiting reply','待客户回复'),
    missing:t('Materials needed','待补材料'),review:t('Review reply','待核对回复'),
    closed:t('Closed','已结束')}[stage]
}

function openCorrespondence(topic){
  // A reminder already identifies the topic, even while the suggested question is loading.
  el('clientQuestions')?.openQuestion(topic)
  const tab=el('trackClient')
  if(tab){tab.dataset.topic=topic;tab.click()}
}

function trackQuestions(dialog,tabs,content,footer,groups,chosen,close){
  const tab=add(tabs,'button',t('Replies & materials','回复与材料'))
  tab.id='trackClient'
  tab.setAttribute('aria-pressed','false')
  tabs.insertBefore(tab,el('internalPlan'))
  let dirty=false,saving=false
  const leave=()=>!saving&&(!dirty||confirm(t('Discard unsaved follow-up changes?','放弃尚未保存的跟进修改？')))
  close.onclick=()=>{if(leave())dialog.close()}
  dialog.oncancel=e=>{if(!leave())e.preventDefault()}
  const unload=e=>{if(dirty||saving){e.preventDefault();e.returnValue=''}}
  window.addEventListener('beforeunload',unload)
  dialog.addEventListener('close',()=>window.removeEventListener('beforeunload',unload))
  tab.onclick=async()=>{
    if(tab.getAttribute('aria-pressed')==='true')return
    for(const b of tabs.children)b.setAttribute('aria-pressed',String(b===tab))
    content.replaceChildren()
    footer.replaceChildren()
    footer.hidden=true
    const panel=add(content,'div',null,'trackPanel')
    const key=storedId
    if(!key){
      add(panel,'p',t('Save this report on this device to record replies, materials and reminders. This never sends a message.','先将报告保存到本机，即可记录回复、收集材料和设置提醒。系统不会发送消息。'))
      const start=add(panel,'button',t('Save report and continue','保存报告并继续'))
      start.id='startTracking'
      start.onclick=async()=>{
        const topic=groups.find(g=>g.key===tab.dataset.topic)?.key||chosen()[0]?.key||groups[0].key
        const reportAtStart=current
        saving=true
        start.disabled=true
        const result=await saveCurrent(true)
        saving=false
        start.disabled=false
        if(current===reportAtStart&&storedId){
          dialog.close()
          openCorrespondence(topic)
        }else if(result!==false)start.textContent=t('Save failed. Retry','保存失败，请重试')
      }
      return
    }
    const path='/'+key+'/followups'
    panel.textContent=t('Loading…','正在读取…')
    let records
    try{records=await (await archiveRequest(path)).json()}
    catch{panel.textContent=t('Cannot load records. Reopen this tab to retry.','无法读取记录，请重新打开此标签页。');return}
    if(!panel.isConnected)return
    panel.replaceChildren()
    const select=add(add(panel,'label',t('Question','核查问题')),'select')
    select.id='trackTopic'
    const editor=add(panel,'div')
    footer.hidden=false
    const actions=add(footer,'div',null,'followupRow')
    const message=add(actions,'small')
    message.setAttribute('role','status')
    const batch=add(actions,'button',t('Log selected as sent','登记已发送'))
    batch.id='markSent'
    const save=add(actions,'button',t('Save follow-up','保存跟进'))
    save.id='saveFollowup'
    function show(topic,saved=false){
      dirty=false
      editor.replaceChildren()
      select.replaceChildren()
      for(const g of groups){
        const rec=records[g.key]
        const stage=!rec?null:rec.closed?'closed':!rec.sent?'draft':!rec.replies.length?'waiting':
          rec.materials.some(m=>!m.received||m.review==='more')?'missing':'review'
        select.add(new Option(g.title+(stage?' · '+reminderText(stage):''),g.key))
      }
      select.value=topic
      const pending=chosen().filter(g=>!records[g.key]?.sent&&!records[g.key]?.closed)
      batch.hidden=!pending.length
      batch.textContent=t('Log selected as sent ('+pending.length+')','登记所选已发送（'+pending.length+'）')
      batch.onclick=async()=>{
        if(dirty){message.textContent=t('Save this item first.','请先保存当前修改。');return}
        const prompt=t('Already sent these items outside the app? Record today as the sending date for the following client selections. No message will be sent.',
          '已通过其他渠道发送以下问题？将为客户版中勾选的下列事项登记今天的发送日期。系统不会发送消息。')
        if(!confirm(prompt+'\n\n'+pending.map(g=>'• '+g.title).join('\n')))return
        saving=batch.disabled=save.disabled=panel.inert=true
        try{
          const r=await archiveRequest(path+'/sent',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({topics:pending.map(g=>g.key)})})
          const result=await r.json()
          records=result.records
          show(topic)
          message.textContent=t('Logged '+result.count+'. Nothing sent.','已登记 '+result.count+' 项，未发送消息。')
          refreshWorkspace()
        }catch{message.textContent=t('Could not save. Please retry.','登记失败，请重试。')}
        finally{saving=batch.disabled=save.disabled=panel.inert=false}
      }
      select.onchange=()=>{if(leave())show(select.value);else select.value=topic}
      const group=groups.find(g=>g.key===topic)
      const rec=records[topic]||{revision:0,replies:[],materials:[]}
      const now=new Date()
      const today=new Date(now.getTime()-now.getTimezoneOffset()*60000).toISOString().slice(0,10)
      add(editor,'p',group.question,'trackQuestion')
      const dates=add(editor,'div',null,'trackDates')
      function dateField(id,name,value){
        const input=add(add(dates,'label',name),'input')
        input.id=id
        input.type='date'
        input.value=value||''
        return input
      }
      const sent=dateField('sentOn',t('Sent on · blank if unsent','发送日期 · 未发留空'),rec.sent)
      sent.max=today
      const due=dateField('followDue',t('Follow up on','下次跟进日期'),rec.due)
      add(editor,'small',t('Record only. Use your usual channel to send. Reminders appear on Home.','仅登记，请自行联系客户。提醒显示在首页。'))
      if(rec.replies.length){
        const log=add(editor,'details')
        add(log,'summary',t('Previous replies','历次回复')+' ('+rec.replies.length+')')
        for(const r of [...rec.replies].reverse()){
          add(log,'small',new Date(r.recorded).toLocaleString(document.documentElement.lang))
          add(log,'p',r.text,'replyEntry')
        }
      }
      const reply=add(add(editor,'label',t('Add a reply summary','新增客户回复摘要')),'textarea')
      reply.id='clientReply'
      reply.rows=2
      reply.maxLength=2000
      reply.placeholder=t('Omit personal data, passwords and identifiers.','请省略个人信息、密码和身份标识。')
      const head=add(editor,'div',null,'followupRow')
      const progress=add(head,'strong')
      function countMaterials(){
        const boxes=list.querySelectorAll('input[type=checkbox]')
        const n=Array.from(boxes).filter(box=>box.checked).length
        progress.textContent=t('Supporting materials','证明材料')+(boxes.length?t(' · '+n+' of '+boxes.length+' received',' · 已收 '+n+' / '+boxes.length):'')
      }
      const plus=add(head,'button',t('+ Add item','＋ 添加材料'))
      plus.id='addMaterial'
      add(editor,'small',group.proof)
      const list=add(editor,'div')
      list.addEventListener('change',countMaterials)
      const change=()=>{dirty=true;message.textContent=t('Unsaved changes','有修改尚未保存')}
      editor.oninput=change
      editor.onchange=change
      function material(m={}){
        const row=add(list,'div',null,'materialRow')
        const title=add(row,'input')
        title.maxLength=120
        title.placeholder=t('Material name or internal reference','材料名称或内部编号')
        title.setAttribute('aria-label',title.placeholder)
        title.value=m.name||''
        const line=add(row,'div',null,'followupRow')
        const check=add(line,'label')
        const received=add(check,'input')
        received.type='checkbox'
        received.checked=!!m.received
        check.append(t('Received','已收到'))
        const review=add(line,'select')
        review.className='materialReview'
        review.setAttribute('aria-label',t('Material verification','材料核实结果'))
        for(const [id,name] of [['pending',t('Awaiting review','待核实')],['verified',t('Verified','已核实')],['more',t('Needs more evidence','需补充')]])
          review.add(new Option(name,id))
        review.value=m.review||'pending'
        function syncReview(){
          review.hidden=!received.checked
          if(review.hidden)review.value='pending'
        }
        title.oninput=()=>{review.value='pending'}
        received.onchange=syncReview
        syncReview()
        let token=m.attachment,file
        function attach(){
          file=add(row,'input')
          file.type='file'
          file.accept='.pdf,.png,.jpeg,.jpg'
          file.setAttribute('aria-label',t('Optional file','可选附件'))
          file.onchange=()=>{
            received.disabled=!!file.files.length
            if(file.files.length)received.checked=true
            review.value="pending"
            syncReview()
          }
        }
        if(token){
          received.disabled=true
          const get=add(line,'button',t('Download','下载')+' '+m.kind.toUpperCase())
          get.onclick=async()=>{
            try{
              const r=await archiveRequest(path+'/'+topic+'/file/'+token)
              const a=document.createElement('a')
              a.href=URL.createObjectURL(await r.blob())
              a.download='material.'+m.kind
              a.click()
              setTimeout(()=>URL.revokeObjectURL(a.href),30000)
            }catch{message.textContent=t('File unavailable.','附件不可用。')}
          }
        }else attach()
        const remove=add(line,'button',t('Remove','移除'))
        remove.onclick=()=>{
          if(token&&!confirm(t('Remove this material and its attachment on save?','保存后将删除这项材料及附件，确定移除？')))return
          row.remove();plus.disabled=false;countMaterials();change()
        }
        plus.disabled=list.children.length>=12
        row.read=async()=>{
          const item={name:title.value.trim(),received:received.checked,review:review.value,attachment:token||null}
          if(!item.name){title.focus();throw Error('name')}
          const selected=file?.files[0]
          if(selected){
            if(!selected.size||selected.size>2097152)throw Error('size')
            item.upload=await new Promise((resolve,reject)=>{
              const reader=new FileReader()
              reader.onload=()=>resolve(reader.result.split(',')[1])
              reader.onerror=()=>reject(Error('size'))
              reader.readAsDataURL(selected)
            })
          }
          return item
        }
        return title
      }
      rec.materials.forEach(material)
      countMaterials()
      plus.onclick=()=>{material().focus();countMaterials();change()}
      add(editor,'small',t('Optional redacted PDF, PNG or JPEG, up to 2 MiB each. Add one file per save. Only open trusted files.','可选脱敏 PDF、PNG 或 JPEG，单份不超过 2 MiB，每次保存可新增一份附件。只打开可信文件。'))
      const end=add(editor,'label',null,'trackEnd')
      const closed=add(end,'input')
      closed.id='followClosed'
      closed.type='checkbox'
      closed.checked=!!rec.closed
      end.append(t('End follow-up and clear reminder. Remediation stays separate.','结束跟进并移除提醒，不改变整改状态。'))
      message.textContent=saved?t('Saved locally','已保存到本机'):t('Private · excluded from client exports','仅内部使用，不进入客户导出')
      content.scrollTop=0
      save.onclick=async()=>{
        if(!sent.reportValidity()||!due.reportValidity())return
        if(!sent.value&&(reply.value.trim()||rec.replies.length)){
          message.textContent=t('Enter the sending date before recording a reply.','请先填写发送日期，再记录回复。')
          sent.focus();return
        }
        if([...list.querySelectorAll('input[type=file]')].filter(f=>f.files.length).length>1){
          message.textContent=t('Add one file per save.','请每次只新增一份附件。');return
        }
        saving=save.disabled=batch.disabled=true
        panel.inert=true
        message.textContent=t('Saving…','正在保存…')
        try{
          const materials=await Promise.all([...list.children].map(row=>row.read()))
          const body={revision:rec.revision,sent:sent.value||null,due:due.value||null,closed:closed.checked,reply:reply.value.trim(),materials}
          const r=await archiveRequest(path+'/'+topic,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
          records[topic]=await r.json()
          el('workChecklist')?.refresh()
          show(topic,true)
          refreshWorkspace()
        }catch(e){
          message.textContent=({name:t('Enter a material name.','请填写材料名称。'),size:t('Use a file up to 2 MiB.','请选择不超过 2 MiB 的文件。'),
            409:t('Updated elsewhere. Copy your draft before reopening.','其他页面已更新，请复制草稿后重新打开。'),
            413:t('Storage limit reached. Save without a file.','超出备份容量，请移除新附件后保存。'),
            422:t('Check dates and file format.','请核对日期及附件格式。')})[e.message]||t('Save failed. Please retry.','保存失败，请重试。')
        }finally{panel.inert=false;saving=save.disabled=batch.disabled=false}
      }
    }
    show(groups.find(g=>g.key===tab.dataset.topic)?.key||chosen()[0]?.key||groups[0].key)
    delete tab.dataset.topic
  }
  return ()=>{
    if(!leave())return false
    dirty=false
    tab.setAttribute('aria-pressed','false')
    return true
  }
}

// These shortcuts use the same fixed questions as the client draft. They do not
// change the selection, expose saved notes or send a request.
function focusQuestion(key){
  el('clientQuestions').openQuestion(key)
}

function priorityName(rank){
  return [null,t('Check first','优先核实'),t('Gather evidence','补充证据'),t('Routine check','常规核对')][rank]
}

const briefViews=new WeakMap()
function actionViews(card,d,tasks,groups,highlights,chart,openTask){
  const switcher=add(card,'div',null,'actionViews')
  switcher.setAttribute('role','group')
  switcher.setAttribute('aria-label',t('Review actions','核查工作'))
  const materials=add(card,'div',null,'actionRows')
  const plan=add(card,'div',null,'actionRows')
  const views=[
    ['focus',t('Key issues','重点问题'),highlights],
    ['materials',t('What to request','所需材料'),materials],
    ['plan',t('Priorities','整改顺序'),plan]
  ]
  const heading=card.querySelector('h2'), original=heading.textContent
  let data=null,failed=false
  function show(which){
    briefViews.set(d,which)
    const remaining=ordered.filter(({x})=>stillOpen(x,data))
    const focusTitle=card.focusTitle||original
    heading.textContent=which==='materials'?t('Check what you have before asking for more','先核对已有材料，再请客户补充'):
      which==='plan'&&remaining.length?t('Review open tasks in priority order','按优先顺序核对未解决的任务'):focusTitle
    for(const [id,,panel] of views){
      panel.hidden=id!==which
      el('view-'+id).setAttribute('aria-pressed',String(!panel.hidden))
    }
    chart.hidden=which!=='focus'||!remaining.length
    if(which==='materials')drawMaterials()
    if(which==='plan')drawPlan()
  }
  for(const [id,label,panel] of views){
    const button=add(switcher,'button',label)
    button.id='view-'+id
    panel.id='brief-'+id
    button.setAttribute('aria-controls',panel.id)
    button.onclick=()=>show(id)
  }
  const ordered=reviewOrder(d,tasks)
  const positions=new Map(ordered.map(({i},pos)=>[i,pos]))
  const resolved=i=>data?.tasks[tasks[i].key]?.state==='resolved'
  function note(panel){
    panel.replaceChildren()
    if(failed)add(panel,'p',t('Saved progress unavailable. Showing the original review.','未能读取跟进进度，以下为原审计记录。'),'alert')
    else if(storedId&&!data)add(panel,'p',t('Loading saved progress…','正在读取跟进进度…'))
  }
  function drawMaterials(){
    note(materials)
    add(materials,'p',t('Ask for redacted copies only. Check existing records before requesting more. Never request passwords, cookie values or raw logs.',
      '先核对已有材料，缺什么再索取。只收脱敏副本，无需密码、Cookie 值或原始日志。'))
    const topics=new Map((data?.topics||[]).map(row=>[row.topic,row]))
    const items=groups.map(g=>{
      const counts=topics.get(g.key)?.counts
      const outstanding=counts?counts.missing+counts.more:0
      const done=g.indices.length>0&&g.indices.every(resolved)
      const rank=g.indices.reduce((best,i)=>Math.min(best,positions.get(i)),g.indices.length?Infinity:-1)
      const order=outstanding?0:counts?.pending?1:counts?.verified||done?3:2
      return {g,counts,outstanding,done,rank,order}
    }).sort((a,b)=>a.order-b.order||a.rank-b.rank)
    for(const {g,counts,outstanding,done} of items){
      if(!counts&&g.indices.length&&g.indices.every(i=>dismissed(data?.reviews?.[tasks[i].key])))continue
      const row=add(materials,'article',null,'requestSummary')
      row.dataset.topic=g.key
      const top=add(row,'div',null,'actionTitle')
      add(top,'strong',g.title)
      const status=[
        outstanding&&t(outstanding+' missing or insufficient','待补充 '+outstanding+' 份'),
        counts?.pending&&t(counts.pending+' awaiting review','待核实 '+counts.pending+' 份'),
        counts?.verified&&t(counts.verified+' verified','已核实 '+counts.verified+' 份')
      ].filter(Boolean).join(' · ')||(done?t('Linked tasks resolved','关联任务已解决'):t('Suggested','建议核对'))
      add(top,'small',status,'actionState')
      add(row,'p',g.proof)
      add(row,'small',[g.owner,...g.indices.map(followupId)].join(' · '))
      const bar=add(row,'div',null,'actionButtons')
      add(bar,'button',t('View question','查看问题')).onclick=()=>focusQuestion(g.key)
      add(bar,'button',t('Replies & materials','回复与材料')).onclick=()=>openCorrespondence(g.key)
    }
  }
  function drawPlan(){
    note(plan)
    add(plan,'p',t('Check the facts before changing the site. Priority indicates what to review first, not a legal finding.',
      '按以下顺序核实情况，确认有问题再安排整改。优先级不代表违法程度。'))
    const closed=[],excluded=[]
    const reasons=[null,t('The policy and the observation may conflict. Compare the same conditions first.','政策与观测可能不一致，先核对是否处于相同条件。'),
      t('Information is missing or the purpose is unclear. Ask for supporting records.','证据不足或用途不清，先请负责人提供记录。'),
      t('Check the wording against everyday practice.','对照日常操作，确认政策表述与实际做法一致。')]
    const buckets=[[],[],[],[]]
    for(const {x,i,confirmed} of workOrder(d,tasks,data?.tasks,data?.reviews)){
      const bucket=dismissed(data?.reviews?.[x.key])?excluded:resolved(i)?closed:buckets[confirmed?0:x.rank]
      bucket.push(i)
    }
    function task(parent,i){
      const x=tasks[i]
      const checks=taskChecks(groups,i).map(group=>reportAdvice(d,x,group))
      const row=add(parent,'article',null,'priorityTask')
      row.dataset.task=x.key
      const head=add(row,'div',null,'actionTitle')
      add(head,'strong',followupId(i)+' · '+plainTaskTitle(d,x))
      const state=data?.tasks[x.key]
      if(state)add(head,'small',resolved(i)?t('Resolved','已解决'):state.state==='active'?t('In progress','处理中'):t('Pending','待处理'),'actionState')
      const review=data?.reviews?.[x.key]
      if(reviewLine(review))add(row,'p',reviewLine(review),'humanVerdict')
      const source=taskRow(d,x.key)
      add(row,'p',source?findingSummary(source)[0]:x.reason)
      if(dismissed(review)){
        add(row,'small',t('No corrective action suggested for this finding.','本项无需安排整改。'))
      }else if(resolved(i)){
        add(row,'small',state.retest?t('Retest linked. Check the result in the task.','已关联复测记录，请在任务中核对结果。'):
          t('Marked resolved without a linked retest. Check the supporting records.','已标记解决，未关联复测记录。请核对处理依据。'),'resolutionNote')
      }else{
        if(!checks.length)add(row,'p',x.action,'actionFix')
        for(const group of checks){
          add(row,'p',group.owner+' · '+group.fix,'actionFix')
          const detail=add(row,'details')
          add(detail,'summary',t('How to check the fix','如何复测')+(checks.length>1?' · '+group.title:''))
          add(detail,'p',group.retest)
        }
      }
      add(row,'button',t('Open task','查看任务')).onclick=()=>openTask(i)
    }
    if(!tasks.length)add(plan,'p',t('Check unavailable pages before assigning tasks.','先确认未能访问的页面，再安排任务。'))
    else if(closed.length===tasks.length)add(plan,'p',t('All recorded tasks are resolved. Review remaining evidence separately.','已登记任务均已解决，请另行核对剩余证据。'))
    for(const rank of [0,1,2,3]){
      const indices=buckets[rank]
      if(!indices.length)continue
      const group=add(plan,'div',null,'priorityGroup')
      group.dataset.rank=rank
      add(group,'h3',(rank?priorityName(rank):t('Confirmed issues','已确认问题'))+' · '+indices.length)
      add(group,'small',reasons[rank]||t('Check ownership, deadlines and retest evidence.','核对责任人、截止日期和复测依据。'))
      for(const i of indices)task(group,i)
    }
    if(excluded.length){
      const group=add(plan,'details',null,'excludedTasks')
      add(group,'summary',t('No action after review','复核后无需整改')+' · '+excluded.length)
      for(const i of excluded)task(group,i)
    }
    if(closed.length){
      const done=add(plan,'details',null,'doneTasks')
      add(done,'summary',t('Resolved','已解决')+' · '+closed.length)
      for(const i of closed)task(done,i)
    }
  }
  card.updateActions=(records,unavailable)=>{
    data=records
    failed=unavailable
    card.refreshPriorities(records)
    show(briefViews.get(d)||'focus')
  }
}

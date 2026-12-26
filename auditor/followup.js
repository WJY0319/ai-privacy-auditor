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
      t('Repeat the same choice and verify the clause and the resulting activity together.','在相同选择下复测，对照条款核实实际行为。')),
    provider:item(t('External service provider','外部服务商'),
      t('For each external address listed in the report, who operates it and which feature needs it?','请逐一说明报告中相关外部地址由谁运营、用于哪项网站功能。'),
      t('A list matching each address to a supplier, feature and business purpose.','外部地址、供应商、网站功能和业务用途的对照表。'),t('Site owner','网站负责人'),
      t('Trace the component that makes the request. Record its owner and remove it only if confirmed unnecessary.','查明哪个组件发起请求，补全负责人信息，确认无用途后再移除。'),
      t('Repeat the visit. Match remaining addresses to the supplier list and verify the feature still works.','再次访问，核对剩余地址与供应商清单，并确认网站功能正常。')),
    cookies:item(t('Cookie choices','Cookie 与用户选择'),
      t('Which cookies are essential, and which are set before a choice, after rejection or after acceptance?','哪些 Cookie 是必需的？选择前、拒绝后和同意后分别会写入哪些 Cookie？'),
      t('A table of names, purposes and lifetimes in all three states. Exclude cookie values.','三种状态下的名称、用途与有效期对照表，请勿提供 Cookie 值。'),web,
      t('If optional cookies start outside the approved conditions, correct their triggers and expiry settings.','如可选 Cookie 在约定条件之外写入，请调整启用条件及有效期。'),
      t('Use a fresh browser session for each choice and compare the names and lifetimes.','分别用全新会话复测三种状态，核对名称和有效期。')),
    tracking:item(t('Analytics and advertising','访问分析与广告'),
      t('Which actions, if any, are recorded for analytics or advertising, and when does recording begin?','哪些操作会被用于访问分析或广告？若有记录，从何时开始？'),
      t('A list of recorded actions and the settings that enable them. Omit visitor identifiers.','记录的操作清单和启用条件设置，请移除访客标识。'),web,
      t('Distinguish loading a tool from sending events. If events start too early, adjust when recording begins.','区分加载工具和发送行为记录。若确认记录过早，请调整启用条件。'),
      t('Repeat the same action before a choice, after rejection and after acceptance. Compare what is sent.','在选择前、拒绝后和同意后重复同一操作，对比发送内容。')),
    retention:item(t('Retention and deletion','保存期限与删除'),
      t('For each data type, when does the retention period start and when are backups deleted?','各类数据的保存期限从何时起算？备份何时删除？'),
      t('The retention schedule and one redacted example of a completed deletion, including backup expiry.','保存期限表和一份已完成删除的脱敏记录，含备份到期情况。'),data,
      t('Resolve gaps between the approved schedule, deletion jobs and backup settings.','核对批准的期限表、删除任务与备份设置，修正已确认的差异。'),
      t('Follow one test record through a full deletion cycle. Browser evidence alone cannot verify this.','跟踪一条测试记录的完整删除周期。仅靠浏览器无法验证。')),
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
      t('What does each listed component provide and what information, if any, does it receive?','相关组件各自提供什么功能？如有接收信息，具体包括哪些内容？'),
      t('A component inventory, its settings and the relevant notice clauses.','组件清单、相关设置及对应政策条款。'),web,
      t('Check the feature and purpose before changing settings. Remove unused components if confirmed.','先核实功能与用途，确认不再使用后再清理组件。'),
      t('Repeat the page visit and compare remaining requests with the inventory.','重新访问页面，对照清单核实剩余请求。'))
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
  launch.onclick=shortcut.onclick=()=>{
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
    function view(inside){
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
      add(content,'p',t('Select what to ask about. Repeated questions share report references. Check which items still apply before sharing.','勾选需要核查的事项。重复问题已合并，编号对应原报告。分享前请确认哪些事项仍需跟进。'))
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
        all.textContent=selected.length===groups.length?t('Clear all','清空选择'):t('Select all','全选')
        copy.disabled=save.disabled=preview.disabled=!selected.length
        text.value=clientRequestText(d,selected)
        status.textContent=t('Local only. No addresses, policy quotes, internal notes or action plans are included.','仅在本机生成。客户版不含网址、政策原文、内部备注和整改建议。')
      }
      groups.forEach(g=>{
        const label=add(list,'label',null,'requestItem')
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
  }
}

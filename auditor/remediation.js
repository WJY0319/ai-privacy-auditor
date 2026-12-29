'use strict'

// The report and the cross-client editor display the same evidence and caveats.
function showRetestEvidence(proof,result,started){
  proof.replaceChildren()
  add(proof,'strong',result.rules_changed?
    t('Rules changed · Repeat both checks with the same version','规则版本变化 · 请用同一版本重新建立基线并复测'):({same:t('Evidence unchanged','证据未变'),changed:t('Evidence changed','证据有变化'),
    absent:t('No matching evidence this time','本次未发现对应证据'),inconclusive:t('Sources differ or coverage is incomplete','来源不同或证据不完整，暂不能判断')})[result.outcome])
  add(proof,'p',t('Verify the scope and changes manually. A missing observation does not prove a fix.','请人工核对适用范围和整改结果。未再观测到不代表修复成功。'))
  for(const [title,rows,time] of [[t('Baseline','基线'),result.before,started],[t('Retest','复测'),result.after,result.started]]){
    add(proof,'strong',title+' · '+new Date(time).toLocaleString())
    if(!rows.length)add(proof,'p',t('No match','未匹配'))
    for(const r of rows){
      if('available' in r)add(proof,'p',[r.available?t('Text available','有正文'):t('Text unavailable','无正文'),r.truncated?t('Truncated','已截断'):'',r.empty.length?t('Empty pages ','空白页 ')+r.empty.join(', '):''].filter(Boolean).join(' · '))
      if(r.status)add(proof,'p',label(r.topic)+' · '+label(r.status))
      if(r.flags?.length)add(proof,'p',r.flags.map(f=>({duration:t('Duration','期限'),recipient:t('Recipient','接收方'),purpose:t('Purpose','目的')})[f]).join(' · '))
      for(const [host,type,n] of r.requests||[])add(proof,'p',host+' · '+type+' × '+n)
      for(const [type,role,count,blocked_by_guard] of r.signals||[])
        add(proof,'p',attemptLabel({type,role,count,blocked_by_guard}))
      for(const [name,domain,secure,http,same] of r.cookies||[])add(proof,'p',name+' @ '+domain+' · Secure='+secure+' · HttpOnly='+http+' · SameSite='+same)
      for(const quote of r.quotes||[r.quote])if(quote)add(proof,'p',quote)
    }
  }
}

function remediationButton(root,client){
  const button=add(root,'button',t('Remediation','整改管理中心'),'remediationOpen')
  button.disabled=batchActive
  button.setAttribute('aria-haspopup','dialog')
  button.onclick=()=>{if(!batchActive&&!projectLoading&&!el('remediationCenter'))openRemediation(client)}
}

function openRemediation(client){
  const dialog=add(document.body,'dialog',null,'transient')
  dialog.id='remediationCenter'
  dialog.setAttribute('aria-labelledby','centerHeading')
  const head=add(dialog,'div',null,'centerHead')
  add(head,'h2',t('Remediation center','整改管理中心')).id='centerHeading'
  const close=add(head,'button',t('Close','关闭'))
  const body=add(dialog,'div',null,'centerBody')
  const states={pending:t('Pending','待处理'),active:t('In progress','处理中'),resolved:t('Resolved','已解决')}
  const filters={client,owner:'',due:'',state:'open',linked:'',from:'',to:''}
  let records=[],today='',dirty=false,working=false,changed=false,limit=12
  function discard(){
    return !working&&(!dirty||confirm(t('Discard unsaved changes?','放弃尚未保存的修改？')))
  }
  close.onclick=()=>{if(discard())dialog.close()}
  dialog.oncancel=e=>{if(!discard())e.preventDefault()}
  dialog.onclose=()=>{
    dialog.remove()
    if(changed){
      if(el('projects').open)projectsAction()
      else refreshWorkspace()
    }
  }
  dialog.showModal()
  const title=x=>x.topic==='coverage'?t('Policy coverage','政策完整性'):
    x.topic==='wording'?t('Policy versions','政策版本'):x.topic?label(x.topic):t('Review task','核查任务')
  const late=x=>x.state!=='resolved'&&x.due&&x.due<today
  function field(root,key,text,options,value){
    const select=add(add(root,'label',text),'select')
    select.id='center-'+key
    for(const [v,name] of options)select.add(new Option(name,v))
    select.value=value
    return select
  }
  async function load(feedback=''){
    dirty=false
    body.replaceChildren()
    const msg=add(body,'p',t('Loading saved tasks…','正在读取已登记任务…'))
    try{
      const data=await projectAPI('/clients/remediation')
      if(!msg.isConnected)return
      today=data.today
      records=data.tasks.sort((a,b)=>Number(a.state==='resolved')-Number(b.state==='resolved')||
        (a.due||'9999-12-31').localeCompare(b.due||'9999-12-31')||a.name.localeCompare(b.name))
      list(feedback)
    }catch{
      msg.textContent=t('Cannot load local tasks. Check local storage and retry.','无法读取整改任务，请检查本机存储后重试。')
      add(body,'button',t('Retry','重试')).onclick=()=>load(feedback)
    }
  }
  function list(feedback=''){
    dirty=false
    body.replaceChildren()
    body.scrollTop=0
    const notice=add(body,'div',feedback,'centerNotice')
    notice.setAttribute('role','status')
    if(!records.length){
      add(body,'p',t('No saved client tasks. Open a client report and save a task under Remediation & retests to track it here.','暂无已登记的客户任务。打开客户的审计报告，在「整改任务与复测」中保存一项任务，就能在这里跟进。'))
      return
    }
    const group=add(body,'div',null,'centerFilters')
    const owners=[...new Set(records.map(x=>x.owner).filter(Boolean))].sort((a,b)=>a.localeCompare(b))
    const clients=new Map((projectData.clients||[]).map(c=>[c.id,c.name]))
    for(const x of records)clients.set(x.client,x.name)
    const controls={}
    function choose(key,text,options){
      const select=field(group,key,text,options,filters[key])
      controls[key]=select
      // Preserve the selected owner even if the last matching task was reassigned.
      if(select.selectedIndex<0){
        if(key==='owner')select.add(new Option(filters.owner.slice(1),filters.owner,false,true))
        else{filters[key]='';select.value=''}
      }
      select.onchange=()=>{filters[key]=select.value;draw()}
    }
    choose('client',t('Client','客户'),[['',t('All clients','全部客户')],...clients])
    choose('owner',t('Owner','负责人'),[['',t('All owners','全部负责人')],['none',t('Unassigned','待分配')],...owners.map(o=>[':'+o,o])])
    choose('due',t('Deadline','截止日期'),[['',t('Any date','全部日期')],['late',t('Overdue','已逾期')],['today',t('Due today','今天到期')],['none',t('No deadline','未设期限')],['range',t('Date range','自选日期范围')]])
    choose('state',t('Status','处理状态'),[['',t('All statuses','全部状态')],['open',t('Open','未完成')],...Object.entries(states)])
    choose('linked',t('Retest','复测情况'),[['',t('All','全部')],['yes',t('Linked','已关联复测')],['no',t('Not linked','未关联复测')]])
    const range=add(body,'div',null,'centerRange')
    for(const key of ['from','to']){
      const date=deskField(range,key==='from'?t('From','起始日期'):t('Through','结束日期'),filters[key],0)
      date.id='center-'+key
      date.required=false
      date.onchange=()=>{filters[key]=date.value;draw()}
      controls[key]=date
    }
    const bar=add(body,'div',null,'centerTools')
    const summary=add(bar,'strong')
    summary.setAttribute('aria-live','polite')
    add(bar,'button',t('Clear filters','清除筛选')).onclick=()=>{
      for(const key in controls)controls[key].value=filters[key]=''
      draw()
    }
    const rows=add(body,'div',null,'centerRows')
    function matches(x){
      const f=filters
      if(f.client&&x.client!==f.client||f.owner&&f.owner!==(x.owner?':'+x.owner:'none'))return false
      if(f.state&&(f.state==='open'?x.state==='resolved':x.state!==f.state))return false
      if(f.linked&&x.linked!==(f.linked==='yes'))return false
      if(f.due==='range')return x.due&&(!f.from||x.due>=f.from)&&(!f.to||x.due<=f.to)
      if(f.due==='late')return late(x)
      if(f.due==='today')return x.due===today&&x.state!=='resolved'
      return f.due!=='none'||!x.due
    }
    function draw(reset=true){
      if(reset)limit=12
      range.hidden=filters.due!=='range'
      rows.replaceChildren()
      if(!range.hidden&&filters.from&&filters.to&&filters.from>filters.to){
        summary.textContent=t('End date must be on or after the start date.','结束日期不能早于起始日期。')
        return
      }
      const shown=records.filter(matches)
      const count=shown.filter(late).length
      summary.textContent=t(shown.length+' tasks · '+count+' overdue',shown.length+' 项整改 · '+count+' 项逾期')
      if(!shown.length)add(rows,'p',t('No matches. Clear filters to see all saved client tasks.','没有符合条件的任务。清除筛选可查看全部客户的已登记任务。'))
      for(const x of shown.slice(0,limit)){
        const row=add(rows,'button',null,'centerTask')
        const main=add(row,'span')
        add(main,'strong',x.name+' · '+title(x))
        add(main,'small',x.site+' · '+new Date(x.started).toLocaleDateString(document.documentElement.lang))
        const meta=add(row,'span')
        add(meta,'span',x.owner||t('Unassigned','待分配'))
        add(meta,'small',(late(x)?t('Overdue · ','逾期 · '):'')+(x.due||t('No deadline','未设期限')),late(x)?'clientLate':'')
        const state=add(row,'span')
        add(state,'span',states[x.state])
        add(state,'small',x.linked?t('Retest linked','已关联复测'):t('No retest linked','未关联复测'))
        add(row,'b',t('Update →','跟进 →'))
        row.onclick=()=>edit(x)
      }
      if(shown.length>limit)add(rows,'button',t('Show more','显示更多')).onclick=()=>{
        const i=limit;limit+=12;draw(false);rows.children[i].focus()
      }
    }
    draw(false)
    if(feedback){notice.tabIndex=-1;notice.focus()}
    else controls.client.focus()
  }
  async function edit(x){
    body.replaceChildren()
    body.scrollTop=0
    dirty=false
    const path='/'+x.id+'/tasks'
    const back=add(body,'button',t('← Back to tasks','← 返回任务列表'),'centerBack')
    back.onclick=()=>{if(discard())load()}
    const heading=add(body,'h3',x.name+' · '+title(x))
    add(body,'small',x.site+' · '+new Date(x.started).toLocaleString(document.documentElement.lang))
    const message=add(body,'p',t('Loading task…','正在读取任务…'))
    message.setAttribute('role','status')
    const taskPath=path+'?only='+encodeURIComponent(x.task)
    let data
    try{data=await (await archiveRequest(taskPath)).json()}catch{}
    if(!message.isConnected)return
    const saved=data?.records[x.task]
    if(!saved){
      message.textContent=t('Task unavailable. Refresh the list.','暂时无法读取这项任务，请刷新列表。')
      add(body,'button',t('Refresh','刷新')).onclick=()=>load()
      return
    }
    message.className='centerContext'
    // Reuse the report's own plan so the wording and page references stay in sync.
    try{
      const baseline=await (await archiveRequest('/'+x.id)).json()
      if(!message.isConnected)return
      const line=n=>t('Line '+n,'第 '+n+' 行')
      const plan=baseline.pages?sitePlan(baseline,line).tasks:reportPlan({...baseline,comparison:baseline.comparison||{rows:[]}},line)
      const item=plan.find(entry=>entry.key===x.task)
      if(!item)throw Error()
      if(baseline.pages)heading.textContent=x.name+' · '+item.title
      message.textContent=[item.reason,item.action].filter(Boolean).join(' · ')
      if(item.ref||item.quotes?.length){
        const evidence=add(body,'details',null,'centerEvidence')
        add(evidence,'summary',t('Original evidence','查看原始证据'))
        if(item.ref)add(evidence,'p',item.ref)
        for(const quote of item.quotes||[])add(evidence,'p',quote)
      }
    }catch{
      message.textContent=t('Evidence preview unavailable. Check the original report before closing.','暂时无法预览证据，结案前请核对原始报告。')
    }
    if(!message.isConnected)return
    const fields=add(body,'div',null,'taskControls')
    const state=field(fields,'status',t('Status','处理状态'),Object.entries(states),saved.state)
    const owner=deskField(fields,t('Owner','负责人'),saved.owner,100)
    const due=deskField(fields,t('Deadline','截止日期'),saved.due_date,0)
    owner.required=due.required=false
    const note=add(add(fields,'label',t('Internal notes','内部整改备注'),'taskNote'),'textarea')
    note.maxLength=1000
    note.rows=3
    note.placeholder=t('Record next steps without sensitive details.','记录处理进展和下一步，请勿填写敏感信息。')
    note.value=saved.note
    const option=c=>[c.id,new Date(c.started).toLocaleString(document.documentElement.lang)+' · #'+c.id.slice(0,7)]
    const later=field(fields,'retest',t('Retest report','复测报告'),[['',t('No linked retest','未关联复测')],...data.candidates.map(option)],saved.retest||'')
    later.parentElement.className='retestChoice'
    add(fields,'small',t('Linking a retest never closes a task. Verify the result before marking it resolved.','关联复测不会自动结案。请核实结果后再标记为已解决。'))
    const save=add(fields,'button',t('Save task','保存整改'),'centerSave')
    const compare=add(fields,'button',t('Compare evidence','比对证据'))
    const site=projectData.sites.find(s=>s.id===x.project&&s.grant?.client===x.client)
    const status=add(body,'div',null,'centerNotice')
    status.setAttribute('role','status')
    const proof=add(body,'div',null,'retestProof')
    function lock(value){
      working=value
      fields.inert=value
      close.disabled=back.disabled=value
    }
    fields.oninput=()=>{dirty=true;if(!save.disabled)status.textContent=t('Unsaved changes','尚未保存')}
    let serial=0
    async function verify(){
      const id=++serial
      proof.replaceChildren()
      compare.disabled=!later.value
      if(!later.value)return
      proof.textContent=t('Comparing…','正在比对…')
      try{
        const result=await (await archiveRequest(path+'/'+x.task+'/compare/'+later.value)).json()
        if(serial===id)showRetestEvidence(proof,result,x.started)
      }catch{if(id===serial)proof.textContent=t('Cannot compare these records. Check the page and scope.','无法比对这两份记录，请核实页面和范围。')}
    }
    compare.disabled=!later.value
    compare.onclick=verify
    later.onchange=verify
    if(x.task.startsWith('page:')){
      add(fields,'small',t('Repeat the same page set and select its saved report above.','请按原来的页面范围复测，再在上方选择已保存的报告。'))
    }else if(site&&allowed(site)){
      const run=add(fields,'button',t('Run retest','开始复测'),'centerRun')
      run.onclick=async()=>{
        if(!confirm(t('Visit this authorized address and save a new report? ','访问此授权网址并保存新的复测报告？ ')+site.url))return
        lock(true)
        ++serial
        proof.replaceChildren()
        status.textContent=t('Checking authorization and revisiting…','正在检查授权并复测…')
        let created=false
        try{
          changed=true
          const {id}=await projectAPI('/'+site.id+'/run','POST',{client:x.client,jurisdictions:['AU','EU','CN']})
          created=true
          const next=await (await archiveRequest(taskPath)).json()
          const candidate=next.candidates.find(c=>c.id===id)
          if(!candidate)throw Error()
          const [value,name]=option(candidate)
          later.add(new Option(name,value,false,true),1)
          later.value=value
          dirty=true
          status.textContent=t('Retest saved. Review the evidence, then save the task to link it.','复测报告已保存。核对证据后，点击「保存整改」关联报告。')
          await verify()
        }catch(e){
          status.textContent=created?t('Report saved but not linked. Check the host and review date.','报告已保存但未关联，请核对网站和审计时间。'):projectError(e)
        }finally{lock(false)}
      }
    }else add(fields,'small',t('A new visit requires a current site with active authorization.','重新访问需要在管网站和有效授权。'))
    save.onclick=async()=>{
      if(working||!due.reportValidity())return
      lock(true)
      status.textContent=t('Saving…','正在保存…')
      const change={state:state.value,owner:owner.value,due_date:due.value||null,note:note.value,revision:saved.revision,retest:later.value||null}
      try{
        await archiveRequest(path+'/'+x.task,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(change)})
        changed=true
        lock(false)
        await load(t('Saved · ','已保存 · ')+x.name+' · '+states[change.state])
      }catch(e){
        lock(false)
        status.textContent=e.message==='409'?t('Another tab updated this task. Copy your notes before reloading.','其他页面已修改此任务，请复制备注后重新读取。'):
          t('Not saved. Check the selected report and retry.','未保存，请核对所选复测报告后重试。')
        if(e.message==='409'){
          save.disabled=true
          add(fields,'button',t('Reload task','重新读取任务')).onclick=()=>{if(discard())edit(x)}
        }
      }
    }
    state.focus()
  }
  load()
}

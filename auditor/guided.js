// Only the final action may start an audit. Domain hints are computed offline.
function checklistHint(host){
  const suffix=host.toLowerCase().replace(/\.$/,'').split('.').at(-1)
  if(suffix==='au')return 'AU'
  if(suffix==='cn'||suffix==='xn--fiqs8s'||suffix==='xn--fiqz9s')return 'CN'
  if('eu at be bg hr cy cz dk ee fi fr de gr hu ie it lv lt lu mt nl pl pt ro sk si es se'.split(' ').includes(suffix))return 'EU'
  return ''
}

function mountGuidedReview(){
  const dialog=el('welcome'),body=el('walkBody'),actions=el('walkActions')
  const title=el('welcomeTitle'),message=el('walkError')
  let mode,source,site,clientName,workspaceTarget,draft,firstDraft,waiting=false
  const button=(parent,id,text,onclick)=>{
    const b=add(parent,'button',text)
    b.id=id
    b.type='button'
    b.onclick=onclick
    return b
  }
  function step(n,text){
    el('walkStep').textContent=t('Setup '+n+' of 3 · ','准备 '+n+' / 3 · ')+[null,t('Choose a review','选择检查方式'),t('Choose a source','选择来源'),t('Check scope','核对范围')][n]
    dialog.style.setProperty('--setup-progress',n/3*100+'%')
    title.textContent=text
    actions.replaceChildren()
    body.replaceChildren()
    message.textContent=''
    if(actions.classList.contains('walkRecovery')){
      body.after(message,actions)
      actions.classList.remove('walkRecovery')
    }
    el('dismiss').setAttribute('aria-label',t('Close','关闭'))
    if(!dialog.open)dialog.showModal()
    title.focus()
    dialog.scrollTop=0
  }
  const close=()=>{if(!waiting)dialog.close()}
  el('dismiss').onclick=close
  dialog.oncancel=e=>{if(waiting)e.preventDefault()}
  dialog.onclose=()=>{
    if(dialog.open)return
    body.replaceChildren()
    actions.replaceChildren()
    site=source=draft=firstDraft=null
  }
  function start(){
    if(busy||choiceToken||batchActive)return
    site=source=draft=null
    step(1,t('What would you like to check?','这次想检查什么？'))
    const intro=add(body,'p',t('No account or AI setup needed. Confirm the scope before we start.','无需注册或配置 AI。确认范围后才开始检查。'))
    intro.id='welcomeText'
    const path=(id,name,hint,go)=>{
      const b=button(body,id,null,go)
      b.className='walkPath'
      add(b,'strong',name)
      add(b,'small',hint)
    }
    const reuse=!pdfMode&&!error&&el('url').value.trim()&&!el('multi').checked&&!el('capture').checked&&
      !el('assisted').checked&&!el('policyUrl').value.trim()&&
      !Array.from(el('form').querySelectorAll('fieldset input')).some(box=>box.checked!==box.defaultChecked)
    path('tryWeb',t('Check one website','检查一个网站'),reuse?
      t('Review the address you entered and confirm the scope.','核对已填写的网址和检查范围。'):
      t('Start here for a first review. All you need is an authorized address.','首次体验选这里。只需一个获授权的网址。'),()=>{
        input('web')
        // Reuse the same local validation. Only walkRun may visit the site.
        if(reuse)el('walkNext').click()
      })
    path('tryClient',t('Client audit','客户审计'),t('Add a client or use a saved permission record.','登记新客户，或使用已有授权。'),clients)
    path('tryPdf',t('Policy review','政策复核'),t('Read a policy URL or a local PDF.','只读政策网页或本地 PDF。'),()=>input('notice'))
    const tour=add(actions,'a',t('Take a tour ↗','查看演示 ↗'))
    tour.id='tryTour'
    tour.href='/demo'
    tour.target='_blank'
    tour.rel='noopener noreferrer'
    button(actions,'tryDemo',t('Offline example','离线示例'),()=>{close();el('demo').click()}).disabled=browserReady===false
    button(actions,'tryAi',t('Local AI settings','本机 AI 设置'),()=>{close();openAISettings()})
  }
  function input(kind){
    mode=kind
    const web=kind==='web',pdf=kind==='pdf'
    step(2,web?t('Enter the authorized page','填写获授权的页面'):t('Choose a policy source','选择政策来源'))
    if(!web){
      const tabs=add(body,'div',null,'walkTabs')
      for(const [key,name] of [['notice',t('Policy URL','政策网址')],['pdf',t('Local PDF','本地 PDF')]]){
        const tab=button(tabs,'source-'+key,name,()=>{if(key!==kind){source=null;input(key)}})
        tab.setAttribute('aria-pressed',String(kind===key))
      }
    }
    const label=add(body,'label',web?t('Public website address','公开网站地址'):pdf?t('Choose a text PDF','选择文字型 PDF'):t('Official privacy notice URL','官方隐私政策网址'))
    if(!source){
      source=document.createElement('input')
      source.id='walkInput'
      source.required=true
      if(pdf){source.type='file';source.accept='.pdf,application/pdf'}
      else{
        source.type='text'
        source.inputMode='url'
        source.maxLength=2048
        source.autocomplete='off'
        source.placeholder=web?'example.com.au':'example.com/privacy'
        source.value=el(web?'url':'noticeUrl').value
        source.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();el('walkNext').click()}}
      }
    }
    label.append(source)
    add(body,'p',pdf?t('Up to 10 MiB and 100 pages. Scans and password-protected files are unsupported.','最多 10 MiB、100 页。暂不支持扫描件和加密 PDF。'):
      t('Use a public page you may review. Remove any sign-in details and everything from ? or # onward.','请填写获授权的公开网址，去掉登录信息以及问号或 # 开始的内容。'))
    if(!pdf){
      const clean=button(body,'cleanAddress',t('Remove everything from ? or #','去掉问号或 # 及后面的内容'),()=>{
        source.value=source.value.split(/[?#]/,1)[0]
        clean.hidden=true
        message.textContent=''
        source.focus()
      })
      source.oninput=()=>{clean.hidden=!/[?#]/.test(source.value);message.textContent=''}
      source.oninput()
    }
    button(actions,'walkBack',t('Back','上一步'),start)
    button(actions,'walkNext',t('Review scope','核对检查范围'),()=>{
      if(!source.reportValidity())return
      if(pdf){
        const file=source.files[0]
        if(!file.size||file.size>10485760){message.textContent=t('Choose a non-empty PDF up to 10 MiB.','请选择不超过 10 MiB 的非空 PDF。');return}
        return scope('',file)
      }
      const value=source.value.trim()
      try{
        const url=new URL(value.includes('://')?value:'https://'+value)
        if(!/^https?:$/.test(url.protocol)||!url.hostname.includes('.')||/[\\\s?#@]/.test(value)||
           url.username||url.password||url.href.length>2048||!['','80','443'].includes(url.port))throw Error()
        scope(url.href)
      }catch{
        message.textContent=t('Enter a public address such as example.com/privacy without sign-in details, ? or #.','请填写公开网址，例如 example.com/privacy，去掉登录信息、问号和井号。')
        source.focus()
      }
    })
    source.focus()
  }
  function workspace(client='',project=''){
    workspaceTarget={client,project}
    close()
    selectClient(client)
    openProjects()
  }
  function focusClient(){
    if(!workspaceTarget)return
    const {client,project}=workspaceTarget
    if(project)return focusProject(project,'grant')
    if(client)return el('projectUrl').focus()
    const form=el('clientDesk').querySelector('details')
    if(form){form.open=true;form.querySelector('input').focus()}
  }
  function linkedClient(id){
    if(workspaceTarget&&!workspaceTarget.client)workspaceTarget.client=id
  }
  function linkedSite(client,id){
    if(workspaceTarget?.client===client&&!workspaceTarget.project)workspaceTarget.project=id
  }
  function authorized(id){
    if(workspaceTarget?.project!==id)return false
    const active=projectData.sites.find(s=>s.id===id&&s.grant?.client===workspaceTarget.client&&allowed(s))
    if(!active)return false
    workspaceTarget=null
    forSite(active)
    return true
  }
  function firstClient(area){
    title.textContent=t('Set up your first client','登记首位客户')
    el('walkStep').textContent=t('Step 1 of 4 · Client and permission','第 1 步，共 4 步 · 客户与授权')
    add(area,'p',t('Have the client’s permission record ready. Saving checks the address and opens a preview of the scope. No page is visited yet.','请准备好客户授权记录。保存时会检查域名并显示检查范围，确认开始后才访问网页。'))
    const form=add(area,'form')
    form.id='firstClient'
    form.autocomplete='off'
    function field(id,name,limit,placeholder='',type='text'){
      const box=add(form,'label',name)
      const input=add(box,'input')
      input.id='first'+id
      input.type=type
      if(limit)input.maxLength=limit
      input.required=true
      input.placeholder=placeholder
      return input
    }
    const name=field('Name',t('Client name','客户名称'),100,t('Company or organization','公司或机构名称'))
    const url=field('Url',t('Authorized page','获授权的页面'),2048,'example.org/privacy')
    url.inputMode='url'
    url.value=el('url').value.trim()
    const reference=field('Ref',t('Permission reference','授权记录编号或简短说明'),120,t('e.g. Approval email, 12 May','例如 5 月 12 日授权邮件'))
    add(form,'small',t('Use a reference you can look up. Do not paste the email or personal details.','填写方便查找的编号或说明即可，无需粘贴邮件原文或个人信息。'))
    const start=field('Start',t('Valid from','生效日期'),0,'','date')
    const end=field('End',t('Through (inclusive)','截止日期（含当日）'),0,'','date')
    const consent=add(form,'label')
    const check=add(consent,'input')
    check.type='checkbox'
    check.id='firstAllowed'
    check.required=true
    const fields=[name,url,reference,start,end]
    for(const input of fields){
      if(firstDraft)input.value=firstDraft[input.id]
      input.oninput=()=>{
        check.checked=false
        message.textContent=''
        firstDraft=Object.fromEntries(fields.map(field=>[field.id,field.value]))
      }
    }
    consent.append(t('I have permission to check this page during these dates.','我已获得在上述日期范围内检查该页面的授权。'))
    const save=button(actions,'firstSave',t('Save and review scope','保存并核对范围'),null)
    save.type='submit'
    save.setAttribute('form',form.id)
    form.onsubmit=async event=>{
      event.preventDefault()
      if(waiting||busy||batchActive||choiceToken)return
      function error(field,text){
        message.textContent=text
        field.focus()
        message.scrollIntoView({block:'nearest'})
      }
      if(!name.value.trim())return error(name,t('Enter a client name.','请填写客户名称。'))
      const value=url.value.trim()
      let address
      try{
        address=new URL(value.includes('://')?value:'https://'+value)
        if(!/^https?:$/.test(address.protocol)||!address.hostname.includes('.')||/[\\\s?#@]/.test(value)||
           address.username||address.password||!['','80','443'].includes(address.port)||address.href.length>2048)throw Error()
      }catch{return error(url,t('Use a public address without login details, ? or #.','请用公开网址，去掉登录信息、问号和井号。'))}
      if(!reference.value.trim())return error(reference,t('Enter a reference for the approval.','请填写授权记录编号或简短说明。'))
      if(start.value>end.value)return error(end,t('The end date cannot precede the start date.','截止日期不能早于生效日期。'))
      waiting=body.inert=actions.inert=el('dismiss').disabled=true
      message.textContent=t('Checking the address and saving locally…','正在检查网址并保存到本机…')
      let created
      try{
        created=await projectAPI('/first-review','POST',{name:name.value.trim(),url:address.href,reference:reference.value.trim(),
          start:start.value,end:end.value,confirmed:check.checked})
        firstDraft=null
        projectData=await projectAPI()
        const entry=projectData.sites.find(x=>x.id===created.id)
        if(!entry||!allowed(entry))throw Error('grant_inactive')
        selectClient(entry.grant.client)
        forSite(entry)
      }catch(e){
        if(created){
          save.disabled=true
          message.textContent=t('Saved locally. Reopen Manage clients to continue.','已保存到本机，请从「管理客户」继续。')
        }else if(e.message==='grant_inactive'){
          message.textContent=t('Permission must cover today. Check the dates against the approval, or use Full setup to record future permission.','授权期限需涵盖今天。请对照凭据核实日期，未来生效的授权可选「分开登记」。')
        }else message.textContent=e.message==='409'?t('This page is already registered. Check Manage clients.','此页面已登记，请在「管理客户」中核对。'):projectError(e)
      }finally{
        waiting=body.inert=actions.inert=el('dismiss').disabled=false
        if(message.textContent)message.scrollIntoView({block:'nearest'})
      }
    }
  }
  function clients(){
    mode='client'
    step(2,t('Choose an authorized website','选择客户与获授权网站'))
    const people=projectData.clients||[]
    const select=add(add(body,'label',t('Client','客户')),'select')
    select.id='walkClient'
    people.forEach(c=>select.add(new Option(c.name,c.id,false,c.id===(site?.grant.client||activeClient))))
    select.parentElement.hidden=!people.length
    const area=add(body,'div')
    function websites(){
      area.replaceChildren()
      actions.replaceChildren()
      button(actions,'walkBack',t('Back','上一步'),start)
      button(actions,'walkCreate',people.length?t('New client','新建客户'):t('Full setup','分开登记'),()=>workspace())
      const sites=projectData.sites.filter(s=>s.grant?.client===select.value)
      if(!people.length){
        firstClient(area)
        return
      }
      button(actions,'walkAddSite',t('Add website','添加网站'),()=>workspace(select.value))
      if(!sites.length){add(area,'p',t('Add the approved URL and record the authorization dates.','请先添加获授权网址并登记有效期。'));return}
      const list=add(add(area,'label',t('Website','网站')),'select')
      list.id='walkSite'
      sites.forEach(s=>list.add(new Option(s.name,s.id,false,s.id===site?.id)))
      const hint=add(area,'p')
      const next=button(actions,'walkNext','',()=>{})
      list.onchange=()=>{
        const selected=sites[list.selectedIndex]
        hint.textContent=selected.url+' · '+(allowed(selected)?t('Authorized through ','授权截至 ')+selected.grant.end:t('Authorization is not active.','授权尚未生效或已失效。'))
        next.textContent=allowed(selected)?t('Review scope','核对检查范围'):t('Review authorization','核对授权')
        next.onclick=()=>allowed(selected)?forSite(selected):workspace(select.value,selected.id)
      }
      list.onchange()
    }
    select.onchange=websites
    websites()
  }
  function forSite(selected){
    if(!selected.grant||!allowed(selected)||batchActive||busy||choiceToken)return
    site=selected
    clientName=projectData.clients.find(c=>c.id===site.grant.client)?.name
    mode='client'
    scope(site.url)
  }
  function scope(url,file,selected){
    step(3,t('Confirm this review','确认本次检查'))
    const client=mode==='client',web=client||mode==='web'
    const host=url?new URL(url).hostname.replace(/\.$/,''):''
    const hint=checklistHint(host)
    const key=file||site?.id||url
    if(!selected&&draft?.key===key)selected=draft.regions
    const summary=add(body,'div',null,'walkSummary')
    if(client)add(summary,'small',clientName+' · '+t('Authorized through ','授权截至 ')+site.grant.end)
    add(summary,'strong',file?file.name:url)
    add(summary,'small',client?t('Saved to the client project on this device','自动归档到本机客户项目'):t('Save locally after review if you want to return later','若要稍后继续，请在检查后保存到本机'))
    add(summary,'p',web?t('We compare what this page stores in the browser and which sites it contacts with the privacy policy. We do not click consent buttons or take screenshots.','对照隐私政策，查看这个页面在浏览器中留下了哪些 Cookie、尝试连接哪些网站。不会点击同意按钮或截图。'):
      file?t('Read text on this device. No website visit.','在本机读取文字，不访问网站。'):t('Load the policy page only. No comparison of site behavior.','只读取政策页面，不对照网站行为。'))
    const group=add(body,'fieldset')
    add(group,'legend',t('Which regions should we check? (optional)','需要核对哪些地区的要求？（选填）'))
    const options=[['AU',t('Australia','澳大利亚'),'APPs'],['EU',t('EU','欧盟'),'GDPR'],['CN',t('China','中国'),'PIPL']]
    const market=options.find(x=>x[0]===hint)?.[1]
    for(const [code,name,rule] of options){
      const label=add(group,'label')
      const box=add(label,'input')
      box.type='checkbox'
      box.value=code
      box.checked=selected?selected.includes(code):code===hint
      label.append(name+' · '+rule)
    }
    add(body,'p',hint?t(`The .${host.split('.').at(-1)} ending suggests ${market}. Check the markets served. A domain cannot determine which law applies.`,`根据 .${host.split('.').at(-1)} 后缀建议核对${market}清单。请按服务地区选择，域名不能决定适用法律。`):
      t('Choose the markets served. Leave all unchecked for a basic review without regional checklists.','请按实际服务地区选择。不确定时可全部留空，只做基础检查。'),'walkReason')
    const selection=add(body,'small')
    const regions=()=>Array.from(group.querySelectorAll(':checked'),x=>x.value)
    group.onchange=()=>{
      const codes=regions()
      draft={key,regions:codes}
      selection.textContent=codes.length?t('Included this time · ','本次包含 · ')+
        options.filter(x=>codes.includes(x[0])).map(x=>x[1]).join(' / '):t('Basic review only','仅做基础检查')
    }
    group.onchange()
    add(body,'p',file?t('Only share the report after checking its contents.','分享前请检查报告内容。'):
      t('The site and its providers can see your network address.','网站和资源提供方可见你的网络地址。')+(client?t(' The report is saved locally.','报告会自动保存在本机。'):''),'walkPrivacy')
    button(actions,'walkBack',mode==='web'?t('Edit address','修改网址'):t('Back','上一步'),client?clients:()=>input(mode))
    const go=button(actions,'walkRun',client?t('Check and save','检查并归档'):web?t('Start review','确认并开始审计'):t('Review policy','确认并复核政策'),async()=>{
      if(waiting||busy||choiceToken||batchActive)return
      const plan={url,file,source,regions:regions()}
      if(client){
        waiting=true
        body.inert=actions.inert=el('dismiss').disabled=true
        el('walkStep').textContent=t('Step 2 of 4 · Check site','第 2 步，共 4 步 · 自动检查')
        message.textContent=t('Checking permission and reviewing the page…','正在核对授权并检查页面…')
        let saved
        try{
          saved=await projectAPI('/'+site.id+'/run','POST',{client:site.grant.client,jurisdictions:plan.regions})
          projectData=await projectAPI()
        }catch(e){
          el('walkStep').textContent=t('Setup 3 of 3 · Check scope','准备 3 / 3 · 核对范围')
          message.textContent=saved?t('Report saved. Open Saved reports to view it.','报告已归档，请从历史报告查看。'):projectError(e)
          if(saved||e.message==="http_429")go.disabled=true
          return
        }finally{
          waiting=false
          body.inert=actions.inert=el('dismiss').disabled=false
        }
        close()
        await openVisit(saved)
      }else{
        close()
        switchMode(!!file)
        await run(false,false,mode==='notice',plan)
        if(error){
          source=plan.source
          scope(url,file,plan.regions)
          // Keep the reason and next action together, ahead of the saved scope.
          el('walkStep').textContent=t('Choose how to continue','选择如何继续')
          title.textContent=file?t('Choose a readable PDF','请更换可读取的 PDF'):
            web?t('Website check incomplete','网站检查未完成'):t('Policy review incomplete','政策复核未完成')
          const status=el('status')
          message.textContent=(status.querySelector('.failureReason')||status).textContent
          body.before(message,actions)
          const back=el('walkBack')
          back.textContent=file?t('Choose another PDF','更换 PDF'):t('Edit address','修改网址')
          const retry=el('walkRun')
          retry.textContent=t('Try again','重新尝试')
          if(error==='http_429'||error==='challenge')retry.disabled=true
          actions.classList.add('walkRecovery')
          let recommended=back
          if(!file){
            add(message,'small',policyOnlyHint())
            if(web&&error!=='http_429')button(actions,'walkNotice',t('Use a policy URL','改用政策网址'),()=>alternative('notice'))
            const pdf=button(actions,'walkPdf',t('Use a local PDF','改用本地 PDF'),()=>alternative('pdf'))
            if(preferLocalPolicy(error)||error==='challenge')recommended=pdf
          }
          recommended.classList.add('recoveryPrimary')
          actions.prepend(recommended)
          message.tabIndex=-1
          message.focus({preventScroll:true})
          dialog.scrollTop=0
        }
      }
    })
  }
  function alternative(kind){
    if(waiting||busy)return
    site=source=draft=null
    input(kind)
  }
  return {start,alternative,forSite,focusClient,linkedClient,linkedSite,authorized,leave:()=>{workspaceTarget=null}}
}

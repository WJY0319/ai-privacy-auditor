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
  let mode,source,site,clientName,workspaceTarget,draft,waiting=false
  const button=(parent,id,text,onclick)=>{
    const b=add(parent,'button',text)
    b.id=id
    b.type='button'
    b.onclick=onclick
    return b
  }
  function step(n,text){
    el('walkStep').textContent=t('Step 1 of 4 · ','第 1 步，共 4 步 · ')+[null,t('Choose a review','选择检查方式'),t('Choose a source','选择来源'),t('Check scope','核对范围')][n]
    title.textContent=text
    actions.replaceChildren()
    body.replaceChildren()
    message.textContent=''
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
    site=source=draft=null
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
    path('tryWeb',t('Quick website check','快速检查网站'),t('Compare one page with its privacy notice.','对照网页实际行为和隐私政策。'),()=>input('web'))
    path('tryClient',t('Client audit','客户审计'),t('Use a recorded authorization and save the report.','核对客户授权，自动归档报告。'),clients)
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
      t('Use an authorized public page. Leave out passwords, query parameters and fragments.','请使用获授权的公开页面，不要包含密码、查询参数或网页锚点。'))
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
      button(actions,'walkCreate',t('New client','新建客户'),()=>workspace())
      const sites=projectData.sites.filter(s=>s.grant?.client===select.value)
      if(!people.length){
        add(area,'p',t('Create a client, add a website and record permission. Adding a site does not start a visit.','请先新建客户、添加网站并登记授权。添加后不会自动访问。'))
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
    add(summary,'p',web?t('Check one page, its cookies and external requests against the policy. No consent buttons or screenshots.','检查一个页面的 Cookie 和外部请求，并与隐私政策对照。不点击同意按钮，不截图。'):
      file?t('Read text on this device. No website visit.','在本机读取文字，不访问网站。'):t('Load the policy page only. No comparison of site behavior.','只读取政策页面，不对照网站行为。'))
    const group=add(body,'fieldset')
    add(group,'legend',t('Optional review checklists','复核清单（可多选）'))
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
        options.filter(x=>codes.includes(x[0])).map(x=>x[2]).join(' / '):t('Basic review only','仅基础检查，不附法域清单')
    }
    group.onchange()
    add(body,'p',file?t('Only share the report after checking its contents.','分享前请检查报告内容。'):
      t('The site and its providers can see your network address.','网站和资源提供方可见你的网络地址。')+(client?t(' The report is saved locally.','报告会自动保存在本机。'):''),'walkPrivacy')
    button(actions,'walkBack',t('Back','上一步'),client?clients:()=>input(mode))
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
          message.textContent=el('status').textContent
          if(error==='http_429')el('walkRun').disabled=true
          if(!file){
            const options=add(body,'div',null,'walkTabs')
            button(options,'walkNotice',t('Use a policy URL','改用政策网址'),()=>alternative('notice'))
            button(options,'walkPdf',t('Use a local PDF','改用本地 PDF'),()=>alternative('pdf'))
          }
          message.tabIndex=-1
          message.focus()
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

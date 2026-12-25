'use strict'

// Called once from ui.js. A report redraw or language switch must not restart
// a download, select a model or run inference.
function mountAISetup(){
  const catalogue = [
    {name:'qwen3:4b', title:'Qwen3 4B', estimate:'2.5 GB'},
    {name:'qwen2.5:1.5b', title:'Qwen2.5 1.5B', estimate:'986 MB'}
  ]
  const headers = {'X-Auditor-Setup':'1'}
  const post = (path, data, signal) => fetch('/ai/'+path, {
    method:'POST', headers:{...headers,'Content-Type':'application/json'},
    body:JSON.stringify(data), signal
  })
  const choice = el('modelChoice')
  const remember=el('rememberModel')
  const preference='auditorPreferredModel'
  remember.checked=!!localStorage.getItem(preference)
  function savePreference(){
    if(remember.checked&&selected)localStorage.setItem(preference,selected)
    else localStorage.removeItem(preference)
  }
  remember.onchange=savePreference
  let models=[], sizes={}, connection='checking', device=null, deviceRequest=0
  let test=null, testing=null, transfer=null, pulling=null

  function bytes(n){
    if(n>=1e9)return (n/1e9).toFixed(2)+' GB'
    if(n>=1e6)return Math.round(n/1e6)+' MB'
    if(n>=1000)return Math.round(n/1000)+' kB'
    return n+' B'
  }
  function capacity(){
    const gib=n=>n==null?'—':Number((n/1024**3).toFixed(1))+' GiB'
    const info=el('deviceInfo')
    el('capacityTitle').textContent=t('2 · Choose a model','2 · 选择模型')
    if(!device)info.textContent=t('Checking this device…','正在读取本机配置…')
    else if(device.container)info.textContent=t('Docker · Host capacity unknown','Docker · 无法读取宿主机容量')
    else if(device.system){
      const disk=device.storage_scope==='home'?t('free on home drive','主目录磁盘可用'):t('free (estimate)','可用空间估算')
      info.textContent=[device.system==='Darwin'?'macOS':device.system,device.arch,
        t('RAM ','内存 ')+gib(device.ram_bytes),disk+' '+gib(device.free_bytes)].join(' · ')
    }else info.textContent=t('Device details unavailable','无法读取设备信息')
    el('deviceAdvice').textContent=({
      recommended:t('Try 4B for review or 1.5B to use less memory. Check the actual Ollama disk before downloading.','建议用 4B 复核，想节省内存可选 1.5B。下载前请核对 Ollama 所在磁盘的可用空间。'),
      lighter:t('Try 1.5B to conserve memory and disk space. Check the Ollama drive first.','建议用 1.5B 节省内存和磁盘空间。请先核对 Ollama 所在磁盘。'),
      low_memory:t('Less than 8 GiB of RAM. We recommend staying in rules-only mode.','内存不足 8 GiB，建议继续使用免费规则。'),
      low_storage:t('Less than 2 GiB free on the detected drive. Check the Ollama drive before installing.','检测到磁盘可用空间不足 2 GiB。安装前请检查模型目录所在磁盘。'),
      container:t('Check memory and disk space on the host. Keep Ollama private.','请在宿主机检查内存和磁盘容量，勿向公网开放 Ollama。'),
      unknown:t('Check available RAM and disk space before downloading. You can keep using rules for free.','下载前请手动检查内存和磁盘空间，也可继续使用免费规则。')
    })[device?.reason]||''
  }
  async function readDevice(){
    const id=++deviceRequest
    let data
    try{
      const r=await fetch('/ai/device',{headers,cache:'no-store'})
      if(!r.ok)throw Error()
      data=await r.json()
    }catch{data={reason:'unknown'}}
    if(id===deviceRequest){device=data; settings()}
  }

  function cards(){
    const parent=el('modelCards')
    parent.replaceChildren()
    for(const item of catalogue){
      const {name,title,estimate}=item
      const installed=models.includes(name)
      const picked=selected===name
      const recommended=device?.recommendation===name
      const row=add(parent,'div',null,'modelCard'+(recommended?' recommended':''))
      const desc=add(row,'div')
      add(desc,'strong',title)
      if(recommended)add(desc,'span',t('Suggested','推荐'),'badge')
      add(desc,'small',installed ? t('Installed','已安装')+(sizes[name]?' · '+bytes(sizes[name]):'')
        : t('Approx. ','预计 ')+estimate)
      const action=add(row,'button',picked?t('Selected','已选中'):installed?t('Use','选用'):t('Download','下载'))
      action.type='button'
      action.dataset.model=name
      action.setAttribute('aria-label',action.textContent+' '+title)
      action.disabled=picked||connection==='checking'||connection==='offline'||(!installed&&!!pulling)
      action.onclick=()=>installed?select(name,true):downloadModel(item)
    }
  }
  function settings(){
    el('aiTitle').textContent=t('Local AI','本机 AI')+' · '+(selected?
      selected+t(' · On request',' · 按需使用'):t('Free · Rules only','免费 · 仅规则'))
    el('runtimeTitle').textContent=t('1 · Connect Ollama','1 · 连接 Ollama')
    el('detect').textContent=t('Check connection','检测连接')
    el('detect').disabled=connection==='checking'||!!pulling
    el('connection').textContent={
      checking:t('Checking…','检测中…'),offline:t('Start Ollama and retry.','请启动 Ollama 后重试。'),
      empty:t('Connected · No local models found','已连接 · 未发现本地模型'),
      ok:t('Connected · '+models.length+' local models','已连接 · '+models.length+' 个本机模型')
    }[connection]
    el('installGuide').hidden=connection!=='offline'
    el('ollamaDownload').textContent=t('Get Ollama ↗','下载 Ollama ↗')
    el('installText').textContent=device?.container?
      t('Install and start Ollama on the host. Check the Docker connection, then retry.','在宿主机安装并启动 Ollama，检查 Docker 连接后重试。'):
      t('Install and open Ollama, then check the connection again. Rules work without it.','按官网说明安装并启动 Ollama，再点「检测连接」。仅使用规则可跳过安装。')
    el('rememberLabel').textContent=t('Remember this model on this browser','在此浏览器记住所选模型')
    remember.disabled=!selected&&!remember.checked
    el('setupNext').textContent=selected?
      t('Ready · Run the sample check below, then review excerpts from a report.','已就绪 · 可先运行下方自检，再从报告中复核摘录。'):
      connection==='ok'?t('Choose an installed model below. No further download is needed.','选择下方已安装的模型，无需重复下载。'):
      connection==='empty'?t('Choose a model that fits this device. Downloads start only after confirmation.','选择适合此设备的模型，确认后才开始下载。'):
      t('Website checks work without AI. Connect Ollama only for optional text review.','网站审计无需 AI。需要复核政策文字时再连接 Ollama。')
    capacity()
    cards()
    drawProgress()
    el('modelLabel').textContent=t('3 · Active model','3 · 当前模型')
    choice.setAttribute('aria-label',t('Local model','本机模型'))
    choice.replaceChildren(new Option(t('Off · rules only','关闭 · 仅规则'),''),...models.map(m=>
      new Option(m+(sizes[m]?' · '+bytes(sizes[m]):''),m)))
    choice.value=selected
    drawTest()
    el('aiInfo').textContent=t('Only excerpts and topics you request go to Ollama, without redaction. Check that your service stays local. AI suggestions stay in this tab, outside JSON reports.','仅按需将未经脱敏的摘录和主题交给 Ollama。请确认服务不会转发内容。AI 建议仅留在本页，不写入 JSON 报告。')
  }
  function clearTest(){
    testing?.abort()
    testing=null
    test=null
  }
  function select(name, user=false){
    if(name!==selected){
      clearTest()
      selected=name
      enabled=!!selected
      if(user){
        if(!selected)remember.checked=false
        savePreference()
      }
      resetAI()
    }
    render()
  }
  async function detect(first=false){
    clearTest()
    connection='checking'
    settings()
    try{
      const r=await fetch('/models',{cache:'no-store'})
      if(!r.ok)throw Error()
      const data=await r.json()
      models=data.models
      sizes=data.sizes||{}
      connection=models.length?'ok':'empty'
      if(first && models.includes(data.default))return select(data.default)
    }catch{models=[]; sizes={}; connection='offline'}
    const saved=localStorage.getItem(preference)
    select(models.includes(selected)?selected:models.includes(saved)?saved:'')
  }
  function drawTest(){
    const button=el('selfTest')
    button.disabled=!selected||!!testing||connection==='checking'
    button.textContent=testing?t('Testing…','自检中…'):t('Run self-test','一键自检')
    const status=el('testMessage')
    status.className=test?.state==='passed'?'passed':test&&!testing?'alert':''
    status.textContent=({
      running:t('Reading a fixed sample locally. The first run can take up to 50 s.','正在本机分析固定示例，首次加载最长需 50 秒。'),
      passed:t('Passed · Identified retention and matched the quote','自检通过 · 已识别数据保留并核对引文'),
      inconclusive:t('Model responded, but the sample did not pass. Try a different model or use rules only.','模型已响应，但示例未通过核对。可改用其他模型或仅用规则。'),
      failed:t('Could not verify this model. Check Ollama and available memory, then retry. Rules still work.','无法验证该模型。请检查 Ollama 和可用内存后重试，规则仍可使用。')
    })[test?.state]||t('The self-test uses a fixed sample and sends no report data.','自检只用固定示例，不发送报告内容。')
    if(test?.ms!=null)status.textContent+=' · '+(test.ms/1000).toFixed(1)+t(' s',' 秒')
  }
  el('selfTest').onclick=async()=>{
    if(!selected||testing)return
    const task=testing=new AbortController()
    test={state:'running'}
    drawTest()
    try{
      const r=await post('self-test',{model:selected},task.signal)
      if(!r.ok)throw Error()
      const result=await r.json()
      if(testing!==task)return
      if(result.model!==selected)throw Error()
      test={state:result.passed?'passed':'inconclusive',ms:result.elapsed_ms}
    }catch{if(testing===task)test={state:'failed'}}
    finally{if(testing===task){testing=null;drawTest()}}
  }

  function drawProgress(){
    el('transfer').hidden=!transfer
    if(!transfer)return
    const bar=el('pullProgress')
    const {model,phase,layer,completed,total,error}=transfer
    bar.hidden=el('stopPull').hidden=!pulling
    el('stopPull').textContent=t('Stop request','停止请求')
    const status=el('pullStatus')
    status.className=phase==='error'?'alert':''
    let message={
      starting:t('Connecting to the registry…','正在连接模型仓库…'),
      downloading:t('Layer ','分层下载 · 第 ')+layer+t('',' 层'),
      verifying:t('Verifying files…','正在核验文件…'),
      finishing:t('Finishing installation…','正在完成安装…'),
      done:t('Verified locally. Select Use when ready.','本机验证通过，需要时可点「选用」。'),
      stopped:t('Request stopped. Ollama may retain partial files.','已停止请求，Ollama 可能保留部分缓存。')
    }[phase]
    if(phase==='error')message=({
      exists:t('Tag already exists. Nothing was replaced. Check the model list.','标签已存在，未覆盖。请检查模型列表。'),
      busy:t('Another download is in progress. Retry later.','另一项下载正在进行，请稍后重试。'),
      offline:t('Check the Ollama connection, then retry.','请检查 Ollama 连接后重试。'),
      unverified:t('Local weights could not be verified. Check Ollama.','未能验证本机模型文件，请检查 Ollama。'),
      timeout:t('Download timed out. Check the network and retry.','下载超时，请检查网络后重试。'),
      interrupted:t('Download interrupted. Retry when connected.','下载中断，请在网络恢复后重试。')
    })[error]||t('Download failed. Check disk space and network, then retry.','下载失败，请检查磁盘空间和网络后重试。')
    if(phase==='downloading'&&total){
      bar.max=total
      bar.value=completed
      message+=' · '+bytes(completed)+' / '+bytes(total)+' ('+Math.floor(100*completed/total)+'%)'
    }else bar.removeAttribute('value')
    status.textContent=model+' · '+message
  }
  async function downloadModel({name,estimate}){
    if(pulling||models.includes(name))return
    if(!confirm(t('Download '+name+' (about '+estimate+') through Ollama? This contacts the online registry and uses local disk space. Stopping may leave cached files. The model stays off until selected.',
      '通过 Ollama 下载 '+name+'（约 '+estimate+'）？将联网访问模型仓库并占用本机磁盘。停止请求可能留下缓存。下载后需手动选用。')))return
    const task=pulling=new AbortController()
    transfer={model:name,phase:'starting'}
    settings()
    try{
      const response=await post('pull',{model:name,confirmed:true},task.signal)
      if(!response.ok)throw Error()
      const stream=response.body.pipeThrough(new TextDecoderStream()).getReader()
      let buffer=''
      while(true){
        const {done,value}=await stream.read()
        if(done)break
        buffer+=value
        const lines=buffer.split('\n')
        buffer=lines.pop()
        for(const line of lines){
          if(!line.trim())continue
          transfer={model:name,...JSON.parse(line)}
          drawProgress()
        }
      }
      if(!['done','error'].includes(transfer.phase))throw Error()
    }catch{
      transfer={model:name,phase:task.signal.aborted?'stopped':'error',error:'interrupted'}
    }finally{
      pulling=null
      readDevice()
      await detect()
    }
  }
  function openAISettings(){
    el('projects').open=false
    el('localSettings').open=el('aiSettings').open=true
    el('aiTitle').focus()
    el('aiSettings').scrollIntoView({block:'start'})
  }
  el('aiSettings').ontoggle=()=>{if(el('aiSettings').open)readDevice()}
  el('stopPull').onclick=()=>pulling?.abort()
  el('detect').onclick=()=>{readDevice();detect()}
  choice.onchange=()=>select(choice.value,true)
  return {settings, detect, openAISettings}
}

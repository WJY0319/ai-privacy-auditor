() => {
  const selector = 'main, [role="main"], article'
  const roots = Array.from(document.querySelectorAll(selector)).filter(n =>
    !n.parentElement?.closest(selector) && n.getClientRects().length && n.innerText.trim())
  if (!roots.length) roots.push(document.body)
  let visible = roots.map(n => n.innerText.trim()).join('\n')
  // Some component sites have an empty light DOM even when the notice is visible.
  if (!visible && document.querySelector('main,[role="main"],article')) {
    const lines = []
    let remaining = 50000
    function walk(node, depth) {
      if (remaining <= 0 || depth > 80) return
      if (node.nodeType === Node.TEXT_NODE) {
        const text = node.textContent.trim()
        if (!text || !node.parentElement?.checkVisibility({opacityProperty:true,visibilityProperty:true})) return
        const range = document.createRange()
        range.selectNodeContents(node)
        if (!range.getClientRects().length) return
        lines.push(text.slice(0,remaining))
        remaining -= text.length+1
        return
      }
      if (node.nodeType !== Node.ELEMENT_NODE ||
          node.matches('script,style,template,noscript,nav,form,dialog,button,svg,[hidden],[aria-hidden="true"]')) return
      const assigned = node.localName==='slot' ? node.assignedNodes({flatten:true}) : []
      for (const child of assigned.length ? assigned : (node.shadowRoot || node).childNodes)
        walk(child,depth+1)
    }
    walk(document.querySelector('main,[role="main"],article'),0)
    visible = lines.join('\n')
  }
  // A light-DOM heading can coexist with a notice inside an open component.
  const components = []
  for (const root of roots) {
    for (const host of [root,...root.querySelectorAll('*')]) {
      if (!host.shadowRoot || !host.checkVisibility({visibilityProperty:true,opacityProperty:true}) ||
          host.closest('nav,form,dialog,footer,[aria-hidden="true"]')) continue
      for (const part of host.shadowRoot.querySelectorAll('main,article,section,[role="main"],p,li')) {
        if (!part.checkVisibility({visibilityProperty:true,opacityProperty:true}) ||
            part.closest('nav,form,dialog,footer,[aria-hidden="true"]') ||
            part.parentElement?.closest('main,article,section,[role="main"],p,li')) continue
        components.push(part)
      }
    }
  }
  const clean = s => s.replace(/\s+/g, ' ').trim()
  for (const part of components) {
    const text=part.innerText.trim()
    if(text && !clean(visible).includes(clean(text))) visible += (visible?'\n':'')+text
  }
  const existing = clean(visible)
  const added = new Set()
  const sections = []
  for (const root of [...roots,...components]) {
    for (const control of root.querySelectorAll('details:not([open]), button[aria-expanded="false"][aria-controls],[role="tab"][aria-selected="false"][aria-controls]')) {
      const details = control.tagName === 'DETAILS'
      const panel = details ? control : control.getRootNode().getElementById(control.getAttribute('aria-controls'))
      if (!panel || !root.contains(panel) || panel.matches('nav,form,dialog,[role="menu"]')) continue
      if (control.matches('[role="tab"]') && (!panel.matches('[role="tabpanel"]') ||
          (panel.hasAttribute('aria-labelledby') && panel.getAttribute('aria-labelledby')!==control.id))) continue
      if (panel.closest('nav,form,dialog,[role="menu"]')) continue
      const copy = panel.cloneNode(true)
      copy.querySelectorAll('script,style,noscript,template,form,nav,button,summary,svg,iframe').forEach(n=>n.remove())
      copy.querySelectorAll('p,li,br,h1,h2,h3,h4,div,tr').forEach(n=>n.after('\n'))
      const lines = copy.textContent.split('\n').map(clean).filter(line=>{
        if (!line || existing.includes(line) || added.has(line)) return false
        added.add(line)
        return true
      })
      if (lines.length) sections.push(lines.join('\n'))
    }
  }
  return {visible, sections}
}

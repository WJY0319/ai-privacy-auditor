() => {
  const selector = 'main, [role="main"], article'
  const roots = Array.from(document.querySelectorAll(selector)).filter(n =>
    !n.parentElement?.closest(selector) && n.getClientRects().length && n.innerText.trim())
  if (!roots.length) roots.push(document.body)
  const visible = roots.map(n => n.innerText.trim()).join('\n')
  const clean = s => s.replace(/\s+/g, ' ').trim()
  const existing = clean(visible)
  const added = new Set()
  const sections = []
  for (const root of roots) {
    for (const control of root.querySelectorAll('details:not([open]), button[aria-expanded="false"][aria-controls]')) {
      const details = control.tagName === 'DETAILS'
      const panel = details ? control : document.getElementById(control.getAttribute('aria-controls'))
      if (!panel || !root.contains(panel) || panel.matches('nav,form,dialog,[role="menu"]')) continue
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

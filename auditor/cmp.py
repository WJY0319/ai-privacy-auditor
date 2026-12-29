"""Read top-frame CMP summaries locally. Never return raw SDK data."""
import asyncio

from playwright.async_api import Error


PROVIDERS = ("Cookiebot", "OneTrust", "Didomi", "Usercentrics")
FLAGS = ("preferences", "statistics", "marketing")

READ = r"""async () => {
  const pending = {reason:'pending'}, invalid = {reason:'incomplete'}
  const valid = xs => Array.isArray(xs) && xs.length > 0 && xs.length <= 2000
  const ids = xs => valid(xs) && new Set(xs).size === xs.length &&
    xs.every(x => typeof x === 'string' && x.trim() === x && x.length > 0)
  const count = xs => valid(xs) && xs.every(x => typeof x === 'boolean')
    ? {enabled:xs.filter(Boolean).length,total:xs.length} : invalid
  function cookie() {
    const c = window.Cookiebot
    if (!c) return null
    if (c.hasResponse !== true) return pending
    const v = c.consent
    const flags = [v?.preferences,v?.statistics,v?.marketing]
    const result = count(flags)
    return result.reason ? result : {...result,flags}
  }
  function one() {
    const c = window.OneTrust
    if (!c) return null
    const closed = c.IsAlertBoxClosedAndValid ?? c.IsAlertBoxClosed
    if (typeof closed !== 'function') return invalid
    if (closed.call(c) !== true) return pending
    const groups = c.GetDomainData()?.Groups
    const raw = window.OnetrustActiveGroups
    if (!valid(groups) || typeof raw !== 'string') return invalid
    const active = raw.split(',').filter(Boolean)
    const keys = groups.map(g => g.CustomGroupId || g.OptanonGroupId || g.GroupId)
    if (!ids(keys) || !ids(active) || active.some(k => !keys.includes(k))) return invalid
    const values = []
    for (const [i,g] of groups.entries()) {
      const on = active.includes(keys[i])
      if (g.SubGroups?.length) return invalid
      const status = g.Status?.toLowerCase()
      if (status === 'always active') {
        if (!on) return invalid
      } else if (status === 'active' || status === 'inactive') values.push(on)
      else return invalid
    }
    return count(values)
  }
  function didomi() {
    const c = window.Didomi
    if (!c) return null
    const s = c.getCurrentUserStatus()
    if (!s || typeof s.updated !== 'string' || !Number.isFinite(Date.parse(s.updated)) ||
        !/^gdpr$/i.test(s.regulation) || c.isUserStatusPartial() !== false) return pending
    const keys = c.getRequiredPurposeIds()
    if (!ids(keys) || !s.purposes || Array.isArray(s.purposes)) return invalid
    return count(keys.map(k => Object.hasOwn(s.purposes,k) ? s.purposes[k]?.enabled : undefined))
  }
  async function uc() {
    const c = window.__ucCmp || window.UC_UI
    if (!c) return null
    if (await c.isInitialized() !== true || await c.isConsentRequired() !== false) return pending
    const all = await c.getServicesBaseInfo()
    if (!valid(all) || !all.every(s => typeof s.isEssential === 'boolean')) return invalid
    const services = all.filter(s => !s.isEssential)
    const affirmative = type => type === 'explicit' || type === 'EXPLICIT'
    function explicit({consent}) {
      if (!consent || (consent.type !== undefined && !affirmative(consent.type))) return false
      const h = consent.history
      if (h === undefined || (Array.isArray(h) && !h.length)) return affirmative(consent.type)
      if (!valid(h) || !h.every(x => Number.isFinite(x.timestamp) && x.timestamp > 0)) return false
      const latest = Math.max(...h.map(x => x.timestamp))
      return h.filter(x => x.timestamp === latest)
        .every(x => affirmative(x.type) && x.status === consent.status)
    }
    if (!services.every(explicit)) return pending
    return count(services.map(s => s.consent.status))
  }
  return Promise.all([cookie,one,didomi,uc].map(async read => {
    let timer
    try {
      return await Promise.race([read(),new Promise(resolve => {
        timer = setTimeout(() => resolve({reason:'timeout'}),400)
      })])
    } catch { return invalid }
    finally { clearTimeout(timer) }
  }))
}"""


async def read_preferences(page):
    result = dict(cookiebot=None, cmp_signals=[])
    try:
        rows = await asyncio.wait_for(page.evaluate(READ), 1)
    except (Error, TimeoutError):
        return result
    if not isinstance(rows, list) or len(rows) != len(PROVIDERS):
        return result
    for provider, row in zip(PROVIDERS, rows):
        if row is None:
            continue
        item = dict(provider=provider, reason="incomplete")
        result["cmp_signals"].append(item)
        if not isinstance(row, dict):
            continue
        if "reason" in row:
            if row["reason"] in ("pending", "timeout"):
                item["reason"] = row["reason"]
            continue
        n, total = row.get("enabled"), row.get("total")
        if type(n) is not int or type(total) is not int or not 0 <= n <= total <= 2000 or not total:
            continue
        if provider == "Cookiebot":
            flags = row.get("flags")
            if not (isinstance(flags, list) and len(flags) == total == 3
                    and all(type(x) is bool for x in flags) and sum(flags) == n):
                continue
            result["cookiebot"] = dict(zip(FLAGS, flags))
        del item["reason"]
        item.update(enabled=n, total=total)
    return result


def stage_signal(choice, sample):
    if "cmp_signals" not in sample:
        return consistency(choice, sample.get("cookiebot"))
    rows = sample["cmp_signals"]
    if any(r["enabled"] != (r["total"] if choice == "accept" else 0)
           for r in rows if "enabled" in r):
        return "review"
    return "consistent" if rows and all("enabled" in r for r in rows) else "unknown"


def scope(sample):
    if "cmp_signals" not in sample:
        return [("Cookiebot", 3)] if sample.get("cookiebot") else []
    return [(r["provider"], r.get("total")) for r in sample["cmp_signals"]]


def consistency(choice, flags):
    if flags is None:
        return "unknown"
    return "consistent" if all(v == (choice == "accept") for v in flags.values()) else "review"

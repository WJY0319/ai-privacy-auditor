"""In-memory SDK fixtures only, no customer domains or remote scripts."""
import unittest
from playwright.async_api import async_playwright

from auditor.cmp import read_preferences, stage_signal
from auditor.consent import review_stages
from auditor.scan import browser_channel


class Platforms(unittest.IsolatedAsyncioTestCase):
    async def test_preference_matrix(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(channel=browser_channel(), chromium_sandbox=True)

            page = await browser.new_page()

            async def sample(js, expected):
                await page.evaluate(js if js.startswith("() =>") else "() => { " + js + " }")
                result = await read_preferences(page)
                self.assertEqual(stage_signal("reject", result), expected, result)
                self.assertNotIn("private", str(result))
                return dict(result, attempts=[])

            await sample("window.OneTrust={IsAlertBoxClosed:()=>false}", "unknown")
            first = await sample("""() => {
              window.groups=[{CustomGroupId:'core',Status:'always active'},
                {CustomGroupId:'private',Status:'inactive'}]
              window.OnetrustActiveGroups=',core,'
              OneTrust.IsAlertBoxClosed=()=>true
              OneTrust.GetDomainData=()=>({Groups:groups})
            }""", "consistent")
            other = await sample("OnetrustActiveGroups=',core,private,'", "review")
            self.assertEqual(stage_signal("accept", other), "consistent")
            self.assertEqual(review_stages(dict(after=first, other=other))[0]["code"], "changed")
            await sample("OnetrustActiveGroups=',other,'", "unknown")
            await sample("OneTrust.IsAlertBoxClosedAndValid=()=>false", "unknown")
            await sample("""() => {
              delete window.OneTrust
              window.state={regulation:'GDPR',user_id:'private',purposes:{
                analytics:{enabled:false},core:{enabled:true}}}
              window.Didomi={getCurrentUserStatus:()=>state,getRequiredPurposeIds:()=>['analytics'],
                             isUserStatusPartial:()=>false}
            }""", "unknown")
            await sample("state.updated='2025-02-01T00:00:00Z'", "consistent")
            await sample("Didomi.isUserStatusPartial=()=>true", "unknown")
            await sample("Didomi.isUserStatusPartial=()=>false;state.purposes.analytics.enabled='false'", "unknown")
            didomi = await sample("state.purposes.analytics.enabled=true", "review")
            self.assertEqual([x["code"] for x in review_stages(dict(after=first, delayed=didomi))],
                             ["scope", "conflict"])
            mixed = await sample("""() => {
              window.services=[{isEssential:true,consent:{status:true}},
                {isEssential:false,name:'private',consent:{status:false,type:'EXPLICIT'}}]
              window.__ucCmp={isInitialized:async()=>true,isConsentRequired:async()=>false,
                getServicesBaseInfo:async()=>services}
            }""", "review")
            self.assertEqual(len(mixed["cmp_signals"]), 2)
            await sample("delete window.Didomi;services[1].consent.type='IMPLICIT'", "unknown")
            await sample("services[1].consent.type='EXPLICIT'", "consistent")
            await sample("""services[1].consent={status:false,history:[
              {timestamp:2,type:'explicit',status:false},{timestamp:1,type:'IMPLICIT',status:true}]}""",
                         "consistent")
            await sample("services[1].consent.history.push({timestamp:2,type:'EXPLICIT',status:true})", "unknown")
            await sample("services[1].consent.history.pop();services[1].consent.history[0].status=true", "unknown")
            await sample("services[1].consent.history[0].status=false;__ucCmp.isConsentRequired=()=>true", "unknown")
            await sample("""window.UC_UI={isInitialized:()=>true,isConsentRequired:()=>false,
              getServicesBaseInfo:()=>services};delete window.__ucCmp""", "consistent")
            await sample("UC_UI.getServicesBaseInfo=()=>{throw Error('private')}", "unknown")
            slow = await sample("""window.Cookiebot={hasResponse:true,consent:{
              preferences:false,marketing:false,statistics:false}}
              UC_UI.getServicesBaseInfo=()=>new Promise(()=>{})""", "unknown")
            self.assertEqual(slow["cmp_signals"][-1]["reason"], "timeout")
            self.assertFalse(slow["cookiebot"]["statistics"])
            await browser.close()

import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from auditor import catalog17
from auditor.portfolio import evidence
from auditor.services import classify, VERSION, RULES
from tests.test_evidence50 import result
from tools import catalog


class Catalog(unittest.TestCase):
    def test_snapshot(self):
        self.assertEqual(set(catalog17.DOMAINS), catalog.ALLOW)
        self.assertEqual(catalog17.RELEASE, catalog.PIN)
        self.assertIn(catalog17.LICENSE.strip(), (catalog.OUTPUT.parents[1]/"NOTICE").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(catalog17.LICENSE.encode()).hexdigest(), catalog.LICENSE_HASH)
        for domain in catalog.ALLOW:
            self.assertEqual(domain.count("."), 1)
            for host in (domain, "docs."+domain, "www."+domain, "login.eu."+domain, "x."+domain+".example.org",
                         "support."+domain, "fake-"+domain, "x.."+domain, "-ab."+domain):
                if host not in RULES:
                    self.assertIsNone(classify([dict(host=host, count=1)])["hosts"][0]["service"], host)
            item = dict(host="probe."+domain, type="fetch", count=1, role="events")
            record = result("We never use advertising. We never use analytics.", [item], VERSION)
            match = record["services"]["hosts"][0]
            self.assertEqual(match["matched_host"], "*."+domain)
            self.assertEqual(match["endpoint_role"], "sdk_api")
            self.assertNotIn("event_indices", match)
            row = record["comparison"]["rows"][0]
            self.assertEqual(row["status"], "用途待核实")
            self.assertEqual(row["match_confidence"], "limited")
            self.assertEqual(evidence(record)["row:0"]["match_type"], "domain")
            self.assertIsNone(classify([item], "1.6.0")["hosts"][0]["service"])

    def test_priority_and_scope(self):
        for host in ("123.fls.doubleclick.net", "www.google-analytics.com", "ib.adnxs.com"):
            request = [dict(host=host, count=1)]
            self.assertEqual(classify(request)["hosts"], classify(request, "1.6.0")["hosts"])
        for host in ("www.microsoft.com", "assets.bing.com", "foo.yahoo.com", "www.linkedin.com",
                     "js.example.cloudfront.net", "notgoogle-analytics.com", "a.fls.doubleclick.net"):
            self.assertIsNone(classify([dict(host=host, count=1)])["hosts"][0]["service"])
        req = dict(host="ADS.Pubmatic.COM.", count=1, type="script")
        record = result("We never use Adform. We use PubMatic.", [req], VERSION)
        row = record["comparison"]["rows"][0]
        self.assertEqual([r["quote"] for r in row["citations"]], ["We use PubMatic."])
        self.assertEqual(row["endpoint_role"], "asset")
        self.assertEqual(row["match_confidence"], "limited")

    def test_release_check_never_changes_the_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"metadata.json"
            meta = dict(name="third-party-web", version=catalog.PIN, license="MIT",
                        dist=dict(integrity=catalog.INTEGRITY))
            path.write_text(json.dumps(meta))
            self.assertEqual(catalog.check_metadata(path), (catalog.PIN, catalog.INTEGRITY))
            for change in [dict(license="CC-BY-NC-SA-4.0"), dict(name="another-package"),
                           dict(dist=dict(integrity="sha512-"+"A"*86+"=="))]:
                path.write_text(json.dumps({**meta, **change}))
                with self.assertRaises(ValueError):
                    catalog.check_metadata(path)

    def test_offline_compiler(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(catalog, "ALLOW", {"example.com"}):
            path = Path(folder)/"sample.tgz"

            def build(license_text=catalog17.LICENSE, pattern="*.example.com"):
                files = {"LICENSE": license_text,
                         "package.json": json.dumps(dict(name="third-party-web", version="1.0.0", license="MIT")),
                         "dist/entities-nostats.json": json.dumps([dict(name="Example", category="ad",
                             domains=[pattern, "*.unreviewed.example"])])}
                with tarfile.open(path, "w:gz") as bundle:
                    for key, value in files.items():
                        data = value.encode()
                        info = tarfile.TarInfo("package/"+key)
                        info.size = len(data)
                        bundle.addfile(info, BytesIO(data))
                return "sha512-"+base64.b64encode(hashlib.sha512(path.read_bytes()).digest()).decode()

            digest = build()
            self.assertNotIn("unreviewed", catalog.compile_archive(path, "1.0.0", digest))
            for version, integrity in [("1.0.0", "wrong"), ("1.0.1", digest)]:
                with self.assertRaises(ValueError):
                    catalog.compile_archive(path, version, integrity)
            for change in [dict(license_text="Changed"), dict(pattern="example.com"), dict(pattern="*.other.com")]:
                with self.assertRaises(ValueError):
                    catalog.compile_archive(path, "1.0.0", build(**change))

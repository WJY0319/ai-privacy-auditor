from io import BytesIO
import unittest
from pypdf import PdfWriter
from fastapi.testclient import TestClient
from auditor.app import app
from auditor.pdf import MAX_BYTES
from auditor.services import classify


def blank(pages=1, password=None):
    out = BytesIO()
    pdf = PdfWriter()
    for _ in range(pages):
        pdf.add_blank_page(width=100, height=100)
    if password:
        pdf.encrypt(password)
    pdf.write(out)
    return out.getvalue()


class Documents(unittest.TestCase):
    def test_errors(self):
        with TestClient(app) as c:
            for content, status, detail in [
                (b'not a PDF', 422, 'invalid'), (b'%PDF-invalid', 422, 'invalid'),
                (blank(), 422, 'no_text'), (blank(password='sample'), 422, 'encrypted'),
                (blank(101), 422, 'pages'), (bytes(MAX_BYTES+1), 413, 'size')
            ]:
                r = c.post('/pdf', content=content, headers={'Content-Type':'application/pdf'})
                self.assertEqual((r.status_code, r.json()['detail']), (status, detail))

    def test_service_versions(self):
        attempts = [dict(host='unpkg.com', count=1)]
        self.assertIsNone(classify(attempts, '0.4.0')['hosts'][0]['service'])
        self.assertEqual(classify(attempts)['hosts'][0]['service'], 'UNPKG')

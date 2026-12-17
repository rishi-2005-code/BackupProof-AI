from io import BytesIO
from pypdf import PdfReader
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.executive_report import make_report
from backend.engine.stress_test import blue_assessment
client=TestClient(app)

def text(pdf):
    return '\n'.join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)

def test_pdf_structure():
    pdf=make_report(); assert pdf.startswith(b'%PDF-'); assert len(PdfReader(BytesIO(pdf)).pages)>=2

def test_coverage_parity():
    r=blue_assessment('cold_fog',200000,14); s=text(make_report())
    assert f"{r['robust_plan']['worst_coverage']:.2f}%" in s
    assert f"{r['baseline']['worst_coverage']:.2f}%" in s
    assert f"{r['worst_case_gain_pp']:.2f} percentage points" in s

def test_budget_and_actions():
    r=blue_assessment('cold_fog',200000,14); s=text(make_report())
    assert f"INR {r['spent_inr']:,.0f}" in s
    assert all(a['label'] in ' '.join(s.split()) for a in r['selected_actions'])

def test_no_budget_no_preparation():
    assert 'No feasible selected improvements' in text(make_report('cold_fog',0,0))

def test_historical_context():
    s=text(make_report('air_pollution')); assert '2024-11-17' in s and '457' in s and 'do not calibrate' in s
    assert 'No curated historical event' in text(make_report('festive'))

def test_limitations():
    s=text(make_report()); assert 'not a clinical' in s and 'SYNTHETIC PLANNING ESTIMATES' in s

def test_report_endpoint():
    r=client.get('/api/executive-report'); assert r.status_code==200 and r.headers['content-type']=='application/pdf' and r.content.startswith(b'%PDF-') and 'attachment' in r.headers['content-disposition']

def test_bad_inputs():
    for query in ['scenario=unknown','budget_inr=-1','prep_days=91']:
        assert client.get('/api/executive-report?'+query).status_code==422

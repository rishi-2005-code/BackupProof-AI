from io import BytesIO
import pytest
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.plan_ingestion import extract_candidates, ingest_pdf, MAX_BYTES

client = TestClient(app)


def pdf_bytes(lines=(), encrypted=False, pages=1):
    writer = PdfWriter()
    for _ in range(pages):
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject()
        stream.set_data(('BT /F1 12 Tf 40 750 Td 16 TL ' + ' T* '.join('('+s+') Tj' for s in lines) + ' ET').encode())
        page[NameObject('/Contents')] = writer._add_object(stream)
    if encrypted: writer.encrypt('test-password')
    out = BytesIO(); writer.write(out); return out.getvalue()


def test_explicit_dependency():
    r = extract_candidates(['Clinic A depends on Staff Pool'])
    assert len(r['nodes']) == 2 and len(r['edges']) == 1
    assert r['edges'][0]['evidence'][0]['page'] == 1


def test_shared_dependency():
    r = extract_candidates(['Provider A relies on Staff Pool\nProvider B relies on Staff Pool'])
    assert len(r['nodes']) == 3
    assert r['edges'][0]['target'] == r['edges'][1]['target']


def test_duplicate_evidence():
    r = extract_candidates(['Dependency: Clinic A -> Vendor A','clinic a depends on vendor a'])
    assert len(r['edges']) == 1
    assert [e['page'] for e in r['edges'][0]['evidence']] == [1,2]


def test_unrecognized_and_self_edge():
    r = extract_candidates(['Winter plan for review\nDependency: Clinic A -> Clinic A'])
    assert r['edges'] == [] and r['warnings']


def test_pdf_ingestion():
    r = ingest_pdf(pdf_bytes(['Dependency: Clinic A -> Vendor A']))
    assert len(r['edges']) == 1 and r['page_count'] == 1
    assert r['data_type'] == 'unverified_document_candidates'


def test_blank_pdf_warning():
    assert any('OCR' in w for w in ingest_pdf(pdf_bytes())['warnings'])


def test_invalid_pdf():
    with pytest.raises(ValueError): ingest_pdf(b'not PDF')
    with pytest.raises(ValueError): ingest_pdf(pdf_bytes(encrypted=True))
    with pytest.raises(ValueError): ingest_pdf(pdf_bytes(pages=31))


def test_upload_api():
    r = client.post('/api/plan-ingestion', files={'file': ('plan.pdf',pdf_bytes(['Clinic A relies on Vendor A']),'application/pdf')})
    assert r.status_code == 200 and len(r.json()['edges']) == 1


def test_upload_validation():
    assert client.post('/api/plan-ingestion',files={'file':('bad.pdf',b'invalid','application/pdf')}).status_code == 422
    assert client.post('/api/plan-ingestion',files={'file':('big.pdf',b'x'*(MAX_BYTES+1),'application/pdf')}).status_code == 413

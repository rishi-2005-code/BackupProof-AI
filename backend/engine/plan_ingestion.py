"""Local, conservative extraction of explicitly stated dependency candidates."""
from io import BytesIO
import re
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 30
MAX_TEXT = 100_000
MAX_EDGES = 60
LABEL = r"[A-Za-z0-9][A-Za-z0-9 &'()/,._-]{0,79}?"
PATTERNS = [
    re.compile(rf"^Dependency:\s*({LABEL})\s*->\s*({LABEL})\s*[.]?$", re.I),
    re.compile(rf"^({LABEL})\s+(?:depends on|relies on)\s+({LABEL})\s*[.]?$", re.I),
]


def extract_candidates(pages):
    edges, nodes, warnings = {}, {}, []
    for number, text in enumerate(pages, 1):
        for line in text.splitlines():
            line = ' '.join(line.split())
            match = next((m for p in PATTERNS if (m := p.fullmatch(line))), None)
            if not match:
                continue
            source, target = (v.strip().rstrip('.') for v in match.groups())
            if not source or not target or source.casefold() == target.casefold():
                continue
            key = (source.casefold(), target.casefold())
            if key in edges:
                evidence = {'page': number, 'quote': line}
                if evidence not in edges[key]['evidence'] and len(edges[key]['evidence']) < 5:
                    edges[key]['evidence'].append(evidence)
                continue
            if len(edges) >= MAX_EDGES:
                if 'Candidate limit reached.' not in warnings:
                    warnings.append('Candidate limit reached.')
                continue
            for label in (source, target):
                k = label.casefold()
                if k not in nodes:
                    nodes[k] = {'id': f'n{len(nodes)+1}', 'label': label}
            edges[key] = {'id': f'e{len(edges)+1}', 'source': nodes[key[0]]['id'],
                          'target': nodes[key[1]]['id'], 'evidence': [{'page': number, 'quote': line}]}
    if not edges:
        warnings.append('No explicit dependency lines recognized; review the plan manually.')
    return {'nodes': list(nodes.values()), 'edges': list(edges.values()), 'warnings': warnings}


def ingest_pdf(raw):
    if not raw or len(raw) > MAX_BYTES or not raw.startswith(b'%PDF-'):
        raise ValueError('Upload a valid PDF up to 5 MiB.')
    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            raise ValueError('Encrypted PDFs are not supported.')
        count = len(reader.pages)
        if not 1 <= count <= MAX_PAGES:
            raise ValueError('PDF must contain 1–30 pages.')
        pages, total = [], 0
        for page in reader.pages:
            text = page.extract_text() or ''
            total += len(text)
            if total > MAX_TEXT:
                raise ValueError('Extracted text exceeds the prototype limit.')
            pages.append(text)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('PDF could not be read. Use a valid text-based PDF.') from exc
    result = extract_candidates(pages)
    if any(not page.strip() for page in pages):
        result['warnings'].append('Some pages contain no extractable text. OCR is not supported.')
    return {**result, 'page_count': count, 'data_type': 'unverified_document_candidates',
            'limitation': 'Explicit-line extraction only; not a complete document interpretation. Human approval is required. Imported graphs do not replace the simulation model.'}

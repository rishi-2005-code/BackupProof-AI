#!/usr/bin/env python3
"""BackupProof AI local QA. No source changes, cloud deployment, or Git push."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = 'http://127.0.0.1:8080'
WEB = 'http://127.0.0.1:5173'
SAM = 'http://127.0.0.1:3001'
SCENARIOS = ('cold_fog', 'air_pollution', 'mountain_winter', 'festive')


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-agents', action='store_true', help='Also run both real AI browser workflows (may be slow).')
    args = parser.parse_args()
    if not (ROOT / 'backend/main.py').is_file():
        sys.exit(f'Project not found at {ROOT}')
    sys.path.insert(0, str(ROOT))
    import httpx
    from playwright.sync_api import sync_playwright, expect
    passed, failed, warnings = [], [], []

    def check(label, fn):
        print(f'RUN: {label}', flush=True)
        try:
            fn()
        except Exception as e:
            failed.append(label)
            print(f'FAIL: {label}: {e}', flush=True)
        else:
            passed.append(label)
            print(f'PASS: {label}', flush=True)

    def cmd(command, cwd=ROOT):
        subprocess.run(command, cwd=cwd, check=True, timeout=240)

    check('Backend regression suite', lambda: cmd([sys.executable, '-m', 'pytest', 'tests/', '-q']))
    check('Production frontend build', lambda: cmd(['npm', 'run', 'build'], ROOT / 'frontend'))
    check('Python dependency consistency', lambda: cmd([sys.executable, '-m', 'pip', 'check']))
    def git_safety():
        tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
        suspicious = []
        for name in tracked:
            parts = Path(name).parts
            base = Path(name).name
            if (any(x in parts for x in ('.venv', '.aws', 'node_modules', '.aws-sam'))
                    or base.endswith(('.pem', '.key'))
                    or (base == '.env' or (base.startswith('.env.') and base != '.env.example'))):
                suspicious.append(name)
        require(not suspicious, 'Sensitive/generated tracked paths: ' + ', '.join(suspicious[:8]))
    check('Git tracked-file hygiene (filename checks only)', git_safety)
    with httpx.Client(timeout=25, trust_env=False) as http:
        def request(method, path, status=200, base=API, **kwargs):
            r = http.request(method, base + path, **kwargs)
            require(r.status_code == status, f'{method} {path}: expected {status}, got {r.status_code}: {r.text[:180]}')
            return r

        def health():
            request('GET', '/api/health')
            request('GET', '/openapi.json')
            request('GET', '/', base=WEB)
        check('Local frontend and backend availability', health)

        def scenarios():
            for s in SCENARIOS:
                params = {'scenario': s, 'budget_inr': 200000, 'prep_days': 14}
                a = request('GET', '/api/optimizer', params=params).json()
                require(a['solver_status'] == 'OPTIMAL', s + ': solver not optimal')
                require(0 <= a['spent_inr'] <= 200000, s + ': over budget')
                require(0 <= a['optimized_coverage'] <= 100, s + ': coverage out of range')
                require(a['optimized_coverage'] >= a['baseline_coverage'], s + ': coverage regression')
                require(all(x['lead_days'] <= 14 for x in a['selected_actions']), s + ': lead time exceeded')
                r = request('GET', '/api/simulation', params={'scenario': s}).json()
                g = request('GET', '/simulation', base=SAM, params={'scenario': s}).json()
                for k in ('total_demand','baseline_coverage','improved_coverage','additional_slots_covered'):
                    require(r['summary'][k] == g['summary'][k], f'{s}: SAM mismatch {k}')
        check('Four scenarios: optimizer constraints and SAM HTTP parity', scenarios)

        def invalid():
            for path, params in [('/api/optimizer',{'budget_inr':-1}),('/api/optimizer',{'prep_days':91}),('/api/sensitivity',{'scenario':'invalid'}),('/api/plan-reality',{'declared_target':101}),('/api/patient-impact',{'slot_minutes':0}),('/api/executive-report',{'budget_inr':2000001})]:
                request('GET', path, 422, params=params)
            request('POST', '/api/assessment-archive', 422, json={'unexpected':'demo'})
            request('GET', '/simulation', 400, base=SAM, params={'scenario':'invalid'})
        check('Invalid input and request schema rejection', invalid)

        def upload_guards():
            request('POST','/api/plan-ingestion',422,files={'file':('fake.pdf',b'not a PDF','application/pdf')})
            request('POST','/api/plan-ingestion',413,files={'file':('large.pdf',b'%PDF-'+b'x'*(5*1024*1024),'application/pdf')})
        check('PDF file validation and upload size limit', upload_guards)

        def cors():
            r=request('GET','/api/health',headers={'Origin':WEB})
            require(r.headers.get('access-control-allow-origin') in (WEB,'*'), 'Frontend origin not allowed')
            evil=request('GET','/api/health',headers={'Origin':'https://untrusted.invalid'})
            if evil.headers.get('access-control-allow-origin') in ('*','https://untrusted.invalid'):
                warnings.append('CORS allows an untrusted origin; restrict before any public deployment.')
                print('WARN: permissive CORS', flush=True)
        check('CORS configuration probe', cors)

        def db():
            cmd([sys.executable, '-m', 'backend.engine.assessment_store'])
            a=request('GET','/api/assessment-archive').json()
            require(isinstance(a['records'],list),'Archive response invalid')
        check('Real DynamoDB read/write and test-record cleanup', db)

        def pdf_api():
            from pypdf import PdfReader
            from io import BytesIO
            r=request('GET','/api/executive-report')
            require('application/pdf' in r.headers.get('content-type',''),'Wrong content type')
            p=PdfReader(BytesIO(r.content)); require(len(p.pages)>0,'Empty PDF')
            text=' '.join(page.extract_text() or '' for page in p.pages).lower()
            require('synthetic' in text,'Missing synthetic-data disclaimer')
        check('PDF API content and modeling disclaimer', pdf_api)

    sample = next((p for p in (ROOT/'data'/'sample_contingency_plan.pdf', Path.home()/'Downloads'/'backupProof_sample_plan.pdf', Path.home()/'Downloads'/'backupProof_sample_plan(1).pdf',Path.home()/'Downloads'/'backupProof_sample_plan (1).pdf') if p.is_file()), None)
    if sample is None:
        candidates=sorted((Path.home()/'Downloads').glob('backupProof_sample_plan*.pdf'))
        sample=candidates[0] if candidates else None
    browser_errors=[]
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory(prefix='backupproof-qa-') as tmp:
            browser=pw.chromium.launch(headless=True)
            context=browser.new_context(viewport={'width':1440,'height':900},accept_downloads=True)
            page=context.new_page(); page.set_default_timeout(20000)
            page.on('pageerror', lambda error: browser_errors.append(str(error)))
            def panel(id):
                if page.evaluate('location.hash') != '#'+id:
                    page.goto(WEB.rstrip('/')+'/#'+id,wait_until='domcontentloaded',timeout=30000)
                loc=page.locator('#'+id)
                expect(loc).to_be_visible(); loc.scroll_into_view_if_needed()
                return loc
            def open_app():
                page.goto(WEB,wait_until='domcontentloaded',timeout=30000)
                for id in ('decision-intelligence','budget-optimizer','strands-intelligence','winter-war-room','patient-impact','plan-ingestion','assessment-archive','historical-intelligence','executive-report'):
                    panel(id)
            check('Chromium: dashboard renders all nine advanced modules',open_app)
            def click_response(id,button,path,status=200,timeout=30000):
                loc=panel(id)
                with page.expect_response(lambda r: path in r.url and r.request.method!='OPTIONS',timeout=timeout) as result:
                    loc.get_by_role('button',name=button,exact=True).click()
                require(result.value.status==status,f'{path}: HTTP {result.value.status}')
                return result.value
            def decision():
                loc=panel('decision-intelligence')
                expect(loc.get_by_role('heading',name='Sensitivity analysis')).to_be_visible()
                loc.get_by_role('button',name='Improved',exact=True).click()
                expect(loc.get_by_role('button',name='Improved',exact=True)).to_have_attribute('aria-pressed','true')
                expect(loc.get_by_role('heading',name='Plan vs. Reality')).to_be_visible()
            check('Chromium: sensitivity plan switching',decision)
            def optimizer():
                loc=panel('budget-optimizer')
                expect(loc.get_by_text('Optimal in model')).to_be_visible()
                loc.locator('select').select_option('air_pollution')
                response=click_response('budget-optimizer','Optimize plan','/api/optimizer')
                require(response.json()['scenario']=='air_pollution','Wrong scenario')
                expect(loc.get_by_text('Optimal in model')).to_be_visible()
            check('Chromium: optimizer scenario selection and recalculation',optimizer)
            def war():
                click_response('winter-war-room','Quick stress test','/api/tabletop')
                expect(panel('winter-war-room').get_by_role('heading',name='Four stress scenarios')).to_be_visible()
            check('Chromium: War Room quick stress test',war)
            def impact():
                click_response('patient-impact','Calculate impact','/api/patient-impact')
                expect(panel('patient-impact').get_by_role('heading',name='Appointment coverage vs. demand')).to_be_visible()
            check('Chromium: patient impact calculation',impact)
            def ingestion():
                require(sample is not None,'Sample PDF missing from Downloads; download Step 29 sample again.')
                loc=panel('plan-ingestion'); loc.locator('input[type=file]').set_input_files(str(sample))
                result=click_response('plan-ingestion','Extract dependency candidates','/api/plan-ingestion').json()
                require(len(result['edges'])==6,'Expected six sample dependencies')
                boxes=loc.get_by_role('checkbox'); expect(boxes).to_have_count(6)
                for i in range(6):
                    expect(boxes.nth(i)).not_to_be_checked(); boxes.nth(i).check()
                with page.expect_download() as dl:
                    loc.get_by_role('button',name='Export reviewed graph (JSON)').click()
                dest=Path(tmp)/'graph.json'; dl.value.save_as(str(dest)); data=json.loads(dest.read_text())
                require(len(data['edges'])==6,'Exported edge count incorrect')
            check('Chromium: PDF upload, human review and JSON export',ingestion)
            def archive():
                click_response('assessment-archive','Load history','/api/assessment-archive')
                expect(panel('assessment-archive').get_by_text('Archive loaded from DynamoDB Local.')).to_be_visible()
            check('Chromium: DynamoDB archive retrieval',archive)
            def historical():
                loc=panel('historical-intelligence')
                expect(loc.get_by_role('heading',name='Modeled appointment coverage')).to_be_visible()
                select=loc.locator('select'); require(select.locator('option').count()>=2,'Missing historical records')
                with page.expect_response(lambda r:'/api/historical-events/' in r.url,timeout=30000) as res:
                    select.select_option(index=1)
                require(res.value.ok,'Historical replay failed')
                expect(loc.get_by_role('heading',name='Modeled appointment coverage')).to_be_visible()
            check('Chromium: historical event switching',historical)
            def export():
                loc=panel('executive-report')
                with page.expect_download(timeout=30000) as dl:
                    loc.get_by_role('button',name='Download executive PDF').click()
                dest=Path(tmp)/'report.pdf'; dl.value.save_as(str(dest))
                require(dest.read_bytes().startswith(b'%PDF-'),'Invalid downloaded PDF')
            check('Chromium: executive PDF download',export)
            if args.live_agents:
                def agent():
                    r=click_response('strands-intelligence','Run Strands assessment','/api/agent/assess',timeout=200000).json()
                    require(r['status']=='completed','Agent did not complete')
                    require({'assess_winter_coverage','recommend_budget_plan'} <= {t['tool'] for t in r['trace'] if t['status']=='completed'},'Missing tools')
                    expect(panel('strands-intelligence').get_by_role('heading',name='Recorded tool execution')).to_be_visible()
                check('Chromium: genuine Strands agent workflow',agent)
                def teams():
                    click_response('winter-war-room','Run both Strands agents','/api/tabletop/agents',timeout=330000)
                    expect(panel('winter-war-room').get_by_role('heading',name='Recorded Strands execution')).to_be_visible()
                check('Chromium: genuine two-agent workflow',teams)
            else:
                print('SKIP: Live AI browser runs; use --live-agents to include them.',flush=True)
            def mobile():
                page.set_viewport_size({'width':390,'height':844}); page.goto(WEB,wait_until='domcontentloaded'); panel('budget-optimizer')
                overflow=page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
                require(overflow<=2,f'Mobile page horizontal overflow: {overflow}px')
            check('Chromium: mobile viewport overflow',mobile)
            check('Chromium: no uncaught page errors',lambda: require(not browser_errors,'; '.join(browser_errors[:5])))
            context.close(); browser.close()
    except Exception as exc:
        failed.append('Chromium initialization or session')
        print(f'FAIL: Chromium initialization or session: {exc}',flush=True)
    print('\nQA SUMMARY:',len(passed),'passed;',len(failed),'failed;',len(warnings),'warnings')
    for item in warnings: print('WARN:',item)
    for item in failed: print('FAIL:',item)
    print('Local demo checks only; not a production security certification or clinical validation.')
    print('No cloud deployment or Git push performed. No source files modified.')
    return int(bool(failed))


if __name__=='__main__':
    sys.exit(main())

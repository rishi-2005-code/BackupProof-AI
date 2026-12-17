"""Deterministic Chromium integration checks; does not pretend to run live agents."""
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect
from scripts.build_judge_demo import build

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"artifacts"

def wait_for(url):
    for _ in range(120):
        try:
            with urllib.request.urlopen(url,timeout=2) as response:
                if response.status==200:return
        except Exception:
            time.sleep(.5)
    raise RuntimeError("Service did not start: "+url)

def main():
    ART.mkdir(exist_ok=True)
    demo=build(ART/"index.html")
    processes=[]
    try:
        processes.append(subprocess.Popen([sys.executable,"-m","uvicorn","backend.main:app","--host","127.0.0.1","--port","8080"],cwd=ROOT))
        processes.append(subprocess.Popen(["npm","run","dev","--","--host","127.0.0.1","--port","5173","--strictPort"],cwd=ROOT/"frontend"))
        wait_for("http://127.0.0.1:8080/api/health")
        wait_for("http://127.0.0.1:5173")
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto("http://127.0.0.1:5173",wait_until="domcontentloaded")
            page.locator('nav[aria-label="Main navigation"]').get_by_role("link",name="Monitoring",exact=True).click()
            page.locator(".workspace-tabs").get_by_role("link",name="Predictive alerts",exact=True).click()
            expect(page.locator(".workspace-content")).to_have_attribute("data-page","predictive-alerts")
            assert page.locator("#regional-network").count()==0
            alert=page.locator("#predictive-alerts")
            expect(alert.get_by_role("heading",name="Predictive alert intelligence")).to_be_visible(timeout=30000)
            expect(alert.get_by_role("heading",name="Alert transition history")).to_be_visible()
            page.locator('nav[aria-label="Main navigation"]').get_by_role("link",name="Regional intelligence",exact=True).click()
            geo=page.locator("#geo-intelligence")
            expect(geo.get_by_role("heading",name="Regional geographic intelligence")).to_be_visible(timeout=30000)
            expect(geo.get_by_role("button",name="Compare road corridors")).to_be_enabled(timeout=30000)
            geo.screenshot(path=str(ART/"geographic-catalog.png"))
            for city,name in [("delhi","AIIMS New Delhi"),("shimla","Indira Gandhi Medical College and Hospital"),("mumbai","King Edward Memorial Hospital"),("lucknow","King George’s Medical University")]:
                geo.get_by_label("Geographic city").select_option(city)
                expect(geo.get_by_role("button",name=name,exact=True)).to_be_visible(timeout=30000)
                expect(geo.get_by_role("button",name="Compare road corridors")).to_be_enabled(timeout=30000)
            page.locator(".workspace-tabs").get_by_role("link",name="Hospital network",exact=True).click()
            regional=page.locator("#regional-network")
            expect(regional.get_by_role("heading",name="Multi-hospital regional intelligence")).to_be_visible()
            regional.get_by_label("Network region").select_option("mumbai")
            regional.get_by_role("button",name="Run regional network optimization").click()
            expect(regional.get_by_role("heading",name="Three-day allocation")).to_be_visible(timeout=60000)
            regional.get_by_label("Network day").select_option("1")
            with page.expect_download(timeout=30000) as rd:
                regional.get_by_role("button",name="Download regional assessment JSON").click()
            assert rd.value.path().read_bytes().startswith(b"{")
            regional.screenshot(path=str(ART/"regional-network.png"))
            page.locator('nav[aria-label="Main navigation"]').get_by_role("link",name="Evidence & reports",exact=True).click()
            hist=page.locator("#historical-archive-data")
            expect(hist.get_by_role("heading",name="Historical environmental evidence")).to_be_visible(timeout=30000)
            for city in ("delhi","shimla","mumbai","lucknow"):
                hist.get_by_label("Archive city").select_option(city)
                expect(hist.get_by_role("table")).to_be_visible(timeout=30000)
            hist.screenshot(path=str(ART/"historical-healthcare.png"))
            page.locator(".workspace-tabs").get_by_role("link",name="Scientific evaluation",exact=True).click()
            science=page.locator("#scientific-evaluation")
            expect(science.get_by_role("heading",name="Scientific robustness laboratory")).to_be_visible(timeout=30000)
            science.get_by_label("Evaluation city").select_option("mumbai")
            expect(science.get_by_role("button",name="Run historical robustness benchmark")).to_be_enabled()
            page.locator(".workspace-tabs").get_by_role("link",name="Validation & equity",exact=True).click()
            assurance=page.locator("#assurance-validation")
            assurance.get_by_role("button",name="Run equity and impact audit").click()
            expect(assurance.get_by_role("heading",name="Operational control evidence")).to_be_visible(timeout=60000)
            with page.expect_download(timeout=30000) as eq:
                assurance.get_by_role("button",name="Download equity and control report").click()
            assert eq.value.path().read_bytes().startswith(b"{")
            assurance.get_by_role("button",name="Administrator review").click()
            expect(assurance.get_by_role("button",name="Download reviewer feedback")).to_be_disabled()
            page.locator('nav[aria-label="Main navigation"]').get_by_role("link",name="Resilience planning",exact=True).click()
            panel=page.locator("#winter-demo")
            panel.get_by_role("button",name="Start Winter Crisis Demonstration").click()
            expect(panel.get_by_role("heading",name="Winter disruption")).to_be_visible(timeout=90000)
            panel.get_by_role("button",name="2. Shared-Fate X-Ray").click()
            expect(panel.get_by_role("heading",name="Dependency propagation at selected hour")).to_be_visible(timeout=90000)
            panel.screenshot(path=str(ART/"dependency-graph.png"))
            panel.get_by_role("button",name="Clear manual outages").click()
            expect(panel.get_by_role("heading",name="Dependency propagation at selected hour")).to_be_visible(timeout=90000)
            panel.get_by_role("button",name="Inject resource outage").click()
            expect(panel.get_by_role("heading",name="Dependency propagation at selected hour")).to_be_visible(timeout=90000)
            panel.get_by_role("button",name="4. Red Team challenge").click()
            panel.get_by_role("button",name="Run five specialist tools").click()
            expect(panel.get_by_text("5 specialist tools completed",exact=False)).to_be_visible(timeout=90000)
            with page.expect_download(timeout=30000) as audit:
                panel.get_by_role("button",name="Download specialist audit JSON").click()
            import json
            assert len(json.loads(audit.value.path().read_text())["records"])==5
            panel.get_by_role("button",name="6. Outcome comparison").click()
            expect(panel.get_by_role("heading",name="Budget / resilience frontier")).to_be_visible(timeout=90000)
            panel.screenshot(path=str(ART/"budget-frontier.png"))
            panel.get_by_role("button",name="7. Export assessment").click()
            with page.expect_download(timeout=90000) as d:
                panel.get_by_role("button",name="Download executive PDF").click()
            assert d.value.path().read_bytes().startswith(b"%PDF-")
            page.goto(demo.as_uri(),wait_until="domcontentloaded")
            page.get_by_role("button",name="Start Winter Crisis Demonstration").click()
            page.get_by_role("button",name="6. Compare outcomes").click()
            expect(page.get_by_role("heading",name="Compare outcomes")).to_be_visible()
            page.screenshot(path=str(ART/"portable-demo.png"))
            page.get_by_role("button",name="7. Export brief").click()
            with page.expect_download() as d:
                page.get_by_role("button",name="Download default executive PDF").click()
            assert d.value.path().read_bytes().startswith(b"%PDF-")
            assert not errors,errors
            browser.close()
        print("PASS: advanced graph, outage injection, frontier, actual PDF download and portable browser fallback.")
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill()
if __name__=="__main__":main()

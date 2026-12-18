"""Test the production-mode build with the hosted ASGI app on loopback."""
import subprocess,sys,time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright,expect
from scripts.verify_hosted_release import verify
import json

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"artifacts"
BASE="http://127.0.0.1:8091"

def main():
    ART.mkdir(exist_ok=True)
    process=subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port","8091"],cwd=ROOT)
    try:
        for i in range(120):
            try:
                if httpx.get(BASE+"/api/health",timeout=2).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.5)
        else:raise RuntimeError("Hosted app startup failed")
        result=verify(BASE)
        (ART/"hosted-release.json").write_text(json.dumps(result,indent=2))
        assert result["failed"]==0,result
        from scripts.verify_reliability import benchmark
        reliability=benchmark(BASE)
        (ART/"reliability.json").write_text(json.dumps(reliability,indent=2))
        print("RELIABILITY",json.dumps(reliability),flush=True)
        assert reliability["passed"],reliability
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            # Keep external feeds out of this deterministic integration test; real API smoke is separate.
            page.route("**/api/live/monitor?*",lambda route:route.fulfill(status=503,content_type="application/json",body='{"detail":"External forecast intentionally excluded from local release test"}'))
            page.goto(BASE,wait_until="domcontentloaded")
            expect(page.locator(".workspace-title h1")).to_be_visible()
            expect(page.get_by_role("link",name="Himweft home")).to_be_visible()
            assert "Himweft" in page.title()
            expect(page.locator(".hero-slogan")).to_have_text("Redundancy without independence is an illusion of safety.")
            expect(page.locator(".hero-slogan")).to_be_visible()
            assert "BackupProof AI" not in page.locator(".workspace-sidebar").inner_text()
            assert "Trebuchet MS" in page.evaluate("getComputedStyle(document.body).fontFamily")
            assert "Baskerville" in page.locator(".workspace-title h1").evaluate("(el)=>getComputedStyle(el).fontFamily")
            assert page.locator(".workspace-title h1").evaluate("(el)=>parseFloat(getComputedStyle(el).fontSize)")>=29
            page.screenshot(path=str(ART/"editorial-typography-desktop.png"))
            page.goto(BASE+"#judge-demo",wait_until="domcontentloaded")
            proof=page.locator("#judge-demo")
            proof.get_by_role("button",name="Run judge scenario").click()
            expect(proof.locator(".jp-metrics").get_by_text("33.42%",exact=True)).to_be_visible(timeout=90000)
            expect(proof.locator(".jp-metrics").get_by_text("83.74%",exact=True)).to_be_visible()
            expect(proof.get_by_text("50.32 pp",exact=True)).to_be_visible()
            expect(proof.get_by_text("Provider A",exact=True)).to_be_visible()
            expect(proof.get_by_text("Provider B",exact=True)).to_be_visible()
            expect(proof.get_by_role("button",name="Run genuine Red + Blue agents")).to_be_disabled()
            xray=proof.get_by_role("region",name="Interactive dependency X-Ray")
            inspector=xray.get_by_role("complementary",name="Selected node details")
            expect(inspector.get_by_role("heading",name="Shared transport corridor")).to_be_visible()
            expect(inspector.locator(".pxr-value")).to_have_text("0%")
            xray.get_by_role("button",name="Inspect Provider A",exact=True).click()
            expect(inspector.get_by_role("heading",name="Provider A")).to_be_visible()
            expect(inspector.locator(".pxr-value")).to_have_text("0%")
            proof.get_by_role("slider",name="X-Ray simulation hour").fill("0")
            expect(inspector.locator(".pxr-value")).to_have_text("100%")
            proof.get_by_role("slider",name="X-Ray simulation hour").fill("8")
            expect(inspector.locator(".pxr-value")).to_have_text("0%")
            xray.get_by_role("button",name="Highlight risk paths").click()
            expect(xray.get_by_role("button",name="Show all paths")).to_have_attribute("aria-pressed","true")
            xray.get_by_role("button",name="Show all paths").click()
            xray.screenshot(path=str(ART/"premium-xray-desktop.png"))
            proof.get_by_role("button",name="Verify five Strands tools").click()
            expect(proof.get_by_text("5 verified Strands tools",exact=False)).to_be_visible(timeout=90000)
            with page.expect_download(timeout=30000) as d:
                proof.get_by_role("button",name="Download judge evidence JSON").click()
            evidence=json.loads(d.value.path().read_text())
            assert evidence["result"]["baseline_stress"]==33.42
            assert evidence["result"]["selected"]["stress_coverage"]==83.74
            assert len(evidence["specialist_audit"]["records"])==5
            assert evidence["live_agent_review"] is None
            page.screenshot(path=str(ART/"judge-proof.png"))
            benchmark=proof.get_by_role("region",name="Optimizer benchmark")
            expect(benchmark.get_by_role("heading",name="CP-SAT vs simple planning")).to_be_visible()
            assert evidence["result"]["benchmark"]["gain_vs_greedy_pp"]>=0
            assert evidence["result"]["benchmark"]["gain_vs_capacity_first_pp"]>=0
            attendance=proof.get_by_role("region",name="Published no-show sensitivity")
            attendance.get_by_label("External no-show scenario").select_option("6.2")
            expect(attendance.get_by_label("External no-show scenario")).to_have_value("6.2")
            chat=proof.get_by_role("region",name="Scenario what-if chat")
            chat.get_by_role("button",name="Initialize scenario chat").click()
            expect(chat.get_by_text("With ₹2,00,000",exact=False)).to_be_visible(timeout=90000)
            chat.get_by_label("What-if command").fill("budget 1.2 lakh")
            chat.get_by_role("button",name="Propose change").click()
            expect(chat.get_by_text("Proposed change — budget ₹1,20,000",exact=False)).to_be_visible()
            chat.get_by_role("button",name="Run proposed scenario").click()
            expect(chat.get_by_text("With ₹1,20,000",exact=False)).to_be_visible(timeout=90000)
            chat.screenshot(path=str(ART/"what-if-chat.png"))

            page.goto(BASE+"/?demo=lucknow#judge-demo",wait_until="domcontentloaded")
            expect(page.locator("#judge-demo").get_by_text("50.32 pp",exact=True)).to_be_visible(timeout=90000)
            page.goto(BASE+"/#winter-war-room",wait_until="domcontentloaded")
            lab=page.get_by_role("region",name="Live attack lab")
            lab.get_by_role("button",name="Load live stress laboratory").click()
            expect(lab.get_by_text("Red · stressed original",exact=True)).to_be_visible(timeout=90000)
            expect(lab.get_by_role("region",name="Cascade failure playback")).to_be_visible(timeout=90000)
            slider=lab.get_by_role("slider",name="Resource loss")
            slider.fill("100")
            expect(lab.get_by_text("Resource loss: 100%",exact=False)).to_be_visible()
            expect(lab.get_by_text("Red · stressed original",exact=True)).to_be_visible(timeout=90000)
            page.goto(BASE+"#predictive-alerts",wait_until="domcontentloaded")
            expect(page.locator("#predictive-alerts").get_by_role("heading",name="Predictive alert intelligence")).to_be_visible(timeout=30000)
            page.goto(BASE+"#regional-network",wait_until="domcontentloaded")
            region=page.locator("#regional-network")
            region.get_by_role("button",name="Run regional network optimization").click()
            expect(region.get_by_role("heading",name="Three-day allocation")).to_be_visible(timeout=60000)
            with page.expect_download(timeout=30000) as d:
                region.get_by_role("button",name="Download regional assessment JSON").click()
            assert json.loads(d.value.path().read_text())["city"]=="lucknow"
            page.goto(BASE+"#winter-demo",wait_until="domcontentloaded")
            panel=page.locator("#winter-demo")
            panel.get_by_role("button",name="Start Winter Crisis Demonstration").click()
            expect(panel.get_by_role("heading",name="Winter disruption")).to_be_visible(timeout=90000)
            panel.get_by_role("button",name="4. Red Team challenge").click()
            expect(panel.get_by_role("button",name="Run genuine Strands review")).to_be_disabled()
            panel.get_by_role("button",name="Run five specialist tools").click()
            expect(panel.get_by_text("5 specialist tools completed",exact=False)).to_be_visible(timeout=90000)
            page.screenshot(path=str(ART/"hosted-specialists.png"))
            panel.get_by_role("button",name="7. Export assessment").click()
            with page.expect_download(timeout=90000) as d:
                panel.get_by_role("button",name="Download executive PDF").click()
            assert d.value.path().read_bytes().startswith(b"%PDF-")
            page.goto(BASE+"#overview",wait_until="domcontentloaded")
            centre=page.get_by_role("region",name="Resilience command centre")
            centre.get_by_role("button",name="Compute reference readiness").click()
            expect(centre.get_by_text("83.74%",exact=True)).to_be_visible(timeout=90000)
            centre.get_by_role("button",name="Next stage").click()
            expect(centre.get_by_role("heading",name="2. Challenge and defend")).to_be_visible()
            page.goto(BASE+"#historical-archive-data",wait_until="domcontentloaded")
            hist=page.locator("#historical-archive-data")
            # Test chart behavior using an explicitly synthetic archive response, never live historical claims.
            from datetime import datetime,timedelta,timezone
            fields=("temperature_2m","relative_humidity_2m","precipitation","visibility","us_aqi","pm2_5","pm10")
            fixture={"city":"lucknow","year":2024,"status":"synthetic CI fixture","rows":[{"time":(datetime(2024,1,14,tzinfo=timezone(timedelta(hours=5,minutes=30)))+timedelta(hours=h)).isoformat(),**{k:(None if h==4 else 20+h%9) for k in fields}} for h in range(72)],"coverage":{k:71 for k in fields},"sources":[],"summary":{"min_temperature_c":20,"min_visibility_m":20,"low_visibility_hours":71,"max_us_aqi":28},"replay":None,"limitation":"Synthetic CI fixture; not historical evidence."}
            page.route("**/api/archive-data/window?*",lambda route:route.fulfill(status=200,content_type="application/json",body=json.dumps(fixture)))
            hist.get_by_role("button",name="Load historical dataset").click()
            trends=hist.get_by_role("region",name="Historical timeline dashboard")
            expect(trends.get_by_role("img")).to_have_count(4,timeout=30000)
            trends.get_by_role("slider",name="Archive timeline hour").fill("4")
            expect(trends.get_by_text("Unavailable",exact=True)).to_have_count(4)
            trends.get_by_role("button",name="Expand",exact=True).first.click()
            expect(trends.get_by_role("button",name="Close chart")).to_be_visible()
            trends.get_by_role("button",name="Close chart").click()
            trends.screenshot(path=str(ART/"premium-history-fixture.png"))
            page.unroute("**/api/archive-data/window?*")
            hist.get_by_role("button",name="Run event-anchored counterfactual").click()
            expect(hist.get_by_role("link",name="Official IMD report (page 1)")).to_be_visible(timeout=90000)
            page.goto(BASE+"#winter-demo",wait_until="domcontentloaded")
            panel=page.locator("#winter-demo")
            panel.get_by_role("button",name="Start Winter Crisis Demonstration").click()
            expect(panel.get_by_role("heading",name="Winter disruption")).to_be_visible(timeout=90000)
            panel.get_by_role("button",name="5. Blue Team recommendations").click()
            frontier=panel.get_by_role("region",name="Interactive portfolio frontier")
            expect(frontier.get_by_role("heading",name="Why This Plan?")).to_be_visible()
            frontier.get_by_label("Portfolio selector").select_option("0")
            frontier.get_by_role("button",name="Inspect portfolio 1",exact=True).focus()
            frontier.get_by_role("button",name="Inspect portfolio 1",exact=True).press("Enter")
            expect(frontier.get_by_text("Inspected alternative",exact=True)).to_be_visible()
            frontier.get_by_role("button",name="Inspect recommended plan").click()
            expect(frontier.locator("small").filter(has_text="Recommended portfolio")).to_be_visible()
            expect(frontier.get_by_label("Portfolio selector")).to_have_value("-1")
            frontier.screenshot(path=str(ART/"premium-pareto.png"))
            panel.get_by_text("Evidence-based input calibration and uncertainty",exact=True).click()
            editor=panel.get_by_role("region",name="Evidence-based input calibration")
            editor.get_by_label("contract:cost upper",exact=True).fill("200000")
            editor.get_by_role("button",name="Apply inputs and run sensitivity").click()
            sensitivity=panel.get_by_role("region",name="Input uncertainty sensitivity")
            expect(sensitivity.get_by_role("heading",name="Fixed portfolio under input uncertainty")).to_be_visible(timeout=90000)
            expect(sensitivity.get_by_text("Infeasible: exceeds budget or lead-time constraint",exact=True)).to_be_visible()
            expect(sensitivity.get_by_text("Not evaluated",exact=True)).to_be_visible()
            sensitivity.screenshot(path=str(ART/"input-sensitivity.png"))

            page.goto(BASE+"#assurance-validation",wait_until="domcontentloaded")
            assurance=page.locator("#assurance-validation")
            assurance.get_by_role("button",name="Real-world pilot evidence").click()
            pilot=assurance.get_by_role("region",name="Real-world evidence and pilot measurement")
            expect(pilot.get_by_text("9.2%",exact=True)).to_be_visible()
            expect(pilot.get_by_role("button",name="Evaluate observed pilot change")).to_be_disabled()
            # Synthetic test rows verify arithmetic only, never submitted as real reviewer evidence.
            from datetime import date
            lines=["day,phase,requested,completed,disruption_minutes"]
            for i in range(14):
                lines.append(f"{date(2025,1,1)+timedelta(days=i)},{'before' if i<7 else 'after'},100,{80 if i<7 else 90},{60 if i<7 else 30}")
            pilot.get_by_label("Pilot aggregate CSV").fill("\n".join(lines))
            pilot.get_by_role("checkbox").check()
            pilot.get_by_role("button",name="Evaluate observed pilot change").click()
            expect(pilot.get_by_text("10.00 pp",exact=True)).to_be_visible()
            expect(pilot.get_by_text("Self-reported aggregate before/after association only.",exact=False)).to_be_visible()
            with page.expect_download() as export:
                pilot.get_by_role("button",name="Download pilot summary").click()
            assert json.loads(export.value.path().read_text())["status"]=="self_reported_not_independently_verified"
            # Synthetic arithmetic fixture: never exported as real pilot evidence.
            controlled=assurance.get_by_role("region",name="Controlled hospital pilot evaluation")
            expect(controlled.get_by_text("No independently verified pilot recorded.",exact=True)).to_be_visible()
            expect(controlled.get_by_role("button",name="Evaluate controlled pilot")).to_be_disabled()
            fixture=["day,phase,arm,requested,completed,disruption_minutes"]
            for i in range(56):
                day=date(2025,1,1)+timedelta(days=i)
                phase="before" if i<28 else "after"
                fixture.append(f"{day},{phase},intervention,100,{80 if i<28 else 90},{60 if i<28 else 30}")
                fixture.append(f"{day},{phase},comparison,100,{75 if i<28 else 78},{50 if i<28 else 45}")
            controlled.get_by_label("Intervention date").fill("2025-01-29")
            controlled.get_by_label("Non-identifying protocol reference").fill("CI_ARITHMETIC_FIXTURE_ONLY")
            controlled.get_by_label("Controlled aggregate CSV").fill("\n".join(fixture))
            controlled.get_by_role("checkbox").check()
            controlled.get_by_role("button",name="Evaluate controlled pilot").click()
            expect(controlled.get_by_text("7.00 pp",exact=True)).to_be_visible()
            expect(controlled.get_by_text("-25.00 min/day",exact=True)).to_be_visible()
            with page.expect_download() as export:
                controlled.get_by_role("button",name="Download controlled pilot report").click()
            proof=json.loads(export.value.path().read_text())
            assert proof["status"]=="self_reported_not_independently_verified"
            assert proof["adjusted_change_pp"]==7
            page.goto(BASE+"#winter-impact",wait_until="domcontentloaded")
            winter=page.locator("#winter-impact")
            expect(winter.get_by_role("heading",name="Winter Impact Intelligence")).to_be_visible(timeout=30000)
            winter.get_by_role("button",name="Run Indian OPD validation").click()
            expect(winter.get_by_role("img",name="Actual Indian OPD attendance and held-out forecasts")).to_be_visible(timeout=90000)
            expect(winter.get_by_text("12",exact=True)).to_be_visible()
            with page.expect_download() as download:
                winter.get_by_role("button",name="Download Indian OPD evidence").click()
            actual=json.loads(download.value.path().read_text())
            assert actual["heldout_months"]==12 and len(actual["rows"])==36 and actual["hospital"].startswith("SMIMER")
            lab=winter.get_by_role("region",name="Empirical validation laboratory")
            lab.get_by_role("button",name="Evaluate extended Indian records").click()
            expect(lab.get_by_text("50",exact=True)).to_be_visible(timeout=90000)
            with page.expect_download() as export:
                lab.get_by_role("button",name="Download empirical evidence package").click()
            ext=json.loads(export.value.path().read_text())
            assert ext["observed_months"]==50 and ext["fresh_holdout_months"]==2
            assert ext["weather_status"]=="not_retrieved"
            assert ext["chest"]["cold_association_visits_per_day_per_10c"] is None
            north=winter.get_by_role("region",name="North India respiratory OPD evidence")
            expect(north.get_by_text("17,802",exact=True)).to_be_visible()
            north.get_by_label("North India hospital").select_option("lucknow")
            expect(north.get_by_role("link",name="2026-01")).to_be_visible()
            with page.expect_download() as dl:
                north.get_by_role("button",name="Download North India observations").click()
            observations=json.loads(dl.value.path().read_text())
            assert len(observations["delhi"]["rows"])==12 and observations["delhi"]["annual_total"]==17802
            assert len(observations["lucknow"]["rows"])==6
            assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(37, 29, 37)"
            assert "Menlo" in winter.locator(".wi-metric strong").first.evaluate("(el)=>getComputedStyle(el).fontFamily")
            page.screenshot(path=str(ART/"winter-north-india-palette.png"))
            winter.get_by_role("button",name="Run compound winter optimizer").click()
            expect(winter.get_by_text("Compound stressed optimized",exact=True)).to_be_visible(timeout=90000)
            with page.expect_download() as download:
                winter.get_by_role("button",name="Download compound assessment").click()
            compound=json.loads(download.value.path().read_text())
            assert compound["factors"]["demand_multiplier"]>1
            assert compound["mobility"]["modeled_minutes"]>compound["mobility"]["normal_minutes"]
            winter.get_by_role("region",name="Indian OPD forecasting and seasonal evidence").screenshot(path=str(ART/"winter-respiratory.png"))
            winter.get_by_role("region",name="Compound winter and mobility simulation").screenshot(path=str(ART/"winter-compound.png"))
            page.goto(BASE+"#science-centre",wait_until="domcontentloaded")
            science=page.get_by_role("region",name="Scientific Evidence Centre")
            science.get_by_role("button",name="Run model benchmark").click()
            expect(science.get_by_text("50",exact=True)).to_be_visible(timeout=90000)
            science.get_by_role("button",name="Model laboratory").click()
            expect(science.get_by_text("poisson glm",exact=True)).to_be_visible()
            science.get_by_role("button",name="Forecast acceptance").click()
            expect(science.get_by_role("heading",name="Forecast acceptance and leakage audit")).to_be_visible()
            expect(science.get_by_text("95% finite interval withheld",exact=True)).to_be_visible()
            expect(science.get_by_text("Future-label sentinel: passed",exact=True)).to_be_visible()
            science.get_by_role("button",name="Uncertainty & drift").click()
            expect(science.get_by_text("80%",exact=True)).to_be_visible()
            with page.expect_download() as export:
                science.get_by_role("button",name="Export scientific evidence").click()
            scientific=json.loads(export.value.path().read_text())
            assert scientific["dataset"]["months"]==50 and scientific["outcomes"]["chest"]["reproduction_passed"]
            science.get_by_role("button",name="Reliability & optimization").click()
            science.get_by_role("button",name="Verify robust optimizer").click()
            expect(science.get_by_text("Exhaustive objective agreement: Yes",exact=False)).to_be_visible(timeout=90000)
            # Fault injection: last validated report survives reload and source outage.
            page.route("**/api/advanced/science-lab?*",lambda route:route.fulfill(status=503,content_type="application/json",body='{"detail":"CI injected outage"}'))
            page.reload(wait_until="domcontentloaded")
            expect(science.get_by_text("50",exact=True)).to_be_visible()
            science.get_by_role("button",name="Run model benchmark").click()
            expect(science.get_by_role("alert")).to_contain_text("no new evidence produced")
            expect(science.get_by_text("50",exact=True)).to_be_visible()
            page.unroute("**/api/advanced/science-lab?*")
            science.screenshot(path=str(ART/"science-centre.png"))
            science.get_by_role("button",name="Additional real-world validation").click()
            extra=science.get_by_role("heading",name="Additional retrospective validation")
            expect(extra).to_be_visible()
            science.get_by_role("button",name="Run frozen holdout").click()
            expect(science.get_by_text("196.3",exact=True)).to_be_visible(timeout=90000)
            expect(science.get_by_text("4,823.39",exact=True)).to_be_visible()
            expect(science.get_by_text("95% finite intervals withheld",exact=True)).to_be_visible()
            expect(science.get_by_text("Not independent hospital validation",exact=False)).to_be_visible()
            science.screenshot(path=str(ART/"additional-temporal-validation.png"))
            page.goto(BASE+"#hospital-operations",wait_until="domcontentloaded")
            ops=page.get_by_role("region",name="Hospital operations twin")
            expect(ops.get_by_role("heading",name="Every resource. Every event.")).to_be_visible()
            ops.get_by_label("Episode budget (INR)").fill("0")
            ops.get_by_role("button",name="Run operations twin").click()
            expect(ops.get_by_role("heading",name="Matched baseline vs scheduled interventions")).to_be_visible(timeout=90000)
            expect(ops.get_by_text("No intervention selected under the constraints.")).to_be_visible()
            expect(ops.get_by_role("heading",name="Department-level patient journeys")).to_be_visible()
            ops.get_by_role("button",name="Inspect hour 12",exact=True).click()
            expect(ops.get_by_role("columnheader",name="At hour 12")).to_be_visible()
            ops.get_by_role("button",name="Observed inpatient evidence").click()
            ops.get_by_role("button",name="Run inpatient benchmark").click()
            expect(ops.locator(".wi-metric").get_by_text("18",exact=True)).to_be_visible(timeout=90000)
            ops.get_by_role("button",name="Patient guidance").click()
            ops.get_by_label("Advisory language").select_option("Hindi")
            expect(ops.locator("ul[lang=hi]")).to_be_visible()
            ops.screenshot(path=str(ART/"hospital-operations.png"))
            page.goto(BASE+"#perspectives",wait_until="domcontentloaded")
            pov=page.get_by_role("region",name="User and administrator perspectives")
            user=pov.get_by_role("article",name="Patient and caregiver view")
            expect(user).to_be_visible()
            expect(pov.get_by_text("Public demonstration views only.",exact=False)).to_be_visible()
            expect(pov.get_by_label("Planning budget (INR)")).to_have_count(0)
            pov.get_by_role("button",name="Run shared scenario").click()
            expect(user.get_by_text("Prepared plan · modeled coverage",exact=True)).to_be_visible(timeout=90000)
            prepared=user.locator(".pov-metrics>div").nth(1).locator("strong").inner_text()
            original=user.locator(".pov-metrics>div").nth(0).locator("strong").inner_text()
            pov.screenshot(path=str(ART/"patient-perspective.png"))
            pov.get_by_role("button",name="Admin perspective").click()
            admin=pov.get_by_role("article",name="Hospital administrator view")
            expect(admin).to_be_visible()
            expect(admin.locator(".pov-metrics>div").first.locator("strong")).to_have_text(original+" → "+prepared)
            expect(admin.get_by_role("button",name="Mark demo reviewed")).to_be_disabled()
            admin.get_by_label("I have reviewed the modeled assumptions and limitations.").check()
            admin.get_by_role("button",name="Mark demo reviewed").click()
            expect(admin.get_by_text("Demo review: reviewed locally — no operational approval")).to_be_visible()
            with page.expect_download() as export:
                admin.get_by_role("button",name="Export demo review").click()
            review=json.loads(export.value.path().read_text())
            assert review["decision"]=="reviewed" and review["review_acknowledged"]
            assert review["scope"]=="fictional session-only review, not hospital approval"
            assert review["result"]["spent_inr"]<=review["result"]["budget_inr"]
            pov.screenshot(path=str(ART/"administrator-perspective.png"))
            pov.get_by_label("Planning budget (INR)").fill("0")
            expect(admin.get_by_role("button",name="Export demo review")).to_have_count(0)
            pov.get_by_role("button",name="Run shared scenario").click()
            expect(admin.get_by_text("Proposed allocation",exact=True)).to_be_visible(timeout=90000)
            expect(admin.locator(".pov-metrics>div").nth(1).locator("strong")).to_have_text("₹0")
            # Failure must clear the previously computed plan, not portray a stale result as current.
            page.route("**/api/patient-impact?*",lambda route:route.fulfill(status=503,content_type="application/json",body='{"detail":"Injected outage"}'))
            pov.get_by_role("button",name="Run shared scenario").click()
            expect(pov.get_by_role("alert")).to_contain_text("Scenario unavailable")
            expect(admin.get_by_text("Proposed allocation",exact=True)).to_have_count(0)
            page.unroute("**/api/patient-impact?*")
            pov.get_by_role("button",name="User perspective").click()
            expect(user).to_be_visible()
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
            pov.screenshot(path=str(ART/"patient-perspective-mobile.png"))
            page.set_viewport_size({"width":390,"height":844})
            page.goto(BASE+"#shared-fate",wait_until="domcontentloaded")
            xray=page.get_by_role("region",name="Interactive dependency X-Ray")
            expect(xray.get_by_role("button",name="Inspect Shared transport corridor")).to_be_visible(timeout=90000)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
            xray.screenshot(path=str(ART/"premium-xray-mobile.png"))
            page.goto(BASE+"#regional-network",wait_until="domcontentloaded")
            expect(page.locator("#regional-network").get_by_role("heading",name="Multi-hospital regional intelligence")).to_be_visible(timeout=30000)
            expect(page.get_by_role("button",name="Toggle navigation")).to_be_visible()
            page.get_by_role("button",name="Toggle navigation").click()
            expect(page.locator('nav[aria-label="Main navigation"]').get_by_role("link",name="Monitoring",exact=True)).to_be_visible()
            assert "Baskerville" in page.locator(".workspace-title h1").evaluate("(el)=>getComputedStyle(el).fontFamily")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
            page.screenshot(path=str(ART/"hosted-mobile.png"))
            assert not errors,errors
            browser.close()
        from scripts.verify_burst import burst
        burst_result=burst(BASE)
        (ART/"health-burst.json").write_text(json.dumps(burst_result,indent=2))
        print("HEALTH BURST",json.dumps(burst_result),flush=True)
        assert burst_result["passed"],burst_result
        # Fresh loopback process isolates the 100-client wave from the rolling quota.
        process.terminate()
        process.wait(timeout=15)
        process=subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port","8091"],cwd=ROOT)
        for _ in range(120):
            try:
                if httpx.get(BASE+"/api/health",timeout=2).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.5)
        else:raise RuntimeError("Fresh load-test process failed to start")
        burst100=burst(BASE,sizes=(100,))
        (ART/"health-burst-100.json").write_text(json.dumps(burst100,indent=2))
        print("HEALTH BURST 100",json.dumps(burst100),flush=True)
        assert burst100["passed"],burst100

    finally:
        process.terminate()
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:process.kill();process.wait()
if __name__=="__main__":main()

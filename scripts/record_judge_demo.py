"""Record actual hosted dashboard interaction; captions, no fake metrics or voiceover."""
from pathlib import Path
import subprocess
import sys
import time
import httpx
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"artifacts"/"judge-recording"
BASE="http://127.0.0.1:8092"

def main():
    ART.mkdir(parents=True,exist_ok=True)
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port","8092"],cwd=ROOT)
    try:
        for _ in range(120):
            try:
                if httpx.get(BASE+"/api/health",timeout=2).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.5)
        else:raise RuntimeError("Hosted demo failed to start")
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            context=browser.new_context(viewport={"width":1440,"height":900},
                record_video_dir=str(ART),record_video_size={"width":1440,"height":900})
            page=context.new_page()
            def caption(text,ms):
                page.evaluate("""t=>{let el=document.getElementById('recording-caption');if(!el){el=document.createElement('div');el.id='recording-caption';Object.assign(el.style,{position:'fixed',bottom:'14px',left:'50%',transform:'translateX(-50%)',width:'min(850px,90vw)',background:'#081725',color:'#fff',border:'1px solid #6caabb',borderRadius:'10px',padding:'14px',font:'600 20px system-ui',textAlign:'center',zIndex:99999,pointerEvents:'none'});document.body.appendChild(el)}el.textContent=t}""",text)
                page.wait_for_timeout(ms)
            page.goto(BASE+"/#judge-demo",wait_until="domcontentloaded")
            proof=page.locator("#judge-demo")
            caption("BackupProof AI | Two backups. One hidden failure.",12000)
            proof.get_by_role("button",name="Run judge scenario").click()
            expect(proof.get_by_role("heading",name="Computed shared dependencies")).to_be_visible(timeout=90000)
            proof.get_by_role("heading",name="Computed shared dependencies").scroll_into_view_if_needed()
            caption("Shared-Fate X-Ray: both providers inherit the same failed corridor.",18000)
            page.screenshot(path=str(ART/"01-shared-fate.png"))
            proof.get_by_role("heading",name="2. Compare like for like").scroll_into_view_if_needed()
            caption("Same demand, budget and weather: compare original and optimized stress coverage.",20000)
            page.screenshot(path=str(ART/"02-coverage.png"))
            proof.get_by_role("button",name="Verify five Strands tools").click()
            expect(proof.get_by_text("5 verified Strands tools",exact=False)).to_be_visible(timeout=90000)
            proof.get_by_text("5 verified Strands tools",exact=False).scroll_into_view_if_needed()
            caption("Five actual AWS Strands SDK tools verify the solver. Hosted execution is not LLM inference.",18000)
            page.screenshot(path=str(ART/"03-tool-evidence.png"))
            benchmark=proof.get_by_role("region",name="Optimizer benchmark")
            benchmark.scroll_into_view_if_needed()
            caption("Same constraints: compare capacity-first, greedy and CP-SAT. Ties remain visible.",10000)
            page.screenshot(path=str(ART/"05-benchmark.png"))
            chat=proof.get_by_role("region",name="Scenario what-if chat")
            chat.get_by_role("button",name="Initialize scenario chat").click()
            expect(chat.get_by_text("With ₹2,00,000",exact=False)).to_be_visible(timeout=90000)
            chat.get_by_role("button",name="budget 1.2 lakh",exact=True).click()
            chat.get_by_role("button",name="Run proposed scenario").click()
            expect(chat.get_by_text("With ₹1,20,000",exact=False)).to_be_visible(timeout=90000)
            chat.get_by_text("With ₹1,20,000",exact=False).scroll_into_view_if_needed()
            caption("What-if copilot: approved budget change runs the real optimizer. No hosted LLM claim.",10000)
            page.screenshot(path=str(ART/"06-what-if.png"))
            page.goto(BASE+"/#winter-war-room",wait_until="domcontentloaded")
            lab=page.get_by_role("region",name="Live attack lab")
            lab.get_by_role("button",name="Load live stress laboratory").click()
            expect(lab.get_by_text("Red · stressed original",exact=True)).to_be_visible(timeout=90000)
            lab.scroll_into_view_if_needed()
            caption("War Room: adjust the common-resource failure and recompute the robust portfolio.",18000)
            lab.get_by_role("slider",name="Resource loss").fill("100")
            expect(lab.get_by_text("Red · stressed original",exact=True)).to_be_visible(timeout=90000)
            caption("Secondary overloads are modeled assumptions, not observed hospital performance.",18000)
            page.screenshot(path=str(ART/"04-war-room.png"))
            page.goto(BASE+"/#assurance-validation",wait_until="domcontentloaded")
            caption("Human approval and independent validation remain essential. No clinical claims.",14000)
            video=page.video
            context.close()
            if video:video.save_as(str(ART/"backupproof-judge-demo.webm"))
            browser.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":main()

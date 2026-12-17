"""Executive report: deterministic synthetic planning output, no patient data."""
from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from backend.engine.stress_test import blue_assessment
from backend.engine.simulation import SCENARIOS
from backend.engine.historical_events import historical_events

NAVY=colors.HexColor('#10243B')
TEAL=colors.HexColor('#087E8B')
MUTED=colors.HexColor('#536578')
PALE=colors.HexColor('#EDF4F7')


def make_report(scenario='cold_fog', budget_inr=200000, prep_days=14):
    assessment=blue_assessment(scenario,budget_inr,prep_days)
    cfg=SCENARIOS[scenario]
    base=assessment['baseline']; robust=assessment['robust_plan']; nominal=assessment['nominal_plan']
    reference=robust['cases'][0]; original=base['cases'][0]
    events=[e for e in historical_events()['events'] if e['scenario']==scenario]
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=40,leftMargin=40,topMargin=54,bottomMargin=49,title='BackupProof AI | Winter preparedness report',author='BackupProof AI')
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BPTitle',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=NAVY,spaceAfter=12))
    styles.add(ParagraphStyle(name='BPHead',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=TEAL,spaceBefore=13,spaceAfter=7))
    styles.add(ParagraphStyle(name='BPBody',fontName='Helvetica',fontSize=10,leading=14,textColor=NAVY,spaceAfter=7))
    styles.add(ParagraphStyle(name='BPSmall',fontName='Helvetica',fontSize=8.5,leading=12,textColor=MUTED,spaceAfter=6,wordWrap='CJK'))
    styles.add(ParagraphStyle(name='BPTable',fontName='Helvetica',fontSize=9,leading=12,textColor=NAVY))
    styles.add(ParagraphStyle(name='BPWhite',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=colors.white))
    story=[]
    def p(text,style='BPBody'):
        story.append(Paragraph(escape(str(text)),styles[style]))
    def table(headers,rows,widths):
        vals=[[Paragraph(escape(str(x)),styles['BPWhite']) for x in headers]]+[[Paragraph(escape(str(x)),styles['BPTable']) for x in r] for r in rows]
        t=Table(vals,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[PALE,colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#C6D6DF'))]))
        story.append(t)
    money=lambda n:f'INR {n:,.0f}'
    pct=lambda n:f'{n:.2f}%'
    p('WINTER RESILIENCE / EXECUTIVE BRIEF','BPSmall')
    p('Winter preparedness assessment','BPTitle')
    p(f"{cfg['city']} | {cfg['label']} | 72-hour modeled window")
    p('FICTIONAL DEMONSTRATION - not a clinical or procurement recommendation.','BPSmall')
    p('01 / Decision summary','BPHead')
    table(['Metric','Original','Robust plan'],[
        ['Reference coverage',pct(original['coverage']),pct(reference['coverage'])],
        ['Worst-case coverage',pct(base['worst_coverage']),pct(robust['worst_coverage'])],
        ['Reference covered slots',f"{original['covered_slots']:.2f}",f"{reference['covered_slots']:.2f}"],
        ['Worst-case gain', '-',f"{assessment['worst_case_gain_pp']:.2f} percentage points"]],[185,140,190])
    p('02 / Budget and preparation','BPHead')
    p(f"Available: {money(budget_inr)} | Recommended: {money(assessment['spent_inr'])} | Remaining: {money(assessment['remaining_budget_inr'])} | Preparation: {prep_days} days.")
    rows=[[a['label'],money(a['cost_inr']),str(a['daily_slots']),str(a['lead_days'])] for a in assessment['selected_actions']]
    table(['Recommended action','Cost','Slots/day','Lead days'],rows or [['No feasible selected improvements','INR 0','0','-']],[245,100,85,85])
    p('03 / Stress comparison','BPHead')
    nr={r['id']:r for r in nominal['cases']}; rr={r['id']:r for r in robust['cases']}
    table(['Modeled scenario','Original','Nominal','Robust'],[[r['label'],pct(r['coverage']),pct(nr[r['id']]['coverage']),pct(rr[r['id']]['coverage'])] for r in base['cases']],[275,80,80,80])
    story.append(PageBreak())
    p('Evidence and interpretation','BPTitle')
    p('04 / Historical hazard context','BPHead')
    if not events: p('No curated historical event is currently mapped to this scenario.')
    for event in events:
        p(f"{event['city']} | {event['date']} | {event['label']}")
        for obs in event['observations']: p(f"{obs['label']}: {obs['value']} {obs['unit']}")
        p(event['source'],'BPSmall'); p(event['source_url'],'BPSmall'); p(event['relevance'])
    p('Historical observations motivate the scenario only. They do not calibrate numerical hospital demand, availability, costs or clinical outcomes.')
    p('05 / Method and limitations','BPHead')
    p(assessment['method']); p(f"Feasible plans evaluated: {assessment['feasible_plans_evaluated']}.")
    p(assessment['limitation'])
    p('The report is produced from deterministic computational engines, not an LLM response. It does not certify that AI agents executed, that a plan is safe, or that any hospital outcome was observed.')
    p('Before operational use: verify provider independence, real capacity, staffing constraints, procurement prices, lead times and local emergency procedures with qualified administrators.')
    p('Generated '+datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),'BPSmall')
    def footer(c,d):
        w,h=A4
        c.setFillColor(NAVY); c.rect(0,h-35,w,35,fill=1,stroke=0)
        c.setFont('Helvetica-Bold',10); c.setFillColor(colors.white); c.drawString(40,h-22,'BACKUPPROOF AI  /  WINTER RESILIENCE')
        c.setStrokeColor(colors.HexColor('#C6D6DF')); c.line(40,36,w-40,36)
        c.setFont('Helvetica',8); c.setFillColor(MUTED); c.drawString(40,23,'SYNTHETIC PLANNING ESTIMATES  |  NOT CLINICAL VALIDATION'); c.drawRightString(w-40,23,f'{d.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
